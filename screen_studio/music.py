"""Royalty-free music discovery (Openverse CC catalog), local caching, and waveform extraction."""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import uuid
import wave
from typing import Any

from .config import atomic_write_json
from .logging_util import get_logger

log = get_logger("music")

OPENVERSE_AUDIO_API = "https://api.openverse.org/v1/audio/"
USER_AGENT = "ScreenStudio/0.1 (+https://github.com/murples1999/screen-studio)"
MUSIC_LIBRARY_DIR = pathlib.Path.home() / ".local/share/screen-studio/music"

CURATED_MOODS: list[dict[str, str]] = [
    {"label": "Lo-Fi", "query": "lofi"},
    {"label": "Synthwave", "query": "synthwave"},
    {"label": "Cinematic", "query": "cinematic"},
    {"label": "Hip-Hop", "query": "hip hop beat"},
    {"label": "Electronic", "query": "electronic"},
    {"label": "Chill", "query": "chill"},
    {"label": "Ambient", "query": "ambient"},
    {"label": "Upbeat", "query": "upbeat"},
    {"label": "Rock", "query": "rock"},
    {"label": "Phonk", "query": "phonk"},
]


def ensure_music_dir() -> pathlib.Path:
    MUSIC_LIBRARY_DIR.mkdir(parents=True, exist_ok=True)
    return MUSIC_LIBRARY_DIR


def _safe_track_id(track_id: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(track_id or "")).strip("_")
    return cleaned[:64] or uuid.uuid4().hex[:16]


def _meta_path(track_id: str) -> pathlib.Path:
    return ensure_music_dir() / f"{_safe_track_id(track_id)}.json"


def _waveform_path(track_id: str) -> pathlib.Path:
    return ensure_music_dir() / f"{_safe_track_id(track_id)}.waveform.json"


def _format_license_label(lic: str, ver: str = "") -> str:
    raw = str(lic or "").strip().lower()
    if raw == "cc0":
        return "CC0 (Public Domain)"
    if raw == "pdm":
        return "Public Domain"
    if not raw:
        return "CC"
    label = f"CC {raw.upper()}"
    return f"{label} {ver}".strip() if ver else label


def _local_track_index() -> dict[str, dict[str, Any]]:
    """Map track_id -> metadata for all locally downloaded music tracks."""
    d = ensure_music_dir()
    out: dict[str, dict[str, Any]] = {}
    for meta_file in d.glob("*.json"):
        if meta_file.name.endswith(".waveform.json") or meta_file.name.startswith("."):
            continue
        try:
            data = json.loads(meta_file.read_text(encoding="utf-8"))
            fp = pathlib.Path(str(data.get("file_path") or ""))
            if not fp.is_file() or fp.stat().st_size == 0:
                continue
            tid = str(data.get("id") or meta_file.stem)
            data["id"] = tid
            data["downloaded"] = True
            out[tid] = data
        except (OSError, ValueError):
            continue
    return out


def list_downloaded_tracks() -> list[dict[str, Any]]:
    """Return locally cached music tracks sorted newest-first."""
    tracks = list(_local_track_index().values())
    tracks.sort(key=lambda t: float(t.get("downloaded_at") or 0.0), reverse=True)
    return tracks


def search_openverse_music(
    query: str = "",
    license_filter: str = "commercial",
    page: int = 1,
    page_size: int = 20,
) -> dict[str, Any]:
    """Search Openverse's Creative Commons music catalog (no API key required).

    license_filter:
      - "commercial": CC licenses allowing commercial use AND modification (CC0, PDM, CC-BY, CC-BY-SA)
      - "cc0": CC0 / Public Domain only (no attribution required)
      - "all": All Creative Commons music tracks in Openverse
    """
    q = (query or "").strip()
    params: dict[str, Any] = {
        "category": "music",
        "page": max(1, int(page)),
        "page_size": max(1, min(20, int(page_size))),
    }
    if q:
        params["q"] = q
    if license_filter == "cc0":
        params["license"] = "cc0,pdm"
    elif license_filter == "commercial":
        params["license_type"] = "commercial,modification"

    url = f"{OPENVERSE_AUDIO_API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="ignore")[:200]
        except Exception:
            pass
        raise RuntimeError(f"Music catalog HTTP {exc.code}: {body or exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Openverse music catalog: {exc.reason}") from exc

    local_idx = _local_track_index()
    results: list[dict[str, Any]] = []
    for item in payload.get("results") or []:
        stream_url = str(item.get("url") or "").strip()
        if not stream_url:
            continue
        tid = str(item.get("id") or "")
        dur_ms = item.get("duration")
        dur_sec = round(float(dur_ms) / 1000.0, 2) if dur_ms and float(dur_ms) > 0 else 0.0
        lic = str(item.get("license") or "")
        lic_ver = str(item.get("license_version") or "")
        genres = [str(g) for g in (item.get("genres") or []) if g][:3]
        raw_tags = item.get("tags") or []
        tags = [str(t.get("name")) for t in raw_tags if isinstance(t, dict) and t.get("name")][:4]
        local = local_idx.get(tid)

        results.append({
            "id": tid,
            "title": str(item.get("title") or "Untitled Track").strip(),
            "artist": str(item.get("creator") or "Unknown Artist").strip(),
            "duration": float(local["duration"]) if local and local.get("duration") else dur_sec,
            "license": _format_license_label(lic, lic_ver),
            "license_code": lic.lower(),
            "license_url": str(item.get("license_url") or ""),
            "attribution": str(item.get("attribution") or ""),
            "provider": str(item.get("provider") or item.get("source") or "openverse"),
            "genres": genres,
            "tags": tags,
            "stream_url": stream_url,
            "filetype": str(item.get("filetype") or "mp3"),
            "downloaded": bool(local),
            "file_path": str(local["file_path"]) if local else "",
        })

    return {
        "results": results,
        "result_count": int(payload.get("result_count") or len(results)),
        "page": int(payload.get("page") or page),
        "page_count": int(payload.get("page_count") or 1),
    }


