"""Settings schema, defaults, and atomic persistence for Screen Studio."""
from __future__ import annotations

import json
import os
import pathlib
import stat
import uuid
from typing import Any

CONFIG_PATH = pathlib.Path.home() / ".config/screen-studio/settings.json"
RUNTIME_DIR = pathlib.Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "screen-studio"
SHM_SCREEN_DIR = pathlib.Path("/dev/shm/screen-studio-ring")
SHM_WEBCAM_DIR = pathlib.Path("/dev/shm/screen-studio-webcam-ring")
SHM_AUDIO_DIR = pathlib.Path("/dev/shm/screen-studio-audio-ring")

DEFAULT_AUDIO_APPS = [
    {"id": "discord", "label": "Discord", "app": "WEBRTC VoiceEngine"},
]

DEFAULT_AUDIO_TRACKS = [
    {"index": 0, "id": "mix", "label": "Full Mix"},
    {"index": 1, "id": "mic", "label": "Microphone"},
    {"index": 2, "id": "discord", "label": "Discord"},
    {"index": 3, "id": "apps", "label": "Game & Apps"},
]

DEFAULTS: dict[str, Any] = {
    "capture_enabled": True,
    "disk_uuid": "",
    "disk_model": "",
    "disk_serial": "",
    "recordings_root": str(pathlib.Path.home() / "Videos/ScreenStudio"),
    "recordings_directory": "ScreenStudio",
    "monitor": "",
    "monitor_model": "",
    "monitor_serial": "",
    "microphone": "screen_studio_mic",
    "discord_application": "WEBRTC VoiceEngine",
    "audio_apps": DEFAULT_AUDIO_APPS,
    "mic_vad_threshold": 85,
    "mic_attenuation_db": 80,
    "fps": 60,
    "codec": "hevc",
    "bitrate_mode": "qp",
    "quality": "very_high",
    "bitrate_kbps": 22000,
    "segment_seconds": 2,
    "replay_seconds": 600,
    "quick_clip_seconds": 60,
    "extended_clip_seconds": 300,
    "retro_lookback_seconds": 120,
    "save_seconds": 60,
    "minimum_free_gib": 20,
    "auto_replay_on_login": True,
    "hotkeys": {
        "clip_quick": "SUPER + Next",
        "clip_extended": "SUPER + SHIFT + Next",
        "clip_toggle": "SUPER + Prior",
        "record_toggle": "SUPER + Home",
        "replay_toggle": "SUPER + End",
        "bookmark": "SUPER + Insert",
        "open_studio": "SUPER + SHIFT + R",
        "stop": "SUPER + ALT + F12",
    },
    "webcam": {
        "enabled": False,
        "device": "/dev/video0",
        "size": "1920x1080",
        "fps": 30,
        "scope": "manual_highlight_and_replay",
        "segment_seconds": 2,
        "sharing_enabled": False,
        "recording_device": "/dev/video11",
        "discord_device": "/dev/video10",
        "standby_fps": 1,
    },
}


def ensure_runtime_dir() -> pathlib.Path:
    os.umask(0o077)
    RUNTIME_DIR.mkdir(mode=0o700, exist_ok=True)
    st = RUNTIME_DIR.stat()
    if st.st_uid != os.getuid() or stat.S_IMODE(st.st_mode) != 0o700:
        raise RuntimeError(f"Unsafe runtime directory ownership/permissions: {RUNTIME_DIR}")
    return RUNTIME_DIR


def atomic_write_json(path: pathlib.Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_settings(path: pathlib.Path = CONFIG_PATH) -> dict[str, Any]:
    if not path.exists():
        return json.loads(json.dumps(DEFAULTS))
    raw = json.loads(path.read_text())
    return _deep_merge(DEFAULTS, raw)


def save_settings(cfg: dict[str, Any], path: pathlib.Path = CONFIG_PATH) -> None:
    atomic_write_json(path, cfg)
