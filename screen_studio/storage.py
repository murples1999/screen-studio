"""Verified HDD pinning, folder layout, and unified clip manifest helpers."""
from __future__ import annotations

import fcntl
import json
import math
import os
import pathlib
import subprocess
from typing import Any

from .config import DEFAULT_AUDIO_TRACKS, atomic_write_json


def _run(args: list[str], **kwargs) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, capture_output=True, **kwargs)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def _flattened(nodes: list[dict[str, Any]]):
    for node in nodes:
        yield node
        yield from _flattened(node.get("children", []))


def find_verified_hdd(cfg: dict[str, Any]) -> tuple[pathlib.Path, str]:
    result = _run([
        "/usr/bin/lsblk", "--json", "--bytes", "--tree",
        "-o", "PATH,TYPE,SIZE,ROTA,MODEL,SERIAL,UUID,FSTYPE,MOUNTPOINTS",
    ])
    _require(result.returncode == 0, result.stderr or "lsblk failed")
    disks = json.loads(result.stdout)["blockdevices"]
    matches = [
        (disk, part)
        for disk in disks
        for part in _flattened([disk])
        if part.get("uuid") == cfg["disk_uuid"]
    ]
    _require(len(matches) == 1, "Required HDD UUID is absent or ambiguous. Capture refused; no SSD fallback.")
    disk, part = matches[0]
    _require(
        disk.get("rota") is True
        and disk.get("serial") == cfg["disk_serial"]
        and disk.get("model", "").strip() == cfg["disk_model"]
        and 990_000_000_000 < disk["size"] < 1_010_000_000_000
        and part.get("fstype") == "ext4",
        "HDD identity/type/filesystem changed. Capture refused.",
    )
    mounts = [m for m in part.get("mountpoints", []) if m]
    _require(
        len(mounts) == 1,
        "Required 1 TB HDD is not mounted (or has ambiguous mounts). No SSD fallback.",
    )
    return pathlib.Path(mounts[0]), part["path"]


