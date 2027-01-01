"""Qt6/QML bridge controller sharing the exact same headless engine as the MCP server."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import subprocess
import tempfile
import threading
import traceback
from typing import Any

from PySide6.QtCore import Property, QFileSystemWatcher, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QGuiApplication

from ..captions import transcribe_clip
from ..cli import daemon_alive, run_action, state_read
from ..config import load_settings, save_settings
from ..exporter import EXPORT_PRESETS, export_clip, resolve_canvas_dimensions
from ..face_track import track_webcam_face
from ..library import delete_clip, list_clips, load_project, patch_project, save_project
from ..logging_util import LOG_PATH, get_logger
from ..music import (
    CURATED_MOODS,
    compute_music_waveform,
    delete_downloaded_track,
    download_track,
    list_downloaded_tracks,
    search_openverse_music,
)
from ..storage import verify_recordings_root
from ..theme import THEME_STATE_DIR, list_caption_fonts, load_omarchy_theme, theme_fingerprint

log = get_logger("controller")

PREVIEW_AUDIO_DIR = pathlib.Path(tempfile.gettempdir()) / "screen-studio-audio"

VIDEO_THEMES: list[dict[str, Any]] = [
    {"id": "minimal", "label": "Minimal", "border_color": "#FFFFFF", "border_mode": "none", "highlight_color": "#FFE600", "text_color": "#FFFFFF", "font_family": "Noto Sans", "bold": True},
    {"id": "audio_react", "label": "Audio Reactive", "border_color": "#22D3EE", "border_mode": "audio", "highlight_color": "#22D3EE", "text_color": "#FFFFFF", "font_family": "Noto Sans", "bold": True},
    {"id": "neon_sign", "label": "Neon Sign", "border_color": "#FF2E93", "border_mode": "neon", "highlight_color": "#FF2E93", "text_color": "#FFFFFF", "font_family": "DejaVu Sans", "bold": True},
    {"id": "wave_cyan", "label": "Wave", "border_color": "#22D3EE", "border_mode": "wave", "highlight_color": "#22D3EE", "text_color": "#FFFFFF", "font_family": "Liberation Sans", "bold": True},
    {"id": "prism_spin", "label": "Prism Spin", "border_color": "#A855F7", "border_mode": "spin", "highlight_color": "#FFE600", "text_color": "#FFFFFF", "font_family": "Noto Sans", "bold": True},
    {"id": "rainbow_rgb", "label": "Rainbow", "border_color": "#FFFFFF", "border_mode": "rainbow", "highlight_color": "#4ADE80", "text_color": "#FFFFFF", "font_family": "DejaVu Sans", "bold": True},
    {"id": "gold_luxe", "label": "Gold Pulse", "border_color": "#FFD700", "border_mode": "pulse", "highlight_color": "#FFD700", "text_color": "#FFFFFF", "font_family": "Nimbus Sans", "bold": True},
    {"id": "clean_white", "label": "Clean White", "border_color": "#FFFFFF", "border_mode": "solid", "highlight_color": "#FFE600", "text_color": "#FFFFFF", "font_family": "Noto Sans", "bold": True},
]


class StudioController(QObject):
    clipsChanged = Signal()
    currentClipChanged = Signal()
    projectChanged = Signal()
    captureStatusChanged = Signal()
    settingsChanged = Signal()
    systemInfoChanged = Signal()
    busyChanged = Signal()
    exportProgressChanged = Signal()
    themeChanged = Signal()
    previewAudioChanged = Signal()
    audioEnvelopeChanged = Signal()
    waveformEnvelopeChanged = Signal()
    musicSearchChanged = Signal()
    downloadedMusicChanged = Signal()
    musicDownloadChanged = Signal()
    musicWaveformChanged = Signal()
    musicTrackApplied = Signal()
    toastMessage = Signal(str, bool)
    exportFinished = Signal(str, str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._clips: list[dict[str, Any]] = []
        self._current_clip: dict[str, Any] = {}
        self._project: dict[str, Any] = {}
        self._project_mtime: float = 0.0
        self._library_fp: str = ""
        self._capture_status: dict[str, Any] = {}
        self._settings: dict[str, Any] = load_settings()
        self._theme: dict[str, Any] = load_omarchy_theme()
        self._theme_fp: str = theme_fingerprint()
        self._caption_fonts: list[str] = list_caption_fonts()
        self._running_audio_apps: list[str] = []
        self._available_monitors: list[dict[str, Any]] = []
        self._available_mics: list[dict[str, Any]] = []
        self._available_webcams: list[dict[str, Any]] = []
        self._service_statuses: list[dict[str, Any]] = []
        self._storage_info: dict[str, Any] = {}
        self._busy_text: str = ""
        self._export_progress: float = 0.0
        self._preview_audio_url: str = ""
        self._audio_mix_key: str = ""
        self._audio_envelope: list[float] = []
        self._waveform_envelope: list[float] = []
        self._waveform_clip_id: str = ""
        self._music_results: list[dict[str, Any]] = []
        self._music_result_count: int = 0
        self._music_page: int = 1
        self._music_page_count: int = 1
        self._music_searching: bool = False
        self._music_search_error: str = ""
        self._music_search_seq: int = 0
        self._downloaded_music: list[dict[str, Any]] = list_downloaded_tracks()
        self._music_downloading_id: str = ""
        self._music_waveform_envelope: list[float] = []
        self._music_waveform_key: str = ""
        self._presets = [
            {"id": key, "label": val["label"], "description": val.get("description", "")}
            for key, val in EXPORT_PRESETS.items()
        ]

        PREVIEW_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

        # Kernel event-driven filesystem watcher (zero polling! Only active while Studio window is open)
        self._watcher = QFileSystemWatcher(self)
        self._watcher.directoryChanged.connect(self._on_fs_directory_changed)
        self._watcher.fileChanged.connect(self._on_fs_file_changed)
        self._refresh_debounce = QTimer(self)
        self._refresh_debounce.setSingleShot(True)
        self._refresh_debounce.setInterval(350)
        self._refresh_debounce.timeout.connect(self.refreshLibrary)

        self._setup_watchers()
        self.refreshCaptureStatus()
        self.refreshLibrary()

    def _setup_watchers(self) -> None:
        # Watch Clips/, Recordings/, Omarchy theme state, and runtime state.json via inotify
        paths_to_watch = []
        try:
            root = pathlib.Path(verify_recordings_root(self._settings, create=False, check_space=False)["root"])
            for sub in ("Clips", "Recordings"):
                d = root / sub
                if d.is_dir():
                    paths_to_watch.append(str(d))
        except Exception:
            pass
        if THEME_STATE_DIR.is_dir():
            paths_to_watch.append(str(THEME_STATE_DIR))
        runtime_state = pathlib.Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "screen-studio" if hasattr(os, "getuid") else None
        if runtime_state and runtime_state.is_dir():
            paths_to_watch.append(str(runtime_state))
        if paths_to_watch:
            self._watcher.addPaths(paths_to_watch)

    def _on_fs_directory_changed(self, path: str) -> None:
        if path.endswith(("Clips", "Recordings")):
            self._refresh_debounce.start()
        elif "omarchy/current" in path:
            fp = theme_fingerprint()
            if fp != self._theme_fp:
                self._theme_fp = fp
                self._theme = load_omarchy_theme()
                self.themeChanged.emit()
        elif "screen-studio" in path:
            self.refreshCaptureStatus()

    def _on_fs_file_changed(self, path: str) -> None:
        # Re-add watched file after atomic replace & reload project on external MCP edit
        if pathlib.Path(path).exists():
            self._watcher.addPath(path)
        proj_path_str = self._current_clip.get("project_path")
        if proj_path_str and path == proj_path_str:
            p = pathlib.Path(proj_path_str)
            if p.exists() and p.stat().st_mtime > self._project_mtime + 0.01:
                self._project_mtime = p.stat().st_mtime
                _, proj = load_project(self._current_clip["clip_id"])
                self._project = proj
                self.projectChanged.emit()
                self._schedule_preview_audio()

    # ---- Properties ----
    @Property("QVariantList", notify=clipsChanged)
    def clips(self) -> list[dict[str, Any]]:
        return self._clips

    @Property("QVariantMap", notify=currentClipChanged)
    def currentClip(self) -> dict[str, Any]:
        return self._current_clip

    @Property("QVariantMap", notify=projectChanged)
    def project(self) -> dict[str, Any]:
        return self._project

    @Property("QVariantMap", notify=captureStatusChanged)
    def captureStatus(self) -> dict[str, Any]:
        return self._capture_status

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self) -> dict[str, Any]:
        return self._settings

    @Property("QVariantList", notify=audioEnvelopeChanged)
    def audioEnvelope(self) -> list[float]:
        return self._audio_envelope

    @Property("QVariantList", notify=waveformEnvelopeChanged)
    def waveformEnvelope(self) -> list[float]:
        return self._waveform_envelope

    @Property("QVariantList", notify=musicSearchChanged)
    def musicResults(self) -> list[dict[str, Any]]:
        return self._music_results

    @Property(int, notify=musicSearchChanged)
    def musicResultCount(self) -> int:
        return self._music_result_count

    @Property(int, notify=musicSearchChanged)
    def musicPage(self) -> int:
        return self._music_page

    @Property(int, notify=musicSearchChanged)
    def musicPageCount(self) -> int:
        return self._music_page_count

    @Property(bool, notify=musicSearchChanged)
    def musicSearching(self) -> bool:
        return self._music_searching

    @Property(str, notify=musicSearchChanged)
    def musicSearchError(self) -> str:
        return self._music_search_error

    @Property("QVariantList", notify=downloadedMusicChanged)
    def downloadedMusic(self) -> list[dict[str, Any]]:
        return self._downloaded_music

    @Property(str, notify=musicDownloadChanged)
    def musicDownloadingId(self) -> str:
        return self._music_downloading_id

    @Property("QVariantList", notify=musicWaveformChanged)
    def musicWaveformEnvelope(self) -> list[float]:
        return self._music_waveform_envelope

    @Property("QVariantList", constant=True)
    def musicMoods(self) -> list[dict[str, str]]:
        return CURATED_MOODS

    @Property("QVariantList", constant=True)
    def exportPresets(self) -> list[dict[str, Any]]:
        return self._presets

    @Property("QVariantList", constant=True)
    def videoThemes(self) -> list[dict[str, Any]]:
        return VIDEO_THEMES

    @Property("QVariantList", constant=True)
    def captionFonts(self) -> list[str]:
        return self._caption_fonts

    @Property("QVariantList", notify=settingsChanged)
    def runningAudioApps(self) -> list[str]:
        return self._running_audio_apps

    @Property("QVariantList", notify=systemInfoChanged)
    def availableMonitors(self) -> list[dict[str, Any]]:
        return self._available_monitors

    @Property("QVariantList", notify=systemInfoChanged)
    def availableMics(self) -> list[dict[str, Any]]:
        return self._available_mics

    @Property("QVariantList", notify=systemInfoChanged)
    def availableWebcams(self) -> list[dict[str, Any]]:
        return self._available_webcams

    @Property("QVariantList", notify=systemInfoChanged)
    def serviceStatuses(self) -> list[dict[str, Any]]:
        return self._service_statuses

    @Property("QVariantMap", notify=systemInfoChanged)
    def storageInfo(self) -> dict[str, Any]:
        return self._storage_info

    @Property(str, notify=busyChanged)
    def busyText(self) -> str:
        return self._busy_text

    @Property("QVariantMap", notify=themeChanged)
    def theme(self) -> dict[str, Any]:
        return self._theme

    @Property(float, notify=exportProgressChanged)
    def exportProgress(self) -> float:
        return self._export_progress

    @Property(str, notify=previewAudioChanged)
    def previewAudioUrl(self) -> str:
        return self._preview_audio_url

    @Property(str, constant=True)
    def logPath(self) -> str:
        return str(LOG_PATH)

    @Property(str, constant=True)
    def recordingsRoot(self) -> str:
        try:
            return verify_recordings_root(self._settings, create=False, check_space=False)["root"]
        except Exception:
            return str(pathlib.Path.home() / "Videos/ScreenStudio")

    @Slot(str, str, result=str)
    def previewExportResolution(self, aspect_ratio: str, preset_id: str) -> str:
        w, h = resolve_canvas_dimensions(aspect_ratio or "9:16", preset_id or "high_quality")
        return f"{w}×{h}"

    def _set_busy(self, text: str) -> None:
        self._busy_text = text
        self.busyChanged.emit()

    # ---- Auto-Refresh Watchers (Library, Omarchy Theme, MCP Project Edits) ----
    def _compute_library_fp(self) -> str:
        try:
            root = pathlib.Path(verify_recordings_root(self._settings, create=False, check_space=False)["root"])
            parts = []
            for folder in ("Clips", "Recordings"):
                d = root / folder
                if d.is_dir():
                    for f in sorted(d.iterdir()):
                        if f.suffix in (".mkv", ".json") and not f.name.startswith("."):
                            st = f.stat()
                            parts.append(f"{folder}/{f.name}:{st.st_mtime_ns}:{st.st_size}")
            return hashlib.md5("\n".join(parts).encode()).hexdigest()
        except Exception:
            return ""

    def _on_poll(self) -> None:
        self.refreshCaptureStatus()
        fp = theme_fingerprint()
        if fp != self._theme_fp:
            self._theme_fp = fp
            self._theme = load_omarchy_theme()
            self.themeChanged.emit()

        # Auto-refresh library & filmstrip when a new clip/recording or webcam pairing arrives
        lib_fp = self._compute_library_fp()
        if lib_fp and lib_fp != self._library_fp:
            self._library_fp = lib_fp
            self.refreshLibrary()

        # Live-reload .project.json if an AI updated it via MCP
        proj_path_str = self._current_clip.get("project_path")
        if proj_path_str:
            p = pathlib.Path(proj_path_str)
            if p.exists():
                mtime = p.stat().st_mtime
                if mtime > self._project_mtime + 0.01:
                    self._project_mtime = mtime
                    _, proj = load_project(self._current_clip["clip_id"])
                    self._project = proj
                    self.projectChanged.emit()
                    self._schedule_preview_audio()

    @Slot()
    def refreshCaptureStatus(self) -> None:
        running = daemon_alive()
        st = state_read() if running else {}
        rec = st.get("active_recording")
        mode = "inactive"
        if running:
            mode = ("highlight" if rec.get("kind") == "recording_retro" else "manual") if rec else "replay"
        new_status = {
            "running": running,
            "mode": mode,
            "buffered_seconds": st.get("buffered_seconds", 0),
            "ring_ram_mb": st.get("ring_ram_mb", 0),
        }
        if new_status != self._capture_status:
            self._capture_status = new_status
            self.captureStatusChanged.emit()

    # ---- Live Multi-Track Audio Preview ----
    def _schedule_preview_audio(self) -> None:
        if not self._current_clip or not self._current_clip.get("screen_path"):
            if self._preview_audio_url:
                self._preview_audio_url = ""
                self.previewAudioChanged.emit()
            return
        clip = dict(self._current_clip)
        audio_cfg = dict(self._project.get("audio", {}))
        tracks_map = audio_cfg.get("tracks", {})
        vols_map = audio_cfg.get("volumes", {})
        root_dir = pathlib.Path(clip["screen_path"]).parent.parent
        chosen = []
        for t in clip.get("audio_tracks", []):
            tid = t["id"]
            # Default newly attached dynamic app tracks to ON unless user explicitly disabled them
            is_on = tracks_map[tid] if tid in tracks_map else (tid != "mix")
            if not is_on:
                continue
            ext = t.get("external_file")
            ext_path = str(root_dir / ext) if ext and (root_dir / ext).is_file() else None
            if ext and not ext_path:
                continue
            chosen.append((
                tid,
                int(t["index"]),
                round(max(0.0, min(2.0, float(vols_map.get(tid, 1.0)))), 2),
                ext_path,
                float(t.get("offset_seconds", 0.0)),
            ))
        key = f"{clip['clip_id']}:{chosen}"
        if key == self._audio_mix_key:
            return
        self._audio_mix_key = key

        if not chosen:
            self._preview_audio_url = ""
            self._audio_envelope = []
            self.previewAudioChanged.emit()
            self.audioEnvelopeChanged.emit()
            return

        digest = hashlib.md5(key.encode()).hexdigest()[:10]
        out_wav = PREVIEW_AUDIO_DIR / f"{clip['clip_id']}_{digest}.wav"
        if out_wav.exists() and out_wav.stat().st_size > 0:
            self._preview_audio_url = f"file://{out_wav}"
            self.previewAudioChanged.emit()
            threading.Thread(target=self._compute_audio_envelope, args=(out_wav, key), daemon=True).start()
            return

        def _worker():
            try:
                tmp_wav = out_wav.with_suffix(".tmp.wav")
                cmd = ["/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", clip["screen_path"]]
                ext_input_idx = 1
                parts = []
                labels = []
                for pos, (_, idx, vol, ext_path, offset_s) in enumerate(chosen):
                    if ext_path:
                        cmd += ["-i", ext_path]
                        delay_ms = max(0, int(round(offset_s * 1000)))
                        chain = f"[{ext_input_idx}:a:0]volume={vol:.2f}"
                        if delay_ms > 0:
                            chain += f",adelay={delay_ms}|{delay_ms}"
                        ext_input_idx += 1
                    else:
                        chain = f"[0:a:{idx}]volume={vol:.2f}"
                    parts.append(f"{chain}[t{pos}]")
                    labels.append(f"[t{pos}]")
                if len(labels) == 1:
                    fc = f"{parts[0]};{labels[0]}alimiter=limit=0.95[aout]"
                else:
                    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,alimiter=limit=0.95[aout]"
                cmd += [
                    "-filter_complex", fc,
                    "-map", "[aout]",
                    "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2",
                    str(tmp_wav),
                ]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if res.returncode == 0 and tmp_wav.exists():
                    tmp_wav.replace(out_wav)
                    if self._audio_mix_key == key:
                        self._preview_audio_url = f"file://{out_wav}"
                        self.previewAudioChanged.emit()
                        self._compute_audio_envelope(out_wav, key)
                else:
                    log.error("Preview audio mix failed: %s", res.stderr[-400:])
            except Exception as exc:
                log.exception("Preview audio worker error: %s", exc)

        threading.Thread(target=_worker, daemon=True).start()

    def _schedule_waveform_envelope(self) -> None:
        """Always build the timeline waveform from Mic + Discord (falling back to track 0), independent of mute state."""
        if not self._current_clip or not self._current_clip.get("screen_path"):
            self._waveform_envelope = []
            self._waveform_clip_id = ""
            self.waveformEnvelopeChanged.emit()
            return
        clip = dict(self._current_clip)
        cid = clip["clip_id"]
        if cid == self._waveform_clip_id and self._waveform_envelope:
            return
        self._waveform_clip_id = cid
        cache_json = PREVIEW_AUDIO_DIR / f"{cid}_waveform_mic_discord.json"
        if cache_json.exists():
            try:
                data = json.loads(cache_json.read_text(encoding="utf-8"))
                if isinstance(data, list) and data:
                    self._waveform_envelope = data
                    self.waveformEnvelopeChanged.emit()
                    return
            except Exception:
                pass

        def _worker():
            try:
                import wave
                import numpy as np
                root_dir = pathlib.Path(clip["screen_path"]).parent.parent
                tracks = clip.get("audio_tracks", [])
                chosen = []
                for t in tracks:
                    tid = str(t.get("id", "")).lower()
                    lbl = str(t.get("label", "")).lower()
                    is_voice = (tid == "mic" or "mic" in lbl or "discord" in tid or "discord" in lbl or "webrtc" in lbl)
                    if not is_voice:
                        continue
                    ext = t.get("external_file")
                    ext_path = (root_dir / ext) if ext else None
                    if ext and (not ext_path or not ext_path.is_file()):
                        continue
                    chosen.append((int(t.get("index", 0)), ext_path, float(t.get("offset_seconds", 0.0))))
                if not chosen:
                    chosen = [(0, None, 0.0)]

                tmp_wav = PREVIEW_AUDIO_DIR / f"{cid}_wf.tmp.wav"
                cmd = ["/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", "-i", clip["screen_path"]]
                ext_in = 1
                parts, labels = [], []
                for pos, (idx, ext_path, offset_s) in enumerate(chosen):
                    lbl = f"[w{pos}]"
                    if ext_path:
                        cmd += ["-i", str(ext_path)]
                        delay_ms = max(0, int(round(offset_s * 1000)))
                        ch = f"[{ext_in}:a:0]aformat=channel_layouts=mono"
                        if delay_ms > 0:
                            ch += f",adelay={delay_ms}"
                        parts.append(f"{ch}{lbl}")
                        ext_in += 1
                    else:
                        parts.append(f"[0:a:{idx}]aformat=channel_layouts=mono{lbl}")
                    labels.append(lbl)
                if len(labels) == 1:
                    fc = f"{parts[0]};{labels[0]}acopy[wout]"
                else:
                    fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0[wout]"
                cmd += ["-filter_complex", fc, "-map", "[wout]", "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le", str(tmp_wav)]
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if res.returncode != 0 or not tmp_wav.exists():
                    return
                with wave.open(str(tmp_wav), "rb") as wf:
                    sr = wf.getframerate()
                    raw = wf.readframes(wf.getnframes())
                tmp_wav.unlink(missing_ok=True)
                samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                step = max(1, int(sr * 0.05))  # 20 bins/sec
                n_bins = len(samples) // step
                if n_bins <= 0:
                    env: list[float] = []
                else:
                    bins = samples[: n_bins * step].reshape(n_bins, step)
                    rms = np.sqrt(np.mean(bins * bins, axis=1))
                    p95 = float(np.percentile(rms, 95))
                    scale = max(0.025, p95)
                    env = [round(float(v), 3) for v in np.clip(rms / scale, 0.0, 1.0)]
                try:
                    cache_json.write_text(json.dumps(env), encoding="utf-8")
                except Exception:
                    pass
                if self._waveform_clip_id == cid:
                    self._waveform_envelope = env
                    self.waveformEnvelopeChanged.emit()
            except Exception as exc:
                log.warning("Waveform envelope error: %s", exc)

        threading.Thread(target=_worker, daemon=True).start()

    def _compute_audio_envelope(self, wav_path: pathlib.Path, mix_key: str) -> None:
        """Compute a lightweight 20fps (50ms) normalized RMS amplitude envelope for audio-reactive borders."""
        try:
            import wave
            import numpy as np
            with wave.open(str(wav_path), "rb") as wf:
                sr = wf.getframerate()
                nch = wf.getnchannels()
                raw = wf.readframes(wf.getnframes())
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            if nch > 1:
                samples = samples.reshape(-1, nch).mean(axis=1)
            step = max(1, int(sr * 0.05))  # 20 bins/sec
            n_bins = len(samples) // step
            if n_bins <= 0:
                env: list[float] = []
            else:
                bins = samples[: n_bins * step].reshape(n_bins, step)
                rms = np.sqrt(np.mean(bins * bins, axis=1))
                p95 = float(np.percentile(rms, 95))
                scale = max(0.035, p95)
                norm = np.clip(rms / scale, 0.0, 1.0)
                env = [round(float(v), 3) for v in norm]
            if self._audio_mix_key == mix_key:
                self._audio_envelope = env
                self.audioEnvelopeChanged.emit()
        except Exception as exc:
            log.warning("Audio envelope computation failed: %s", exc)

    # ---- Library ----
    @Slot()
    def refreshLibrary(self) -> None:
        try:
            self._clips = list_clips(generate_thumbs=True)
            self._library_fp = self._compute_library_fp()
            self.clipsChanged.emit()
            if not self._current_clip and self._clips:
                self.selectClip(self._clips[0]["clip_id"])
            elif self._current_clip:
                cid = self._current_clip["clip_id"]
                matched = next((c for c in self._clips if c["clip_id"] == cid), None)
                if not matched:
                    self._current_clip = {}
                    self._project = {}
                    self.currentClipChanged.emit()
                    self.projectChanged.emit()
                elif (
                    matched.get("webcam_path") != self._current_clip.get("webcam_path")
                    or matched.get("audio_tracks") != self._current_clip.get("audio_tracks")
                ):
                    # Webcam or dynamic per-app audio tracks just finished pairing — reload current clip!
                    if matched.get("audio_tracks") != self._current_clip.get("audio_tracks"):
                        self._waveform_clip_id = ""
                        stale_wf = PREVIEW_AUDIO_DIR / f"{cid}_waveform_mic_discord.json"
                        stale_wf.unlink(missing_ok=True)
                    self.selectClip(cid)
        except Exception as exc:
            log.exception("Library refresh error: %s", exc)
            self.toastMessage.emit(f"Library error: {exc}", True)

    @Slot(str)
    def selectClip(self, clip_id: str) -> None:
        try:
            clip, proj = load_project(clip_id)
            self._current_clip = clip
            self._project = proj
            p = pathlib.Path(clip["project_path"])
            self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
            if p.exists():
                self._watcher.addPath(str(p))
            self._audio_mix_key = ""
            self.currentClipChanged.emit()
            self.projectChanged.emit()
            self._schedule_preview_audio()
            self._schedule_waveform_envelope()
            self._schedule_music_waveform()
        except Exception as exc:
            log.exception("Could not open clip %s: %s", clip_id, exc)
            self.toastMessage.emit(f"Could not open clip: {exc}", True)

    @Slot(str)
    def patchCurrentProject(self, patch_json: str) -> None:
        if not self._current_clip:
            return
        try:
            patch = json.loads(patch_json)
            cid = self._current_clip["clip_id"]
            updated = patch_project(cid, patch)
            p = pathlib.Path(self._current_clip["project_path"])
            self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
            self._project = updated
            self.projectChanged.emit()
            if "audio" in patch:
                self._schedule_preview_audio()
            if "music" in patch:
                self._schedule_music_waveform()
        except Exception as exc:
            log.exception("Save project error: %s", exc)
            self.toastMessage.emit(f"Save error: {exc}", True)

    @Slot(str)
    def applyVideoTheme(self, theme_id: str) -> None:
        t = next((x for x in VIDEO_THEMES if x["id"] == theme_id), None)
        if not t or not self._current_clip:
            return
        self.patchCurrentProject(json.dumps({
            "video_theme": t["id"],
            "webcam": {
                "border_color": t["border_color"],
                "border_mode": t["border_mode"],
            },
            "captions": {
                "highlight_color": t["highlight_color"],
                "text_color": t.get("text_color", "#FFFFFF"),
                "font_family": t["font_family"],
                "bold": t.get("bold", True),
            },
        }))

    @Slot(int, str)
    def updateCaptionText(self, seg_index: int, new_text: str) -> None:
        if not self._current_clip:
            return
        segs = list(self._project.get("captions", {}).get("segments", []))
        if not (0 <= seg_index < len(segs)):
            return
        seg = dict(segs[seg_index])
        seg["text"] = new_text.strip()
        words_raw = [w for w in seg["text"].split() if w]
        old_words = list(seg.get("words") or [])
        if words_raw:
            if len(words_raw) == len(old_words):
                # Same word count: preserve exact Whisper per-word timings!
                seg["words"] = [
                    {"word": w, "start": old_words[i]["start"], "end": old_words[i]["end"]}
                    for i, w in enumerate(words_raw)
                ]
            else:
                # Word count changed: weight durations proportionally by character length
                start = float(seg["start"])
                end = float(seg["end"])
                span = max(0.08, end - start)
                weights = [max(1, len(w)) for w in words_raw]
                total_w = float(sum(weights))
                cur = start
                new_words = []
                for w, wt in zip(words_raw, weights):
                    dur = span * (wt / total_w)
                    nxt = min(end, cur + dur)
                    new_words.append({"word": w, "start": round(cur, 3), "end": round(nxt, 3)})
                    cur = nxt
                seg["words"] = new_words
        else:
            seg["words"] = []
        segs[seg_index] = seg
        self._project["captions"]["segments"] = segs
        save_project(self._current_clip["clip_id"], self._project)
        p = pathlib.Path(self._current_clip["project_path"])
        self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
        self.projectChanged.emit()

    @Slot(str)
    def deleteClipById(self, clip_id: str) -> None:
        try:
            delete_clip(clip_id, delete_webcam=True)
            self.toastMessage.emit(f"Deleted {clip_id}", False)
            self.refreshLibrary()
        except Exception as exc:
            log.exception("Delete failed: %s", exc)
            self.toastMessage.emit(f"Delete failed: {exc}", True)

    # ---- Captions ----
    @Slot(str)
    def generateCaptions(self, source: str) -> None:
        if not self._current_clip or self._busy_text:
            return
        cid = self._current_clip["clip_id"]
        self._set_busy("Transcribing (GPU)…")

        def _worker():
            try:
                log.info("Starting caption transcription for %s (source=%s)", cid, source)
                res = transcribe_clip(cid, source=source)
                _, proj = load_project(cid)
                self._project = proj
                p = pathlib.Path(self._current_clip["project_path"])
                self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
                self.projectChanged.emit()
                self.toastMessage.emit(f"Generated {res['segments_count']} caption phrases", False)
            except Exception as exc:
                log.error("Captions failed for %s: %s\n%s", cid, exc, traceback.format_exc())
                self.toastMessage.emit(f"Captions failed: {exc}", True)
            finally:
                self._set_busy("")

        threading.Thread(target=_worker, daemon=True).start()

    # ---- Export ----
    @Slot(str, str)
    def exportCurrentWithName(self, preset_id: str, output_name: str) -> None:
        if not self._current_clip or self._busy_text:
            return
        cid = self._current_clip["clip_id"]
        self._export_progress = 0.01
        self.exportProgressChanged.emit()
        self._set_busy("Exporting MP4…")

        def _on_prog(val: float):
            self._export_progress = val
            self.exportProgressChanged.emit()

        def _worker():
            try:
                res = export_clip(cid, preset_id=preset_id, output_name=output_name.strip() or None, progress_cb=_on_prog)
                summary = f"Exported {res['width']}×{res['height']} ({res['size_mb']} MB)"
                self.exportFinished.emit(res["output_path"], summary)
                self.toastMessage.emit(summary, False)
            except Exception as exc:
                log.error("Export failed for %s: %s\n%s", cid, exc, traceback.format_exc())
                self.toastMessage.emit(f"Export failed: {exc}", True)
            finally:
                self._export_progress = 0.0
                self.exportProgressChanged.emit()
                self._set_busy("")

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str)
    def exportCurrent(self, preset_id: str) -> None:
        self.exportCurrentWithName(preset_id, "")

    # ---- Capture & Settings ----
    @Slot(str)
    def triggerCaptureAction(self, action: str) -> None:
        def _worker():
            try:
                run_action(action)
                self.refreshCaptureStatus()
            except Exception as exc:
                log.error("Capture action %s failed: %s", action, exc)
                self.toastMessage.emit(str(exc), True)

        threading.Thread(target=_worker, daemon=True).start()

    @Slot()
    def refreshRunningAudioApps(self) -> None:
        apps: set[str] = set()
        try:
            res = subprocess.run(["/usr/bin/pactl", "list", "sink-inputs"], capture_output=True, text=True, timeout=3)
            for m in re.finditer(r'application\.name\s*=\s*"([^"]+)"', res.stdout):
                name = m.group(1).strip()
                if name and name != "Screen Studio":
                    apps.add(name)
        except OSError:
            pass
        self._running_audio_apps = sorted(apps)
        self.settingsChanged.emit()

    @Slot(str)
    def toggleTrackedAudioApp(self, app_name: str) -> None:
        cfg = load_settings()
        apps = list(cfg.get("audio_apps") or [])
        existing = [a for a in apps if a.get("app") == app_name]
        if existing:
            apps = [a for a in apps if a.get("app") != app_name]
        else:
            slug = re.sub(r"[^a-z0-9]+", "_", app_name.lower()).strip("_") or "app"
            apps.append({"id": slug, "label": app_name, "app": app_name})
        cfg["audio_apps"] = apps
        save_settings(cfg)
        self._settings = cfg
        self.settingsChanged.emit()

    @Slot()
    def computeFaceTrack(self) -> None:
        if not self._current_clip or self._busy_text:
            return
        cid = self._current_clip["clip_id"]
        self._set_busy("Tracking face…")

        def _worker():
            try:
                res = track_webcam_face(cid)
                _, proj = load_project(cid)
                self._project = proj
                p = pathlib.Path(self._current_clip["project_path"])
                self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
                self.projectChanged.emit()
                self.toastMessage.emit(f"Face centered ({res['detections']} frames tracked)", False)
            except Exception as exc:
                log.error("Face track failed for %s: %s", cid, exc)
                self.toastMessage.emit(f"Face tracking failed: {exc}", True)
            finally:
                self._set_busy("")

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str)
    def updateSettings(self, patch_json: str) -> None:
        try:
            patch = json.loads(patch_json)
            cfg = load_settings()
            att_changed = "mic_attenuation_db" in patch and patch["mic_attenuation_db"] != cfg.get("mic_attenuation_db")
            vad_changed = "mic_vad_threshold" in patch and patch["mic_vad_threshold"] != cfg.get("mic_vad_threshold")
            for k, v in patch.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
            save_settings(cfg)
            self._settings = cfg
            self.settingsChanged.emit()
            if att_changed or vad_changed:
                mic_conf = pathlib.Path.home() / ".config/screen-studio/recording-mic.conf"
                if mic_conf.exists():
                    db = max(6, min(100, int(cfg.get("mic_attenuation_db", 80))))
                    vad = max(0.0, min(99.0, float(cfg.get("mic_vad_threshold", 85))))
                    text = mic_conf.read_text()
                    text = re.sub(r'"Attenuation Limit \(dB\)"\s*=\s*[0-9.]+', f'"Attenuation Limit (dB)" = {db}', text)
                    text = re.sub(r'"VAD Threshold \(%\)"\s*=\s*[0-9.]+', f'"VAD Threshold (%)" = {vad:.1f}', text)
                    mic_conf.write_text(text)
                    subprocess.run(["/usr/bin/systemctl", "--user", "restart", "screen-studio-mic.service"], check=False, timeout=5)
            if daemon_alive():
                run_action("reload-config")
            self.refreshSystemDevices()
            self.toastMessage.emit("Settings saved & applied", False)
        except Exception as exc:
            log.exception("Settings error: %s", exc)
            self.toastMessage.emit(f"Settings error: {exc}", True)

    @Slot()
    def refreshSystemDevices(self) -> None:
        """Scan monitors, PipeWire mics, V4L2 webcams, storage free space, and systemd services."""
        def _worker():
            monitors: list[dict[str, Any]] = [{"id": "", "label": "Auto (Primary Monitor)"}]
            try:
                res = subprocess.run(["/usr/bin/hyprctl", "monitors", "-j"], capture_output=True, text=True, timeout=3)
                if res.returncode == 0:
                    for m in json.loads(res.stdout):
                        if not m.get("disabled"):
                            name = m.get("name", "")
                            desc = f"{name} · {m.get('width')}×{m.get('height')}@{round(float(m.get('refreshRate', 60)))}Hz"
                            if m.get("model"):
                                desc += f" ({m['model']})"
                            monitors.append({"id": name, "label": desc})
            except Exception:
                pass

            mics: list[dict[str, Any]] = []
            try:
                res = subprocess.run(["/usr/bin/pactl", "-f", "json", "list", "sources"], capture_output=True, text=True, timeout=3)
                if res.returncode == 0 and res.stdout.strip():
                    for src in json.loads(res.stdout):
                        nid = str(src.get("name") or "")
                        if not nid or nid.endswith(".monitor"):
                            continue
                        desc = str(src.get("description") or nid).strip()
                        if nid == "screen_studio_mic":
                            lbl = desc if desc != nid else "Screen Studio Mic (Filtered)"
                        else:
                            lbl = re.sub(r"\s+Analog Stereo$", "", desc)
                        mics.append({"id": nid, "label": lbl})
            except Exception:
                pass

            webcams: list[dict[str, Any]] = []
            seen_dev_targets: set[str] = set()
            by_id = pathlib.Path("/dev/v4l/by-id")
            if by_id.is_dir():
                for p in sorted(by_id.iterdir()):
                    if not p.name.endswith("-video-index0"):
                        continue
                    try:
                        real = p.resolve()
                        seen_dev_targets.add(str(real))
                        name_p = pathlib.Path("/sys/class/video4linux") / real.name / "name"
                        friendly = name_p.read_text().strip() if name_p.exists() else p.name
                        if ":" in friendly:
                            lhs, rhs = [x.strip() for x in friendly.split(":", 1)]
                            friendly = rhs if rhs.lower().startswith(lhs.lower()[:6]) else friendly
                        webcams.append({"id": str(p), "label": f"{friendly} ({real.name})"})
                    except OSError:
                        pass
            # Only fall back to /dev/video* if no /dev/v4l/by-id physical cameras were found (skipping loopback & metadata nodes)
            if not webcams:
                for p in sorted(pathlib.Path("/dev").glob("video*")):
                    if str(p) in seen_dev_targets:
                        continue
                    sys_dir = pathlib.Path("/sys/class/video4linux") / p.name
                    name_p = sys_dir / "name"
                    idx_p = sys_dir / "index"
                    if not name_p.exists():
                        continue
                    if idx_p.exists() and idx_p.read_text().strip() != "0":
                        continue
                    lbl = name_p.read_text().strip()
                    if not lbl or "shared-" in lbl.lower() or "loopback" in lbl.lower():
                        continue
                    webcams.append({"id": str(p), "label": f"{lbl} ({p.name})"})

            svc_defs = [
                ("screen-studio-replay.service", "Replay Buffer"),
                ("screen-studio-audio-ring.service", "Per-App Audio Ring"),
                ("screen-studio-webcam.service", "Webcam Ring"),
                ("screen-studio-mic.service", "Mic Noise Filter"),
                ("screen-studio-camera-broker.service", "Shared Camera Broker"),
            ]
            services: list[dict[str, Any]] = []
            for unit, label in svc_defs:
                active = False
                state_txt = "inactive"
                try:
                    r = subprocess.run(["/usr/bin/systemctl", "--user", "is-active", unit], capture_output=True, text=True, timeout=2)
                    state_txt = r.stdout.strip() or "inactive"
                    active = (state_txt == "active")
                except Exception:
                    pass
                services.append({"unit": unit, "label": label, "active": active, "state": state_txt})

            storage: dict[str, Any] = {}
            try:
                storage = verify_recordings_root(self._settings, create=False, check_space=False)
            except Exception as exc:
                storage = {"root": str(self._settings.get("recordings_root") or ""), "free_gib": 0, "error": str(exc)}

            self._available_monitors = monitors
            self._available_mics = mics
            self._available_webcams = webcams
            self._service_statuses = services
            self._storage_info = storage
            self.systemInfoChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str)
    def restartService(self, unit: str) -> None:
        def _worker():
            units = (
                [
                    "screen-studio-mic.service",
                    "screen-studio-camera-broker.service",
                    "screen-studio-replay.service",
                    "screen-studio-audio-ring.service",
                    "screen-studio-webcam.service",
                ]
                if unit == "all"
                else [unit]
            )
            for u in units:
                subprocess.run(["/usr/bin/systemctl", "--user", "restart", u], check=False, timeout=10)
            self.refreshCaptureStatus()
            self.refreshSystemDevices()
            self.toastMessage.emit("Restarted " + ("all services" if unit == "all" else unit), False)

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str)
    def saveHotkeys(self, hotkeys_json: str) -> None:
        """Persist hotkeys to settings.json and write ~/.config/hypr/screen-studio-bindings.conf."""
        try:
            hk = json.loads(hotkeys_json)
            cfg = load_settings()
            cfg["hotkeys"] = hk
            save_settings(cfg)
            self._settings = cfg
            self.settingsChanged.emit()

            actions = [
                ("clip_quick", "Screen Studio: quick clip", "~/.local/bin/screen-studio-cli clip-quick"),
                ("clip_extended", "Screen Studio: extended clip", "~/.local/bin/screen-studio-cli clip-extended"),
                ("clip_toggle", "Screen Studio: retro + continue recording", "~/.local/bin/screen-studio-cli clip-toggle"),
                ("record_toggle", "Screen Studio: manual recording", "~/.local/bin/screen-studio-cli record-toggle"),
                ("replay_toggle", "Screen Studio: replay buffer on/off", "~/.local/bin/screen-studio-cli replay-toggle"),
                ("bookmark", "Screen Studio: drop bookmark", "~/.local/bin/screen-studio-cli bookmark"),
                ("open_studio", "Screen Studio: open app", "~/.local/bin/screen-studio"),
                ("stop", "Screen Studio: stop all capture", "~/.local/bin/screen-studio-cli stop"),
            ]
            lines = ["# Managed by Screen Studio Settings — source this file in hyprland.conf if desired"]
            for key, desc, cmd in actions:
                combo = str(hk.get(key) or "").strip()
                if not combo:
                    continue
                parts = [p.strip() for p in combo.replace("+", ",").split(",") if p.strip()]
                if len(parts) >= 2:
                    mods = " ".join(parts[:-1])
                    k = parts[-1]
                else:
                    mods = ""
                    k = parts[0]
                lines.append(f"bindd = {mods}, {k}, {desc}, exec, {cmd}")
            conf_path = pathlib.Path.home() / ".config/hypr/screen-studio-bindings.conf"
            conf_path.parent.mkdir(parents=True, exist_ok=True)
            conf_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.toastMessage.emit("Hotkeys saved to ~/.config/hypr/screen-studio-bindings.conf", False)
        except Exception as exc:
            log.exception("Save hotkeys error: %s", exc)
            self.toastMessage.emit(f"Hotkey save failed: {exc}", True)

    @Slot()
    def copyMcpConfig(self) -> None:
        mcp_bin = str(pathlib.Path.home() / ".local/bin/screen-studio-mcp")
        snippet = json.dumps({"mcpServers": {"screen-studio": {"command": mcp_bin}}}, indent=2)
        cb = QGuiApplication.clipboard()
        if cb:
            cb.setText(snippet)
        self.toastMessage.emit("MCP server JSON copied to clipboard", False)

    @Slot(str)
    def openFolder(self, path_str: str) -> None:
        target = pathlib.Path(path_str)
        folder = target.parent if target.is_file() else target
        subprocess.Popen(["/usr/bin/xdg-open", str(folder)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @Slot(str)
    def copyText(self, text: str) -> None:
        cb = QGuiApplication.clipboard()
        if cb:
            cb.setText(text)
        self.toastMessage.emit("Copied to clipboard", False)

    # ---- Royalty-Free Music Library ----
    def _schedule_music_waveform(self) -> None:
        music_cfg = self._project.get("music") or {}
        file_path = str(music_cfg.get("file_path") or "")
        track_id = str(music_cfg.get("track_id") or "")
        if not file_path or not pathlib.Path(file_path).is_file():
            if self._music_waveform_envelope or self._music_waveform_key:
                self._music_waveform_envelope = []
                self._music_waveform_key = ""
                self.musicWaveformChanged.emit()
            return
        key = f"{track_id}:{file_path}"
        if key == self._music_waveform_key and self._music_waveform_envelope:
            return
        self._music_waveform_key = key

        def _worker():
            env = compute_music_waveform(pathlib.Path(file_path), track_id=track_id or None)
            if self._music_waveform_key == key:
                self._music_waveform_envelope = env
                self.musicWaveformChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    @Slot()
    def refreshDownloadedMusic(self) -> None:
        self._downloaded_music = list_downloaded_tracks()
        self.downloadedMusicChanged.emit()

    @Slot(str, str, int)
    def searchMusic(self, query: str, license_filter: str = "commercial", page: int = 1) -> None:
        self._music_search_seq += 1
        seq = self._music_search_seq
        self._music_searching = True
        self._music_search_error = ""
        self.musicSearchChanged.emit()

        def _worker():
            try:
                res = search_openverse_music(query=query, license_filter=license_filter or "commercial", page=max(1, page))
                if seq != self._music_search_seq:
                    return
                if page > 1:
                    existing_ids = {r["id"] for r in self._music_results}
                    merged = list(self._music_results)
                    for item in res["results"]:
                        if item["id"] not in existing_ids:
                            merged.append(item)
                    self._music_results = merged
                else:
                    self._music_results = res["results"]
                self._music_result_count = res["result_count"]
                self._music_page = res["page"]
                self._music_page_count = res["page_count"]
                self._music_search_error = ""
            except Exception as exc:
                if seq != self._music_search_seq:
                    return
                log.warning("Music search failed: %s", exc)
                self._music_search_error = str(exc)
            finally:
                if seq == self._music_search_seq:
                    self._music_searching = False
                    self.musicSearchChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    @Slot(str, float)
    def downloadAndUseMusic(self, track_json: str, effective_duration: float) -> None:
        if not self._current_clip or self._music_downloading_id:
            return
        try:
            track = json.loads(track_json)
        except Exception as exc:
            self.toastMessage.emit(f"Invalid track data: {exc}", True)
            return

        tid = str(track.get("id") or "")
        cid = self._current_clip["clip_id"]
        eff_dur = max(0.5, float(effective_duration or self._current_clip.get("duration_seconds") or 30.0))
        self._music_downloading_id = tid or "downloading"
        self.musicDownloadChanged.emit()

        def _worker():
            try:
                meta = download_track(track)
                track_dur = float(meta.get("duration") or 0.0)
                auto_loop = bool(track_dur > 0 and track_dur < eff_dur - 0.5)
                trim_end = round(eff_dur, 2) if auto_loop else (round(min(track_dur, eff_dur), 2) if track_dur > 0 else round(eff_dur, 2))
                music_patch = {
                    "music": {
                        "enabled": True,
                        "track_id": meta["id"],
                        "title": meta["title"],
                        "artist": meta["artist"],
                        "license": meta.get("license", ""),
                        "attribution": meta.get("attribution", ""),
                        "file_path": meta["file_path"],
                        "track_duration": round(track_dur, 3),
                        "offset": 0.0,
                        "trim_start": 0.0,
                        "trim_end": max(0.3, trim_end),
                        "volume": 0.35,
                        "fade_in": 0.5,
                        "fade_out": 1.0,
                        "loop": auto_loop,
                    }
                }
                updated = patch_project(cid, music_patch)
                if self._current_clip and self._current_clip.get("clip_id") == cid:
                    p = pathlib.Path(self._current_clip["project_path"])
                    self._project_mtime = p.stat().st_mtime if p.exists() else 0.0
                    self._project = updated
                    self.projectChanged.emit()
                    self._schedule_music_waveform()

                # Refresh downloaded list & mark track as downloaded in current search results
                self._downloaded_music = list_downloaded_tracks()
                self.downloadedMusicChanged.emit()
                updated_results = []
                for r in self._music_results:
                    if r.get("id") == meta["id"]:
                        nr = dict(r)
                        nr["downloaded"] = True
                        nr["file_path"] = meta["file_path"]
                        nr["duration"] = meta["duration"]
                        updated_results.append(nr)
                    else:
                        updated_results.append(r)
                self._music_results = updated_results
                self.musicSearchChanged.emit()
                self.musicTrackApplied.emit()
                self.toastMessage.emit(f"Added music: {meta['title']}", False)
            except Exception as exc:
                log.error("Music download failed: %s\n%s", exc, traceback.format_exc())
                self.toastMessage.emit(f"Music download failed: {exc}", True)
            finally:
                self._music_downloading_id = ""
                self.musicDownloadChanged.emit()

        threading.Thread(target=_worker, daemon=True).start()

    @Slot()
    def removeMusicFromProject(self) -> None:
        if not self._current_clip:
            return
        self.patchCurrentProject(json.dumps({
            "music": {
                "enabled": False,
                "track_id": "",
                "title": "",
                "artist": "",
                "license": "",
                "attribution": "",
                "file_path": "",
                "track_duration": 0.0,
                "offset": 0.0,
                "trim_start": 0.0,
                "trim_end": 0.0,
            }
        }))
        self.toastMessage.emit("Removed background music", False)

    @Slot(str)
    def deleteDownloadedMusic(self, track_id: str) -> None:
        if delete_downloaded_track(track_id):
            self._downloaded_music = list_downloaded_tracks()
            self.downloadedMusicChanged.emit()
            # Also update search results flag
            updated_results = []
            for r in self._music_results:
                if r.get("id") == track_id:
                    nr = dict(r)
                    nr["downloaded"] = False
                    nr["file_path"] = ""
                    updated_results.append(nr)
                else:
                    updated_results.append(r)
            self._music_results = updated_results
            self.musicSearchChanged.emit()
            self.toastMessage.emit("Deleted track from local music cache", False)
