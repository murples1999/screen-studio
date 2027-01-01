"""Clip & Recording library discovery, thumbnail caching, and non-destructive .project.json management."""
from __future__ import annotations

import json
import pathlib
import subprocess
import time
from typing import Any

from .config import DEFAULT_AUDIO_TRACKS, atomic_write_json, load_settings
from .storage import probe_video, verify_recordings_root

THUMB_CACHE = pathlib.Path.home() / ".cache/screen-studio/thumbnails"


def default_project(clip: dict[str, Any]) -> dict[str, Any]:
    duration = float(clip.get("duration_seconds") or 0.0)
    has_webcam = bool(clip.get("webcam_path"))
    audio_tracks = clip.get("audio_tracks") or []
    if len(audio_tracks) >= 2:
        tracks = {t["id"]: (t["id"] != "mix") for t in audio_tracks}
        volumes = {t["id"]: 1.0 for t in audio_tracks}
    else:
        tracks = {"mix": True}
        volumes = {"mix": 1.0}
    return {
        "version": 1,
        "clip_id": clip["clip_id"],
        "trim_start": 0.0,
        "trim_end": round(duration, 3),
        "cuts": [],  # Non-destructive jump-cut ranges: [{"start": s, "end": e}, ...] in absolute clip seconds
        "aspect_ratio": "9:16",
        "grid_snap": True,
        "video_theme": "minimal",  # Default: Minimal (independent from Omarchy theme!)
        "crop": {"enabled": True, "x": 0.5, "y": 0.5, "zoom": 1.0},
        "webcam": {
            "enabled": has_webcam,
            "mode": "floating",  # "floating" | "split"
            "shape": "circle",   # "circle" | "square" | "rect"
            "corner_radius": 0.16,
            "border_mode": "none",  # "none" | "solid" | "pulse" | "neon" | "wave" | "spin" | "rainbow"
            "border_color": "#FFFFFF",
            "x": 0.08,
            "y": 0.05,
            "width": 0.30,
            "corner_style": "rounded",
            "split_ratio": 0.35,
            "sync_offset": round(float(clip.get("webcam_sync_offset_seconds") or 0.0), 3),
        },
        "audio": {
            "tracks": tracks,
            "volumes": volumes,
            "auto_level": True,
        },
        "music": {
            "enabled": False,
            "track_id": "",
            "title": "",
            "artist": "",
            "license": "",
            "attribution": "",
            "file_path": "",
            "track_duration": 0.0,
            "offset": 0.0,       # position on the RESULT clip timeline (seconds)
            "trim_start": 0.0,   # start inside the music file (seconds)
            "trim_end": 0.0,     # end inside the music file (seconds)
            "volume": 0.35,      # 0.0 .. 1.5
            "fade_in": 0.5,      # seconds
            "fade_out": 1.0,     # seconds
            "loop": False,       # repeat track across trimmed result span
        },
        "captions": {
            "enabled": False,
            "source": "mic_discord",
            "style": "tiktok_bold",
            "font_family": "Noto Sans",
            "bold": True,
            "x": 0.5,
            "y": 0.78,
            "font_size": 68,
            "highlight_color": "#FFE600",
            "text_color": "#FFFFFF",
            "words_per_line": 3,
            "segments": [],
        },
        "export_preset": "high_quality",
    }


def compute_kept_segments(
    trim_start: float,
    trim_end: float,
    cuts: list[dict[str, Any]] | None,
) -> list[tuple[float, float]]:
    """Subtract non-destructive cut ranges from [trim_start, trim_end] and return sorted kept (start, end) intervals."""
    ts = max(0.0, float(trim_start))
    te = max(ts, float(trim_end))
    if te - ts < 0.05:
        return [(ts, te)]
    norm_cuts: list[tuple[float, float]] = []
    for c in (cuts or []):
        cs = max(ts, min(te, float(c.get("start", 0.0))))
        ce = max(ts, min(te, float(c.get("end", 0.0))))
        if ce - cs >= 0.05:
            norm_cuts.append((cs, ce))
    norm_cuts.sort()
    merged: list[tuple[float, float]] = []
    for cs, ce in norm_cuts:
        if merged and cs <= merged[-1][1] + 0.01:
            merged[-1] = (merged[-1][0], max(merged[-1][1], ce))
        else:
            merged.append((cs, ce))
    kept: list[tuple[float, float]] = []
    cur = ts
    for cs, ce in merged:
        if cs - cur >= 0.05:
            kept.append((cur, cs))
        cur = max(cur, ce)
    if te - cur >= 0.05:
        kept.append((cur, te))
    return kept or [(ts, te)]


def _recordings_root(cfg: dict[str, Any] | None = None) -> pathlib.Path:
    cfg = cfg or load_settings()
    info = verify_recordings_root(cfg, create=True, check_space=False)
    return pathlib.Path(info["root"])


def _thumb_path(clip_id: str) -> pathlib.Path:
    THUMB_CACHE.mkdir(parents=True, exist_ok=True)
    return THUMB_CACHE / f"{clip_id}.jpg"


