"""Modular FFmpeg NVENC exporter supporting aspect ratios, crop/zoom, webcam overlay/split,
selective 4-track audio mixing with auto-leveling, and TikTok ASS caption burn-in.
"""
from __future__ import annotations

import pathlib
import subprocess
import tempfile
import time
from typing import Any, Callable

from .border_render import render_webcam_border_asset
from .captions import generate_ass_subtitles
from .config import load_settings
from .library import compute_kept_segments, load_project
from .storage import verify_recordings_root

EXPORT_PRESETS: dict[str, dict[str, Any]] = {
    "high_quality": {
        "label": "High Quality (Full Res MP4)",
        "description": "Best quality at your selected canvas aspect ratio (TikTok, Shorts, YouTube)",
        "aspect_ratio": None,
        "cq": 19,
        "max_size_mb": None,
    },
    "discord_25mb": {
        "label": "Discord (< 25 MB)",
        "description": "Auto-sized bitrate to fit under Discord's 25 MB upload limit",
        "aspect_ratio": None,
        "cq": 24,
        "max_size_mb": 23.5,
    },
    "discord_10mb": {
        "label": "Discord (< 10 MB)",
        "description": "Compact bitrate to fit under Discord's 10 MB free upload limit",
        "aspect_ratio": None,
        "cq": 26,
        "max_size_mb": 9.2,
    },
}

# Backward-compatible aliases for older projects or MCP calls
_PRESET_ALIASES = {
    "shorts_1080x1920": "high_quality",
    "youtube_1440p": "high_quality",
    "native_ultrawide": "high_quality",
}


def resolve_canvas_dimensions(aspect_ratio: str, preset_id: str) -> tuple[int, int]:
    preset_id = _PRESET_ALIASES.get(preset_id, preset_id)
    if aspect_ratio == "9:16":
        return (720, 1280) if preset_id == "discord_10mb" else (1080, 1920)
    if aspect_ratio == "16:9":
        if preset_id == "discord_10mb":
            return (1280, 720)
        if preset_id == "discord_25mb":
            return (1920, 1080)
        return (2560, 1440)
    # 21:9 native
    if preset_id == "discord_10mb":
        return (1720, 720)
    if preset_id == "discord_25mb":
        return (2560, 1080)
    return (3440, 1440)


def _even(n: float) -> int:
    return max(2, int(round(n / 2.0)) * 2)