def verify_recordings_root(cfg: dict[str, Any], create: bool = False, check_space: bool = False) -> dict[str, Any]:
    """Verify the recordings root (strict pinned HDD if disk_uuid is set, otherwise recordings_root directory)."""
    if not cfg.get("disk_uuid"):
        root = pathlib.Path(cfg.get("recordings_root") or (pathlib.Path.home() / "Videos/ScreenStudio")).expanduser()
        if create:
            root.mkdir(mode=0o700, parents=True, exist_ok=True)
            for sub in ("Clips", "Recordings", "Webcams", "Audio", "Exports"):
                (root / sub).mkdir(mode=0o700, exist_ok=True)
        _require(root.is_dir(), f"Recordings directory missing: {root}")
        st = os.statvfs(root)
        free_bytes = st.f_bavail * st.f_frsize
        if check_space:
            _require(
                free_bytes >= cfg.get("minimum_free_gib", 10) * 1024**3,
                f"Storage has less than {cfg.get('minimum_free_gib', 10)} GiB free; capture refused.",
            )
        return {
            "mount": str(root),
            "device": "local",
            "root": str(root),
            "free_gib": round(free_bytes / 1024**3, 2),
        }

    mount, device = find_verified_hdd(cfg)
    mount_fd = os.open(mount, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        _require(os.fstat(mount_fd).st_dev == os.stat(device).st_rdev, "Mount identity changed; refused.")
        _require(os.access(mount, os.W_OK), f"HDD mount is not writable: {mount}")
        name = cfg["recordings_directory"]
        _require(pathlib.Path(name).name == name and name not in (".", ".."), "Invalid recordings directory.")
        root = mount / name
        if create:
            root.mkdir(mode=0o700, exist_ok=True)
            for sub in ("Clips", "Recordings", "Webcams", "Audio", "Exports"):
                (root / sub).mkdir(mode=0o700, exist_ok=True)
        _require(root.is_dir() and not root.is_symlink(), f"Recordings directory missing: {root}")
        st = os.statvfs(root)
        free_bytes = st.f_bavail * st.f_frsize
        if check_space:
            _require(
                free_bytes >= cfg["minimum_free_gib"] * 1024**3,
                f"HDD has less than {cfg['minimum_free_gib']} GiB free; capture refused.",
            )
        return {
            "mount": str(mount),
            "device": device,
            "root": str(root),
            "free_gib": round(free_bytes / 1024**3, 2),
        }
    finally:
        os.close(mount_fd)


def probe_video(path: pathlib.Path, expect_audio_tracks: int | None = None) -> dict[str, Any]:
    """Validate a finalized MKV/MP4 with ffprobe and return basic metadata."""
    _require(path.is_file() and not path.is_symlink() and path.stat().st_size > 0, f"Invalid video file: {path}")
    result = _run(
        [
            "/usr/bin/ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
            "-show_entries", "format=format_name,duration,size:stream=index,codec_type,codec_name,width,height,r_frame_rate",
            "-of", "json", str(path),
        ],
        timeout=20,
    )
    _require(result.returncode == 0 and not result.stderr.strip(), f"ffprobe failed: {result.stderr[-500:]}")
    data = json.loads(result.stdout)
    duration = float(data.get("format", {}).get("duration", "nan"))
    streams = data.get("streams", [])
    video_streams = [s for s in streams if s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    _require(math.isfinite(duration) and duration > 0 and len(video_streams) >= 1, "Unreadable duration or missing video stream")
    if expect_audio_tracks is not None:
        _require(len(audio_streams) == expect_audio_tracks, f"Expected {expect_audio_tracks} audio tracks, got {len(audio_streams)}")
    return {
        "duration_seconds": round(duration, 3),
        "size_bytes": path.stat().st_size,
        "video": video_streams[0],
        "audio_count": len(audio_streams),
    }


def write_clip_manifest(
    root: pathlib.Path,
    folder: str,
    clip_id: str,
    media_relpath: str,
    kind: str,
    start_monotonic: float,
    end_monotonic: float,
    created_utc: str,
    probe_info: dict[str, Any],
    bookmarks: list[dict[str, Any]] | None = None,
    audio_tracks: list[dict[str, Any]] | None = None,
) -> pathlib.Path:
    """Write a unified .clip.json manifest alongside a saved clip or recording."""
    manifest_path = root / folder / f"{clip_id}.clip.json"
    manifest = {
        "version": 1,
        "clip_id": clip_id,
        "kind": kind,  # "clip_quick", "clip_extended", "recording_retro", "recording_manual"
        "screen_file": media_relpath,
        "webcam_file": None,
        "webcam_sync_offset_seconds": 0.0,
        "webcam_status": "pending",
        "created_utc": created_utc,
        "start_monotonic": start_monotonic,
        "end_monotonic": end_monotonic,
        "duration_seconds": probe_info["duration_seconds"],
        "size_bytes": probe_info["size_bytes"],
        "video": probe_info["video"],
        "audio_tracks": audio_tracks if audio_tracks is not None else DEFAULT_AUDIO_TRACKS[: probe_info["audio_count"]],
        "bookmarks": bookmarks or [],
    }
    atomic_write_json(manifest_path, manifest)
    return manifest_path


def update_clip_manifest_webcam(
    manifest_path: pathlib.Path,
    webcam_relpath: str | None,
    sync_offset_seconds: float,
    status: str,
    error: str | None = None,
) -> None:
    if not manifest_path.exists():
        return
    lock_path = manifest_path.with_suffix(".lock")
    with lock_path.open("a") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            data = json.loads(manifest_path.read_text())
            data["webcam_file"] = webcam_relpath
            data["webcam_sync_offset_seconds"] = round(sync_offset_seconds, 4)
            data["webcam_status"] = status
            if error:
                data["webcam_error"] = error
            else:
                data.pop("webcam_error", None)
            atomic_write_json(manifest_path, data)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)
    lock_path.unlink(missing_ok=True)


def update_clip_manifest_audio_tracks(
    manifest_path: pathlib.Path,
    app_tracks: list[dict[str, Any]],
) -> None:
    """Safely attach isolated per-app audio tracks to a clip/recording manifest without racing webcam_daemon."""
    if not manifest_path.exists():
        return
    lock_path = manifest_path.with_suffix(".lock")
    with lock_path.open("a") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try:
            data = json.loads(manifest_path.read_text())
            base_tracks = [t for t in data.get("audio_tracks", []) if t.get("id") in ("mix", "mic")]
            next_idx = len(base_tracks)
            for tr in app_tracks:
                entry = dict(tr)
                entry["index"] = next_idx
                base_tracks.append(entry)
                next_idx += 1
            data["audio_tracks"] = base_tracks
            data["dynamic_audio_apps"] = True
            atomic_write_json(manifest_path, data)
        finally:
            fcntl.flock(lf, fcntl.LOCK_UN)
    lock_path.unlink(missing_ok=True)