def ensure_thumbnail(screen_path: pathlib.Path, clip_id: str, duration: float = 0.0) -> str | None:
    thumb = _thumb_path(clip_id)
    if thumb.exists() and thumb.stat().st_size > 0:
        return str(thumb)
    seek = min(max(0.5, duration * 0.2), max(0.0, duration - 0.5)) if duration > 1.0 else 0.0
    try:
        res = subprocess.run(
            [
                "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
                "-ss", f"{seek:.2f}", "-i", str(screen_path),
                "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4",
                str(thumb),
            ],
            capture_output=True,
            timeout=10,
        )
        if res.returncode == 0 and thumb.exists() and thumb.stat().st_size > 0:
            return str(thumb)
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def list_clips(cfg: dict[str, Any] | None = None, generate_thumbs: bool = True) -> list[dict[str, Any]]:
    root = _recordings_root(cfg)
    items: list[dict[str, Any]] = []
    for folder in ("Clips", "Recordings"):
        directory = root / folder
        if not directory.is_dir():
            continue
        for video_path in sorted(directory.glob("*.mkv"), key=lambda p: p.stat().st_mtime, reverse=True):
            if video_path.name.startswith("."):
                continue
            clip_id = video_path.stem
            manifest_path = directory / f"{clip_id}.clip.json"
            project_path = directory / f"{clip_id}.project.json"
            manifest = {}
            if manifest_path.exists():
                try:
                    manifest = json.loads(manifest_path.read_text())
                except (OSError, ValueError):
                    manifest = {}

            duration = float(manifest.get("duration_seconds") or 0.0)
            size_bytes = video_path.stat().st_size
            if duration <= 0:
                try:
                    info = probe_video(video_path)
                    duration = info["duration_seconds"]
                    manifest.setdefault("video", info["video"])
                    manifest.setdefault("audio_tracks", DEFAULT_AUDIO_TRACKS[: info["audio_count"]])
                except Exception:
                    duration = 0.0

            webcam_rel = manifest.get("webcam_file")
            webcam_abs = (root / webcam_rel) if webcam_rel else None
            if webcam_abs and not webcam_abs.is_file():
                webcam_abs = None

            thumb = ensure_thumbnail(video_path, clip_id, duration) if generate_thumbs else (
                str(_thumb_path(clip_id)) if _thumb_path(clip_id).exists() else None
            )

            items.append({
                "clip_id": clip_id,
                "folder": folder,
                "kind": manifest.get("kind", "clip" if folder == "Clips" else "recording"),
                "screen_path": str(video_path),
                "screen_rel": f"{folder}/{video_path.name}",
                "webcam_path": str(webcam_abs) if webcam_abs else None,
                "webcam_rel": webcam_rel if webcam_abs else None,
                "webcam_status": manifest.get("webcam_status", "paired" if webcam_abs else "none"),
                "webcam_sync_offset_seconds": float(manifest.get("webcam_sync_offset_seconds") or 0.0),
                "manifest_path": str(manifest_path),
                "project_path": str(project_path),
                "has_project": project_path.exists(),
                "thumbnail": thumb,
                "duration_seconds": round(duration, 3),
                "size_bytes": size_bytes,
                "mtime": video_path.stat().st_mtime,
                "created_utc": manifest.get("created_utc") or time.strftime(
                    "%Y-%m-%dT%H:%M:%SZ", time.gmtime(video_path.stat().st_mtime)
                ),
                "video": manifest.get("video", {"width": 3440, "height": 1440}),
                "audio_tracks": manifest.get("audio_tracks", DEFAULT_AUDIO_TRACKS),
                "bookmarks": manifest.get("bookmarks", []),
            })
    items.sort(key=lambda item: item["mtime"], reverse=True)
    return items


def get_clip(clip_id: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    for item in list_clips(cfg, generate_thumbs=False):
        if item["clip_id"] == clip_id:
            return item
    raise FileNotFoundError(f"Clip not found: {clip_id}")


def load_project(clip_id: str, cfg: dict[str, Any] | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    clip = get_clip(clip_id, cfg)
    proj_path = pathlib.Path(clip["project_path"])
    base = default_project(clip)
    if proj_path.exists():
        try:
            saved = json.loads(proj_path.read_text())
            base = _merge_dict(base, saved)
        except (OSError, ValueError):
            pass
    return clip, base


def save_project(clip_id: str, project: dict[str, Any], cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    clip = get_clip(clip_id, cfg)
    project["clip_id"] = clip_id
    project["updated_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    atomic_write_json(pathlib.Path(clip["project_path"]), project)
    return project


def patch_project(clip_id: str, patch: dict[str, Any], cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    _, current = load_project(clip_id, cfg)
    updated = _merge_dict(current, patch)
    return save_project(clip_id, updated, cfg)


def delete_clip(clip_id: str, delete_webcam: bool = True, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    clip = get_clip(clip_id, cfg)
    removed = []
    for key in ("screen_path", "manifest_path", "project_path"):
        p = pathlib.Path(clip[key])
        if p.exists():
            p.unlink()
            removed.append(str(p))
    if delete_webcam and clip.get("webcam_path"):
        wp = pathlib.Path(clip["webcam_path"])
        if wp.exists():
            wp.unlink()
            removed.append(str(wp))
    # Clean up any dynamic per-app external audio files for this clip
    root = pathlib.Path(clip["screen_path"]).parent.parent
    for tr in clip.get("audio_tracks", []):
        ext = tr.get("external_file")
        if ext:
            ep = root / ext
            if ep.exists():
                ep.unlink()
                removed.append(str(ep))
    thumb = _thumb_path(clip_id)
    if thumb.exists():
        thumb.unlink()
    return {"clip_id": clip_id, "removed": removed}


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge_dict(out[k], v)
        else:
            out[k] = v
    return out