def export_clip(
    clip_id: str,
    preset_id: str | None = None,
    output_name: str | None = None,
    progress_cb: Callable[[float], None] | None = None,
) -> dict[str, Any]:
    cfg = load_settings()
    storage = verify_recordings_root(cfg, create=True, check_space=True)
    exports_dir = pathlib.Path(storage["root"]) / "Exports"
    exports_dir.mkdir(mode=0o700, exist_ok=True)

    clip, project = load_project(clip_id, cfg)
    preset_key = _PRESET_ALIASES.get(preset_id or project.get("export_preset", "high_quality"), preset_id or project.get("export_preset", "high_quality"))
    preset = EXPORT_PRESETS.get(preset_key, EXPORT_PRESETS["high_quality"])

    aspect_ratio = project.get("aspect_ratio", "9:16")
    out_w, out_h = resolve_canvas_dimensions(aspect_ratio, preset_key)

    trim_start = max(0.0, float(project.get("trim_start", 0.0)))
    trim_end = float(project.get("trim_end", clip["duration_seconds"]))
    if trim_end <= trim_start:
        trim_end = clip["duration_seconds"]
    duration = max(0.1, trim_end - trim_start)
    kept_segments = compute_kept_segments(trim_start, trim_end, project.get("cuts", []))
    effective_duration = max(0.1, sum(e - s for s, e in kept_segments))

    src_w = int(clip.get("video", {}).get("width") or 3440)
    src_h = int(clip.get("video", {}).get("height") or 1440)

    wc_cfg = project.get("webcam", {})
    use_webcam = bool(wc_cfg.get("enabled") and clip.get("webcam_path") and pathlib.Path(clip["webcam_path"]).is_file())
    wc_mode = wc_cfg.get("mode", "floating")

    # Compute gameplay target box (full canvas for floating/no-webcam, or bottom panel for split)
    if use_webcam and wc_mode == "split":
        split_ratio = max(0.15, min(0.65, float(wc_cfg.get("split_ratio", 0.35))))
        wc_panel_h = _even(out_h * split_ratio)
        game_panel_h = out_h - wc_panel_h
        game_panel_w = out_w
    else:
        wc_panel_h = 0
        game_panel_w, game_panel_h = out_w, out_h

    # Compute gameplay framing: supports BOTH zoom-in (>1.0) and zoom-out (down to 0.15x with black bars)
    crop_cfg = project.get("crop", {})
    zoom = max(0.15, min(4.0, float(crop_cfg.get("zoom", 1.0))))
    pan_x = max(0.0, min(1.0, float(crop_cfg.get("x", 0.5))))
    pan_y = max(0.0, min(1.0, float(crop_cfg.get("y", 0.5))))
    target_ar = game_panel_w / game_panel_h
    src_ar = src_w / src_h
    # Base fill dimensions at zoom=1.0
    if src_ar >= target_ar:
        base_h = game_panel_h
        base_w = game_panel_h * src_ar
    else:
        base_w = game_panel_w
        base_h = game_panel_w / src_ar
    scaled_w = _even(base_w * zoom)
    scaled_h = _even(base_h * zoom)

    ts = time.strftime("%Y%m%d_%H%M%S")
    safe_name = output_name or f"{clip_id}_{aspect_ratio.replace(':', 'x')}_{ts}.mp4"
    if not safe_name.endswith(".mp4"):
        safe_name += ".mp4"
    out_path = exports_dir / safe_name

    with tempfile.TemporaryDirectory(prefix="studio_export_") as tmpdir:
        inputs = [
            "-ss", f"{trim_start:.3f}",
            "-t", f"{duration:.3f}",
            "-i", clip["screen_path"],
        ]
        if use_webcam:
            sync_offset = float(wc_cfg.get("sync_offset", 0.0))
            wc_seek = max(0.0, trim_start - sync_offset)
            inputs += [
                "-ss", f"{wc_seek:.3f}",
                "-t", f"{duration:.3f}",
                "-i", clip["webcam_path"],
            ]

        filters: list[str] = []
        show_screen = bool(crop_cfg.get("enabled", True))
        if not show_screen:
            filters.append(f"color=c=black:s={game_panel_w}x{game_panel_h}:d={duration:.3f}[game]")
        elif scaled_w >= game_panel_w and scaled_h >= game_panel_h:
            cx = max(0, min(scaled_w - game_panel_w, int((scaled_w - game_panel_w) * pan_x)))
            cy = max(0, min(scaled_h - game_panel_h, int((scaled_h - game_panel_h) * pan_y)))
            filters.append(
                f"[0:v]scale={scaled_w}:{scaled_h}:flags=lanczos,"
                f"crop={game_panel_w}:{game_panel_h}:{cx}:{cy},setsar=1[game]"
            )
        else:
            # Zoomed out: place scaled gameplay on black canvas with exact pan position
            ox = int((game_panel_w - scaled_w) * pan_x)
            oy = int((game_panel_h - scaled_h) * pan_y)
            filters.append(f"color=c=black:s={game_panel_w}x{game_panel_h}:d={duration:.3f}[bg]")
            filters.append(f"[0:v]scale={scaled_w}:{scaled_h}:flags=lanczos,setsar=1[gscaled]")
            filters.append(f"[bg][gscaled]overlay={ox}:{oy}:shortest=1[game]")

        current_v = "[game]"
        next_in_idx = 2 if use_webcam else 1
        if use_webcam:
            if wc_mode == "split":
                filters.append(
                    f"[1:v]scale={out_w}:{wc_panel_h}:force_original_aspect_ratio=increase,"
                    f"crop={out_w}:{wc_panel_h},setsar=1[cam]"
                )
                filters.append("[cam][game]vstack=inputs=2[comp]")
                current_v = "[comp]"
            else:
                wc_shape = wc_cfg.get("shape", "rect")
                wc_w = _even(out_w * max(0.1, min(4.0, float(wc_cfg.get("width", 0.28)))))
                wc_h = wc_w if wc_shape == "circle" else _even(wc_w * 9.0 / 16.0)
                wc_x = int(out_w * float(wc_cfg["x"] if "x" in wc_cfg else 0.08))
                wc_y = int(out_h * float(wc_cfg["y"] if "y" in wc_cfg else 0.05))
                # Optional face-centered crop offset
                fc_x = float(wc_cfg.get("face_cx", 0.5)) if wc_cfg.get("face_center") else 0.5
                fc_y = float(wc_cfg.get("face_cy", 0.5)) if wc_cfg.get("face_center") else 0.5
                crop_expr = f"crop={wc_w}:{wc_h}:max(0\\,min(iw-{wc_w}\\,iw*{fc_x:.4f}-{wc_w}/2)):max(0\\,min(ih-{wc_h}\\,ih*{fc_y:.4f}-{wc_h}/2))"
                if wc_shape == "circle":
                    r = min(wc_w, wc_h) // 2
                    alpha_expr = f"if(lte(hypot(X-W/2,Y-H/2),{r}),255,0)"
                    filters.append(
                        f"[1:v]scale={wc_w}:{wc_h}:force_original_aspect_ratio=increase,"
                        f"{crop_expr},format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha_expr}'[cam]"
                    )
                else:
                    corner_frac = 0.0 if wc_shape == "square" else float(wc_cfg.get("corner_radius", 0.16 if wc_cfg.get("corner_style", "rounded") == "rounded" else 0.0))
                    if corner_frac > 0.01:
                        r = max(4, int(min(wc_w, wc_h) * min(0.45, corner_frac)))
                        alpha_expr = (
                            f"if(gt(abs(W/2-X),W/2-{r})*gt(abs(H/2-Y),H/2-{r}),"
                            f"if(lte(hypot({r}-(W/2-abs(W/2-X)),{r}-(H/2-abs(H/2-Y))),{r}),255,0),255)"
                        )
                        filters.append(
                            f"[1:v]scale={wc_w}:{wc_h}:force_original_aspect_ratio=increase,"
                            f"{crop_expr},format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha_expr}'[cam]"
                        )
                    else:
                        filters.append(
                            f"[1:v]scale={wc_w}:{wc_h}:force_original_aspect_ratio=increase,"
                            f"{crop_expr}[cam]"
                        )
                filters.append(f"[game][cam]overlay={wc_x}:{wc_y}:shortest=1[comp]")
                current_v = "[comp]"

                # Render static or animated webcam border (Solid / Pulse / Neon / Wave / Audio / Spin / Rainbow)
                border_asset = render_webcam_border_asset(
                    wc_cfg, wc_w, wc_h, duration, pathlib.Path(tmpdir),
                    audio_path=pathlib.Path(clip["screen_path"]) if wc_cfg.get("border_mode") == "audio" else None,
                    trim_start=trim_start,
                )
                if border_asset:
                    b_path, b_pad, is_still = border_asset
                    if is_still:
                        inputs += ["-loop", "1", "-t", f"{duration:.3f}", "-i", str(b_path)]
                    else:
                        inputs += ["-i", str(b_path)]
                    filters.append(
                        f"{current_v}[{next_in_idx}:v]overlay={wc_x - b_pad}:{wc_y - b_pad}:shortest=1[compb]"
                    )
                    current_v = "[compb]"
                    next_in_idx += 1

        # Audio track selection (embedded MKV + dynamic per-app external tracks) + per-channel volume + loudnorm
        audio_cfg = project.get("audio", {})
        enabled_map = audio_cfg.get("tracks", {})
        volumes_map = audio_cfg.get("volumes", {})
        root_dir = pathlib.Path(clip["screen_path"]).parent.parent

        chosen_tracks = []
        for t in clip.get("audio_tracks", []):
            tid = t["id"]
            is_on = enabled_map[tid] if tid in enabled_map else (tid != "mix")
            if not is_on:
                continue
            ext = t.get("external_file")
            ext_path = (root_dir / ext) if ext else None
            if ext and (not ext_path or not ext_path.is_file()):
                continue
            chosen_tracks.append((tid, int(t["index"]), ext_path, float(t.get("offset_seconds", 0.0))))

        audio_map: list[str] = []
        current_a: str | None = None
        if chosen_tracks:
            labels = []
            for pos, (tid, idx, ext_path, offset_s) in enumerate(chosen_tracks):
                vol = max(0.0, min(2.0, float(volumes_map.get(tid, 1.0))))
                lbl = f"[at{pos}]"
                if ext_path:
                    seek_ext = max(0.0, trim_start - offset_s)
                    delay_ms = max(0, int(round((offset_s - trim_start) * 1000)))
                    inputs += ["-ss", f"{seek_ext:.3f}", "-t", f"{duration:.3f}", "-i", str(ext_path)]
                    chain = f"[{next_in_idx}:a:0]volume={vol:.3f}"
                    if delay_ms > 0:
                        chain += f",adelay={delay_ms}|{delay_ms}"
                    filters.append(f"{chain}{lbl}")
                    next_in_idx += 1
                else:
                    filters.append(f"[0:a:{idx}]volume={vol:.3f}{lbl}")
                labels.append(lbl)
            if len(labels) == 1:
                chain = f"{labels[0]}loudnorm=I=-14:TP=-1.5:LRA=11[amixed]" if audio_cfg.get("auto_level", True) else f"{labels[0]}acopy[amixed]"
                filters.append(chain)
            else:
                mix_chain = f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0"
                if audio_cfg.get("auto_level", True):
                    filters.append(f"{mix_chain},loudnorm=I=-14:TP=-1.5:LRA=11[amixed]")
                else:
                    filters.append(f"{mix_chain},alimiter=limit=0.95[amixed]")
            current_a = "[amixed]"

        # Non-destructive Jump Cuts: splice kept segments seamlessly if 1+ cuts exist
        if len(kept_segments) > 1 or (len(kept_segments) == 1 and (kept_segments[0][0] > trim_start + 0.05 or kept_segments[0][1] < trim_end - 0.05)):
            n_k = len(kept_segments)
            v_splits = "".join(f"[vs{i}]" for i in range(n_k))
            filters.append(f"{current_v}split={n_k}{v_splits}")
            if current_a:
                a_splits = "".join(f"[as{i}]" for i in range(n_k))
                filters.append(f"{current_a}asplit={n_k}{a_splits}")
            concat_in = []
            for i, (ks, ke) in enumerate(kept_segments):
                rs = max(0.0, ks - trim_start)
                re_ = max(rs + 0.05, ke - trim_start)
                filters.append(f"[vs{i}]trim=start={rs:.3f}:end={re_:.3f},setpts=PTS-STARTPTS[vk{i}]")
                concat_in.append(f"[vk{i}]")
                if current_a:
                    filters.append(f"[as{i}]atrim=start={rs:.3f}:end={re_:.3f},asetpts=PTS-STARTPTS[ak{i}]")
                    concat_in.append(f"[ak{i}]")
            if current_a:
                filters.append(f"{''.join(concat_in)}concat=n={n_k}:v=1:a=1[vcut][acut]")
                current_v = "[vcut]"
                current_a = "[acut]"
            else:
                filters.append(f"{''.join(concat_in)}concat=n={n_k}:v=1:a=0[vcut]")
                current_v = "[vcut]"

        # Background Music Track (lined up on the RESULT clip timeline: [0 .. effective_duration])
        music_cfg = project.get("music") or {}
        music_file = pathlib.Path(str(music_cfg.get("file_path") or "")) if music_cfg.get("file_path") else None
        if music_cfg.get("enabled") and music_file and music_file.is_file():
            m_trim_start = max(0.0, float(music_cfg.get("trim_start", 0.0)))
            m_trim_end = float(music_cfg.get("trim_end", 0.0))
            m_track_dur = float(music_cfg.get("track_duration", 0.0))
            if m_trim_end <= m_trim_start and m_track_dur > m_trim_start:
                m_trim_end = m_track_dur
            m_offset = max(0.0, float(music_cfg.get("offset", 0.0)))
            m_vol = max(0.0, min(2.0, float(music_cfg.get("volume", 0.35))))
            m_fade_in = max(0.0, float(music_cfg.get("fade_in", 0.5)))
            m_fade_out = max(0.0, float(music_cfg.get("fade_out", 1.0)))
            m_loop = bool(music_cfg.get("loop", False))
            m_dur = min(max(0.0, m_trim_end - m_trim_start), max(0.0, effective_duration - m_offset))
            song_span = max(0.2, m_track_dur - m_trim_start) if m_track_dur > m_trim_start else m_dur
            if m_dur >= 0.05 and m_vol > 0.0:
                if m_loop and m_dur > song_span + 0.05:
                    if m_trim_start <= 0.02:
                        inputs += ["-stream_loop", "-1", "-t", f"{m_dur:.3f}", "-i", str(music_file)]
                        m_chain = f"[{next_in_idx}:a:0]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={m_vol:.3f}"
                    else:
                        loop_samples = max(1, int(round(song_span * 48000)))
                        inputs += ["-ss", f"{m_trim_start:.3f}", "-t", f"{song_span:.3f}", "-i", str(music_file)]
                        m_chain = (
                            f"[{next_in_idx}:a:0]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                            f"aloop=loop=-1:size={loop_samples},atrim=0:{m_dur:.3f},asetpts=PTS-STARTPTS,volume={m_vol:.3f}"
                        )
                else:
                    inputs += ["-ss", f"{m_trim_start:.3f}", "-t", f"{m_dur:.3f}", "-i", str(music_file)]
                    m_chain = f"[{next_in_idx}:a:0]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume={m_vol:.3f}"
                next_in_idx += 1
                fi = min(m_fade_in, m_dur * 0.45)
                fo = min(m_fade_out, m_dur * 0.45)
                if fi > 0.02:
                    m_chain += f",afade=t=in:st=0:d={fi:.3f}"
                if fo > 0.02:
                    m_chain += f",afade=t=out:st={max(0.0, m_dur - fo):.3f}:d={fo:.3f}"
                delay_ms = int(round(m_offset * 1000))
                if delay_ms > 0:
                    m_chain += f",adelay={delay_ms}|{delay_ms}"
                filters.append(f"{m_chain}[amusic]")
                if current_a:
                    filters.append(
                        f"{current_a}[amusic]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[afinal]"
                    )
                    current_a = "[afinal]"
                else:
                    filters.append(
                        f"[amusic]apad=whole_dur={effective_duration:.3f},atrim=0:{effective_duration:.3f},asetpts=PTS-STARTPTS,alimiter=limit=0.95[afinal]"
                    )
                    current_a = "[afinal]"

        if current_a:
            audio_map = ["-map", current_a]

        # Captions burn-in (applied AFTER jump cuts with remapped output-timeline timestamps!)
        cap_cfg = project.get("captions", {})
        if cap_cfg.get("enabled") and cap_cfg.get("segments"):
            ass_path = generate_ass_subtitles(
                cap_cfg, out_w, out_h, pathlib.Path(tmpdir) / "captions.ass",
                trim_start=trim_start, trim_end=trim_end, kept_segments=kept_segments,
            )
            escaped_ass = str(ass_path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
            filters.append(f"{current_v}ass='{escaped_ass}'[vfinal]")
            current_v = "[vfinal]"

        # Bitrate sizing for Discord presets vs CQ for Shorts/YouTube
        audio_kbps = 128 if preset.get("max_size_mb") else 192
        v_enc = ["-c:v", "h264_nvenc", "-preset", "p5", "-pix_fmt", "yuv420p"]
        if preset.get("max_size_mb"):
            target_total_kbps = int((preset["max_size_mb"] * 8192) / effective_duration)
            video_kbps = max(400, target_total_kbps - audio_kbps)
            v_enc += ["-rc", "vbr", "-b:v", f"{video_kbps}k", "-maxrate", f"{int(video_kbps * 1.25)}k", "-bufsize", f"{video_kbps * 2}k"]
        else:
            v_enc += ["-rc", "vbr", "-cq", str(preset.get("cq", 20)), "-b:v", "0"]

        cmd = [
            "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
            "-progress", "pipe:1",
            *inputs,
            "-filter_complex", ";".join(filters),
            "-map", current_v,
            *audio_map,
            *v_enc,
            "-c:a", "aac", "-b:a", f"{audio_kbps}k",
            "-movflags", "+faststart",
            str(out_path),
        ]

        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert proc.stdout is not None
        for line in proc.stdout:
            if line.startswith("out_time_us=") and progress_cb:
                try:
                    us = int(line.split("=", 1)[1].strip())
                    progress_cb(min(1.0, max(0.0, (us / 1_000_000.0) / effective_duration)))
                except ValueError:
                    pass
        _, stderr = proc.communicate(timeout=600)
        if proc.returncode != 0:
            out_path.unlink(missing_ok=True)
            raise RuntimeError(f"Export failed: {stderr.strip()[-600:]}")

    if progress_cb:
        progress_cb(1.0)

    return {
        "clip_id": clip_id,
        "output_path": str(out_path),
        "preset": preset_key,
        "width": out_w,
        "height": out_h,
        "duration_seconds": round(duration, 3),
        "size_mb": round(out_path.stat().st_size / (1024 * 1024), 2),
    }
