"""Local GPU (CUDA) speech-to-text via faster-whisper + TikTok ASS karaoke subtitle generator."""
from __future__ import annotations

import pathlib
import subprocess
import tempfile
import wave
from typing import Any

import numpy as np

from .library import load_project, save_project
from .logging_util import get_logger

log = get_logger("captions")


def _extract_audio_for_whisper(
    screen_path: str,
    trim_start: float,
    trim_end: float,
    source: str,
    audio_tracks: list[dict[str, Any]],
    wav_path: pathlib.Path,
) -> None:
    root_dir = pathlib.Path(screen_path).parent.parent

    def _is_mic(t: dict[str, Any]) -> bool:
        return t.get("id") == "mic" or "mic" in str(t.get("label", "")).lower()

    def _is_discord(t: dict[str, Any]) -> bool:
        tid = str(t.get("id", "")).lower()
        lbl = str(t.get("label", "")).lower()
        return "discord" in tid or "discord" in lbl or "webrtc" in lbl

    chosen: list[tuple[int, pathlib.Path | None, float]] = []
    for t in audio_tracks:
        want = False
        if source == "mic":
            want = _is_mic(t)
        elif source == "discord":
            want = _is_discord(t)
        elif source == "mic_discord":
            want = _is_mic(t) or _is_discord(t)
        else:
            want = t.get("id") == "mix"
        if not want:
            continue
        ext = t.get("external_file")
        ext_path = (root_dir / ext) if ext else None
        if ext and (not ext_path or not ext_path.is_file()):
            continue
        chosen.append((int(t.get("index", 0)), ext_path, float(t.get("offset_seconds", 0.0))))

    if not chosen:
        # Fallback to embedded track 0 if none of the requested tracks exist on this clip
        chosen = [(0, None, 0.0)]

    dur = max(0.1, trim_end - trim_start)
    # Use sample-accurate audio atrim (NOT keyframe-snapped -ss before -i!) so Whisper timestamps
    # align to the exact millisecond with playback and export even on HEVC MKV clips.
    cmd = [
        "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
        "-i", screen_path,
    ]
    next_in_idx = 1
    parts: list[str] = []
    labels: list[str] = []
    for pos, (idx, ext_path, offset_s) in enumerate(chosen):
        lbl = f"[t{pos}]"
        if ext_path:
            cmd += ["-i", str(ext_path)]
            # External track begins at clip time `offset_s`. Align to clip timeline first, then atrim [trim_start, trim_end].
            delay_ms = max(0, int(round(offset_s * 1000)))
            chain = f"[{next_in_idx}:a:0]aformat=channel_layouts=mono"
            if delay_ms > 0:
                chain += f",adelay={delay_ms}"
            chain += f",atrim=start={trim_start:.3f}:end={trim_end:.3f},asetpts=PTS-STARTPTS"
            parts.append(f"{chain}{lbl}")
            next_in_idx += 1
        else:
            parts.append(
                f"[0:a:{idx}]aformat=channel_layouts=mono,"
                f"atrim=start={trim_start:.3f}:end={trim_end:.3f},asetpts=PTS-STARTPTS{lbl}"
            )
        labels.append(lbl)

    if len(labels) == 1:
        fc = f"{parts[0]};{labels[0]}acopy[aout]"
    else:
        fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[aout]"

    cmd += [
        "-filter_complex", fc,
        "-map", "[aout]",
        "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0:
        raise RuntimeError(f"Audio extraction failed: {res.stderr.strip()[-400:]}")


def transcribe_clip(
    clip_id: str,
    source: str | None = None,
    model_size: str = "small.en",
) -> dict[str, Any]:
    """Run local CUDA faster-whisper on the trimmed clip and save word-level segments into .project.json."""
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed yet. Install it in the project .venv to enable local GPU captions."
        ) from exc

    clip, project = load_project(clip_id)
    cap_source = source or project["captions"].get("source", "mic")
    trim_start = float(project.get("trim_start", 0.0))
    trim_end = float(project.get("trim_end", clip["duration_seconds"]))

    with tempfile.TemporaryDirectory(prefix="studio_whisper_") as tmpdir:
        wav_path = pathlib.Path(tmpdir) / "audio.wav"
        _extract_audio_for_whisper(
            clip["screen_path"],
            trim_start,
            trim_end,
            cap_source,
            clip.get("audio_tracks", []),
            wav_path,
        )

        # Load 16kHz mono PCM WAV directly via numpy to bypass PyAV compatibility issues
        with wave.open(str(wav_path), "rb") as wf:
            pcm = wf.readframes(wf.getnframes())
        audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
        if audio_np.size == 0:
            raise RuntimeError("Selected audio track is empty.")

        # Try CUDA first; if libcublas/cudnn is missing during encode(), fall back cleanly to CPU int8
        def _run_whisper(device: str, compute_type: str):
            model = WhisperModel(model_size, device=device, compute_type=compute_type)
            segs_iter, info_obj = model.transcribe(
                audio_np,
                word_timestamps=True,
                vad_filter=True,
            )
            return list(segs_iter), info_obj

        try:
            segments_list, info = _run_whisper("cuda", "float16")
        except Exception as cuda_exc:
            log.warning("CUDA Whisper failed (%s); falling back to CPU int8", cuda_exc)
            segments_list, info = _run_whisper("cpu", "int8")

        words_per_line = max(1, int(project["captions"].get("words_per_line", 3)))
        all_words: list[dict[str, Any]] = []
        # Store all timestamps in ABSOLUTE clip seconds (+ trim_start) so trimming before or after
        # generating captions never desyncs preview or export!
        for seg in segments_list:
            if seg.words:
                for w in seg.words:
                    text = w.word.strip()
                    if text:
                        all_words.append({
                            "word": text,
                            "start": round(trim_start + float(w.start), 3),
                            "end": round(trim_start + float(w.end), 3),
                        })
            elif seg.text.strip():
                all_words.append({
                    "word": seg.text.strip(),
                    "start": round(trim_start + float(seg.start), 3),
                    "end": round(trim_start + float(seg.end), 3),
                })

        # Group into crisp TikTok-style short phrase chunks (words_per_line words or pause > 0.6s)
        grouped: list[dict[str, Any]] = []
        chunk: list[dict[str, Any]] = []
        for w in all_words:
            if chunk and (len(chunk) >= words_per_line or w["start"] - chunk[-1]["end"] > 0.6):
                grouped.append({
                    "start": chunk[0]["start"],
                    "end": chunk[-1]["end"],
                    "text": " ".join(item["word"] for item in chunk),
                    "words": chunk,
                })
                chunk = []
            chunk.append(w)
        if chunk:
            grouped.append({
                "start": chunk[0]["start"],
                "end": chunk[-1]["end"],
                "text": " ".join(item["word"] for item in chunk),
                "words": chunk,
            })

    project["captions"]["enabled"] = True
    project["captions"]["source"] = cap_source
    project["captions"]["timebase"] = "absolute"
    project["captions"]["segments"] = grouped
    save_project(clip_id, project)
    return {
        "clip_id": clip_id,
        "language": getattr(info, "language", "en"),
        "segments_count": len(grouped),
        "segments": grouped,
    }