def _guess_extension(url: str, content_type: str, filetype: str) -> str:
    ct = (content_type or "").lower()
    ft = (filetype or "").lower()
    if "mpeg" in ct or "mp3" in ft:
        return ".mp3"
    if "ogg" in ct or "ogg" in ft:
        return ".ogg"
    if "flac" in ct or "flac" in ft:
        return ".flac"
    if "wav" in ct or "wav" in ft:
        return ".wav"
    if "mp4" in ct or "m4a" in ft or "aac" in ct:
        return ".m4a"
    path = urllib.parse.urlparse(url).path.lower()
    for ext in (".mp3", ".ogg", ".flac", ".wav", ".m4a", ".opus"):
        if path.endswith(ext):
            return ext
    return ".mp3"


def probe_audio_duration(audio_path: pathlib.Path) -> float:
    """Return exact duration of an audio file in seconds using ffprobe."""
    try:
        res = subprocess.run(
            [
                "/usr/bin/ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if res.returncode == 0 and res.stdout.strip():
            val = float(res.stdout.strip())
            if val > 0:
                return round(val, 3)
    except Exception as exc:
        log.warning("ffprobe duration failed for %s: %s", audio_path, exc)
    return 0.0


def compute_music_waveform(audio_path: pathlib.Path, track_id: str | None = None) -> list[float]:
    """Compute (and cache) a 20fps normalized RMS amplitude envelope for a music track."""
    cache = _waveform_path(track_id) if track_id else None
    if cache and cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if isinstance(data, list) and data:
                return data
        except Exception:
            pass

    if not audio_path.is_file():
        return []

    tmp_wav = ensure_music_dir() / f".wf_{uuid.uuid4().hex[:10]}.wav"
    try:
        import numpy as np

        res = subprocess.run(
            [
                "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
                "-i", str(audio_path),
                "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le",
                str(tmp_wav),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode != 0 or not tmp_wav.exists():
            return []
        with wave.open(str(tmp_wav), "rb") as wf:
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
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
        if cache and env:
            try:
                atomic_write_json(cache, env)
            except Exception:
                pass
        return env
    except Exception as exc:
        log.warning("Music waveform error for %s: %s", audio_path, exc)
        return []
    finally:
        tmp_wav.unlink(missing_ok=True)


def download_track(track: dict[str, Any]) -> dict[str, Any]:
    """Download a royalty-free track into local storage, probe duration, and cache waveform."""
    import time

    tid = _safe_track_id(str(track.get("id") or uuid.uuid4().hex[:12]))
    existing = _local_track_index().get(tid)
    if existing and pathlib.Path(existing["file_path"]).is_file():
        return existing

    stream_url = str(track.get("stream_url") or "").strip()
    if not stream_url:
        raise ValueError("Track has no downloadable stream URL")

    music_dir = ensure_music_dir()
    req = urllib.request.Request(stream_url, headers={"User-Agent": USER_AGENT})
    tmp_path = music_dir / f".dl_{tid}_{uuid.uuid4().hex[:8]}.tmp"

    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            ctype = resp.headers.get("Content-Type", "")
            ext = _guess_extension(resp.geturl() or stream_url, ctype, str(track.get("filetype") or ""))
            dest = music_dir / f"{tid}{ext}"
            with tmp_path.open("wb") as fh:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    fh.write(chunk)
        if not tmp_path.exists() or tmp_path.stat().st_size < 1024:
            raise RuntimeError("Downloaded audio file was empty or invalid")
        tmp_path.replace(dest)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    probed_dur = probe_audio_duration(dest)
    duration = probed_dur if probed_dur > 0 else float(track.get("duration") or 0.0)
    if duration <= 0:
        dest.unlink(missing_ok=True)
        raise RuntimeError("Downloaded file is not a playable audio track")

    # Pre-compute waveform so the music timeline renders immediately
    compute_music_waveform(dest, track_id=tid)

    meta: dict[str, Any] = {
        "id": tid,
        "title": str(track.get("title") or "Untitled Track").strip(),
        "artist": str(track.get("artist") or "Unknown Artist").strip(),
        "duration": round(duration, 3),
        "license": str(track.get("license") or "CC"),
        "license_code": str(track.get("license_code") or ""),
        "license_url": str(track.get("license_url") or ""),
        "attribution": str(track.get("attribution") or ""),
        "provider": str(track.get("provider") or "openverse"),
        "genres": list(track.get("genres") or []),
        "tags": list(track.get("tags") or []),
        "stream_url": stream_url,
        "file_path": str(dest),
        "downloaded": True,
        "downloaded_at": time.time(),
    }
    atomic_write_json(_meta_path(tid), meta)
    return meta


def delete_downloaded_track(track_id: str) -> bool:
    """Remove a locally cached music track and its metadata/waveform."""
    tid = _safe_track_id(track_id)
    meta_p = _meta_path(tid)
    removed = False
    if meta_p.exists():
        try:
            data = json.loads(meta_p.read_text(encoding="utf-8"))
            fp = pathlib.Path(str(data.get("file_path") or ""))
            if fp.is_file():
                fp.unlink()
                removed = True
        except Exception:
            pass
        meta_p.unlink(missing_ok=True)
        removed = True
    wf_p = _waveform_path(tid)
    if wf_p.exists():
        wf_p.unlink(missing_ok=True)
    return removed