def _hex_to_ass_bgr(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "&H00FFFFFF"
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b.upper()}{g.upper()}{r.upper()}"


def _ass_time(seconds: float) -> str:
    s = max(0.0, seconds)
    hrs = int(s // 3600)
    mins = int((s % 3600) // 60)
    secs = int(s % 60)
    cs = int(round((s - int(s)) * 100))
    if cs >= 100:
        cs = 99
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def _escape_ass(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def generate_ass_subtitles(
    captions_cfg: dict[str, Any],
    canvas_w: int,
    canvas_h: int,
    out_path: pathlib.Path,
    trim_start: float = 0.0,
    trim_end: float | None = None,
    kept_segments: list[tuple[float, float]] | None = None,
) -> pathlib.Path:
    """Render TikTok-style word-by-word active-highlight ASS subtitles (supports trim & jump cuts)."""
    font_size = int(captions_cfg.get("font_size", 68))
    # Scale font relative to 1920px height
    scaled_font = max(24, int(font_size * (canvas_h / 1920.0)))
    primary = _hex_to_ass_bgr(captions_cfg.get("text_color", "#FFFFFF"))
    highlight = _hex_to_ass_bgr(captions_cfg.get("highlight_color", "#FFE600"))
    style_name = captions_cfg.get("style", "tiktok_bold")
    uppercase = style_name in ("tiktok_bold", "tiktok_pop")

    pos_x = int(float(captions_cfg.get("x", 0.5)) * canvas_w)
    pos_y = int(float(captions_cfg.get("y", 0.76)) * canvas_h)

    font_family = str(captions_cfg.get("font_family") or "Noto Sans")
    bold_flag = -1 if captions_cfg.get("bold", True) else 0
    is_absolute = captions_cfg.get("timebase") == "absolute"

    # Build timeline remapper: maps clip time -> concatenated output time (accounting for trim & jump cuts)
    segs_kept: list[tuple[float, float]] = []
    if kept_segments:
        segs_kept = [(float(s), float(e)) for s, e in kept_segments if e > s]
    elif is_absolute:
        segs_kept = [(float(trim_start), float(trim_end) if trim_end is not None else 1e9)]

    def _map_interval(a: float, b: float) -> tuple[float, float] | None:
        if not is_absolute or not segs_kept:
            return (max(0.0, a), max(0.0, b)) if b > 0.0 else None
        out_cursor = 0.0
        for ks, ke in segs_kept:
            ov_s = max(a, ks)
            ov_e = min(b, ke)
            if ov_e > ov_s + 0.01:
                return (out_cursor + (ov_s - ks), out_cursor + (ov_e - ks))
            out_cursor += (ke - ks)
        return None

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {canvas_w}
PlayResY: {canvas_h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: TikTok,{font_family},{scaled_font},{primary},{highlight},&H00000000,&H80000000,{bold_flag},0,0,0,100,100,0,0,1,{max(3, scaled_font // 12)},{max(2, scaled_font // 22)},5,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    for seg in captions_cfg.get("segments", []):
        words = seg.get("words") or []
        if not words:
            mapped = _map_interval(float(seg["start"]), float(seg["end"]))
            if not mapped:
                continue
            text = _escape_ass(seg.get("text", "").upper() if uppercase else seg.get("text", ""))
            if text:
                events.append(
                    f"Dialogue: 0,{_ass_time(mapped[0])},{_ass_time(mapped[1])},TikTok,,0,0,0,,{{\\an5\\pos({pos_x},{pos_y})}}{text}"
                )
            continue

        # Emit one crisp dialogue line per active word so the active word pops in highlight color
        for i, active_w in enumerate(words):
            mapped = _map_interval(float(active_w["start"]), float(active_w["end"]))
            if not mapped:
                continue
            w_start, w_end = mapped
            if w_end <= w_start:
                w_end = w_start + 0.08
            parts = []
            for j, w in enumerate(words):
                txt = _escape_ass(w["word"].upper() if uppercase else w["word"])
                if j == i:
                    parts.append(f"{{\\c{highlight}\\fscx112\\fscy112}}{txt}{{\\c{primary}\\fscx100\\fscy100}}")
                else:
                    parts.append(txt)
            line_text = " ".join(parts)
            events.append(
                f"Dialogue: 0,{_ass_time(w_start)},{_ass_time(w_end)},TikTok,,0,0,0,,{{\\an5\\pos({pos_x},{pos_y})}}{line_text}"
            )

    out_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_path
