"""Dynamic Per-Process PipeWire Audio Ring Daemon (Option 2 — pw-record + node.dont-fallback).

Uses PipeWire's native `pw-dump` + `pw-record --target=<serial> -P '{ node.dont-fallback = true }'`
so every app's audio stream is captured in isolation and NEVER falls back to the microphone.
"""
from __future__ import annotations

import csv
import json
import math
import os
import pathlib
import re
import shutil
import signal
import subprocess
import threading
import time
import uuid
from typing import Any

from .config import (
    SHM_AUDIO_DIR,
    atomic_write_json,
    ensure_runtime_dir,
    load_settings,
)
from .ring_daemon import STATE_PATH
from .storage import verify_recordings_root

FRIENDLY_NAMES = {
    "WEBRTC VoiceEngine": "Discord",
    "Chromium": "Chromium",
    "chromium": "Chromium",
    "Google Chrome": "Chrome",
    "Brave": "Brave",
    "firefox": "Firefox",
    "Firefox": "Firefox",
    "spotify": "Spotify",
    "Spotify": "Spotify",
}

IGNORED_APPS = {
    "Screen Studio",
    "gpu-screen-recorder",
    "parec",
    "pw-record",
    "pw-cat",
    "paplay",
    "pw-play",
    "canberra-gtk-play",
    "speech-dispatcher",
    "mako",
    "swaync",
}


def _read_json(path: pathlib.Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def _screen_daemon_alive(state: dict[str, Any]) -> bool:
    if state.get("stopped"):
        return False
    pid = state.get("pid")
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        proc = pathlib.Path("/proc") / str(pid)
        return proc.stat().st_uid == os.getuid() and b"ring_daemon" in (proc / "cmdline").read_bytes()
    except OSError:
        return False


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "app"


def _is_ytmusic_chromium(pid: Any, media: str) -> bool:
    if "youtube music" in media.lower():
        return True
    if isinstance(pid, int) and pid > 0:
        # Check both the audio utility PID and its parent browser PID for music.youtube.com
        pids = [pid]
        try:
            status = pathlib.Path(f"/proc/{pid}/status").read_text(errors="ignore")
            for line in status.splitlines():
                if line.startswith("PPid:"):
                    ppid = int(line.split()[1])
                    if ppid > 1:
                        pids.append(ppid)
                    break
        except (OSError, ValueError):
            pass
        for p in pids:
            try:
                cmd = pathlib.Path(f"/proc/{p}/cmdline").read_bytes().decode(errors="ignore").lower()
                if "music.youtube.com" in cmd:
                    return True
            except OSError:
                pass
    return False


def _list_active_audio_streams() -> list[dict[str, Any]]:
    """Query PipeWire directly via pw-dump for active Stream/Output/Audio nodes."""
    try:
        res = subprocess.run(["/usr/bin/pw-dump"], capture_output=True, text=True, timeout=4)
        if res.returncode != 0 or not res.stdout.strip():
            return []
        objs = json.loads(res.stdout)
        out = []
        for obj in objs:
            info = obj.get("info") or {}
            props = info.get("props") or {}
            if props.get("media.class") != "Stream/Output/Audio":
                continue
            if info.get("state") not in ("running", "idle"):
                continue
            serial = props.get("object.serial")
            if not isinstance(serial, int):
                continue
            app = str(props.get("application.name") or "").strip()
            media = str(props.get("media.name") or "").strip()
            binary = str(props.get("application.process.binary") or "").strip()
            if not app or app in IGNORED_APPS or media in IGNORED_APPS or binary in IGNORED_APPS:
                continue
            if "screen studio" in media.lower() or "screen studio" in app.lower():
                continue
            node_name = str(props.get("node.name") or "")
            if node_name.startswith(("gsr-", "capture.", "effect_")):
                continue
            label = FRIENDLY_NAMES.get(app, app)
            if app.lower() == "chromium" and _is_ytmusic_chromium(props.get("application.process.id"), media):
                label = "Music"
            out.append({
                "serial": serial,
                "app": app,
                "label": label,
                "slug": _slugify(label),
            })
        return out
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


class AppStreamCapture:
    """Captures one exact PipeWire playback node serial via pw-record (node.dont-fallback=true)."""

    def __init__(self, serial: int, slug: str, label: str, app_dir: pathlib.Path) -> None:
        self.serial = serial
        self.slug = slug
        self.label = label
        self.stream_dir = app_dir / f"stream_{serial}_{uuid.uuid4().hex[:6]}"
        self.stream_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.anchor_monotonic: float | None = None
        self.rows: list[dict[str, Any]] = []
        self.pw_proc: subprocess.Popen | None = None
        self.ff_proc: subprocess.Popen | None = None
        self._start()

    def _start(self) -> None:
        self.pw_proc = subprocess.Popen(
            [
                "/usr/bin/pw-cat",
                "-r", "-a",
                f"--target={self.serial}",
                "-P", "{ node.dont-fallback = true, stream.capture.sink = true }",
                "--rate=48000",
                "--channels=2",
                "--format=s16",
                "-",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self.ff_proc = subprocess.Popen(
            [
                "/usr/bin/ffmpeg",
                "-hide_banner", "-nostdin", "-loglevel", "error",
                "-f", "s16le", "-ar", "48000", "-ac", "2", "-i", "pipe:0",
                "-c:a", "aac", "-b:a", "160k",
                "-f", "segment", "-segment_format", "matroska",
                "-segment_time", "2", "-reset_timestamps", "1",
                "-segment_list", str(self.stream_dir / "index.csv"),
                "-segment_list_type", "csv",
                "-segment_list_flags", "+live",
                str(self.stream_dir / "seg_%09d.mka"),
            ],
            stdin=self.pw_proc.stdout,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            cwd=self.stream_dir,
        )
        if self.pw_proc.stdout:
            self.pw_proc.stdout.close()

    def alive(self) -> bool:
        return bool(self.pw_proc and self.pw_proc.poll() is None and self.ff_proc and self.ff_proc.poll() is None)

    def read_rows(self) -> list[dict[str, Any]]:
        idx_file = self.stream_dir / "index.csv"
        if not idx_file.exists():
            return self.rows
        now = time.monotonic()
        rows: list[dict[str, Any]] = []
        try:
            text = idx_file.read_text()
        except OSError:
            return self.rows
        for parts in csv.reader(text.splitlines()):
            if len(parts) != 3 or not re.fullmatch(r"seg_\d{9}\.mka", parts[0]):
                continue
            try:
                start, end = float(parts[1]), float(parts[2])
            except ValueError:
                continue
            if not (math.isfinite(start) and math.isfinite(end)) or end <= start:
                continue
            if self.anchor_monotonic is None:
                self.anchor_monotonic = now - end
            p = self.stream_dir / parts[0]
            if p.exists():
                rows.append({
                    "path": p,
                    "start": self.anchor_monotonic + start,
                    "end": self.anchor_monotonic + end,
                })
        self.rows = rows
        return rows

    def prune(self, cutoff: float) -> bool:
        self.read_rows()
        keep = {r["path"].name for r in self.rows if r["end"] >= cutoff}
        for p in self.stream_dir.glob("seg_*.mka"):
            if p.name not in keep and any(r["path"].name == p.name for r in self.rows):
                p.unlink(missing_ok=True)
        if not self.alive() and not any(self.stream_dir.glob("seg_*.mka")):
            shutil.rmtree(self.stream_dir, ignore_errors=True)
            return True
        return False

    def stop(self) -> None:
        for proc in (self.pw_proc, self.ff_proc):
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()


def _export_app_audio(rows: list[dict[str, Any]], out_path: pathlib.Path) -> None:
    concat_file = out_path.with_suffix(".concat.txt")
    lines = ["ffconcat version 1.0"]
    for r in rows:
        dur = max(0.01, r["end"] - r["start"])
        lines.append(f"file '{r['path'].as_posix()}'")
        lines.append(f"duration {dur:.6f}")
    concat_file.write_text("\n".join(lines) + "\n")
    try:
        res = subprocess.run(
            [
                "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-map", "0:a:0", "-c:a", "copy", "-f", "matroska", str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Per-app audio concat failed: {res.stderr[-300:]}")
    finally:
        concat_file.unlink(missing_ok=True)


def main() -> None:
    ensure_runtime_dir()
    ending = threading.Event()

    def _sig(_signum, _frame):
        ending.set()

    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)

    SHM_AUDIO_DIR.mkdir(mode=0o700, exist_ok=True)
    for entry in SHM_AUDIO_DIR.iterdir():
        if entry.is_dir():
            shutil.rmtree(entry, ignore_errors=True)

    active_streams: dict[int, AppStreamCapture] = {}
    retired_streams: list[AppStreamCapture] = []
    processed_clips: set[str] = set()

    try:
        while not ending.is_set():
            cfg = load_settings()
            state = _read_json(STATE_PATH)
            running = _screen_daemon_alive(state)
            window = max(60, int(cfg.get("replay_seconds", 600)))

            if not running:
                for st in list(active_streams.values()):
                    st.stop()
                active_streams.clear()
                retired_streams.clear()
                ending.wait(1.0)
                continue

            live_inputs = _list_active_audio_streams()
            live_serials = {item["serial"] for item in live_inputs}
            for item in live_inputs:
                serial = item["serial"]
                if serial not in active_streams or not active_streams[serial].alive():
                    if serial in active_streams:
                        retired_streams.append(active_streams.pop(serial))
                    app_dir = SHM_AUDIO_DIR / item["slug"]
                    active_streams[serial] = AppStreamCapture(serial, item["slug"], item["label"], app_dir)

            for serial in list(active_streams.keys()):
                if serial not in live_serials or not active_streams[serial].alive():
                    st = active_streams.pop(serial)
                    st.stop()
                    retired_streams.append(st)

            cutoff = time.monotonic() - (window + 15)
            for st in active_streams.values():
                st.prune(cutoff)
            retired_streams = [st for st in retired_streams if not st.prune(cutoff)]

            all_streams = list(active_streams.values()) + retired_streams
            for req in state.get("webcam_requests", []):
                clip_id = req.get("clip_id")
                end_m = req.get("end_monotonic")
                manifest_str = req.get("manifest_path")
                if not clip_id or end_m is None or not manifest_str or clip_id in processed_clips:
                    continue
                manifest_path = pathlib.Path(manifest_str)
                if not manifest_path.exists():
                    continue
                if time.monotonic() < float(end_m) + 3.2:
                    continue
                processed_clips.add(clip_id)

                start_m = float(req["start_monotonic"])
                end_mf = float(end_m)
                try:
                    storage = verify_recordings_root(cfg, create=True, check_space=False)
                    audio_dir = pathlib.Path(storage["root"]) / "Audio"
                    audio_dir.mkdir(mode=0o700, exist_ok=True)

                    by_app: dict[str, tuple[str, list[dict[str, Any]]]] = {}
                    for st in all_streams:
                        matched = [r for r in st.read_rows() if r["end"] > start_m and r["start"] < end_mf]
                        if not matched:
                            continue
                        if st.slug not in by_app:
                            by_app[st.slug] = (st.label, [])
                        by_app[st.slug][1].extend(matched)

                    if by_app:
                        manifest = json.loads(manifest_path.read_text())
                        base_tracks = [t for t in manifest.get("audio_tracks", []) if t.get("id") in ("mix", "mic")]
                        next_idx = len(base_tracks)
                        for slug, (label, rows) in sorted(by_app.items()):
                            rows.sort(key=lambda r: r["start"])
                            out_file = audio_dir / f"{clip_id}_{slug}.mka"
                            _export_app_audio(rows, out_file)
                            offset_s = round(max(0.0, rows[0]["start"] - start_m), 3)
                            base_tracks.append({
                                "index": next_idx,
                                "id": f"app_{slug}",
                                "label": label,
                                "external_file": f"Audio/{out_file.name}",
                                "offset_seconds": offset_s,
                            })
                            next_idx += 1
                        manifest["audio_tracks"] = base_tracks
                        manifest["dynamic_audio_apps"] = True
                        atomic_write_json(manifest_path, manifest)
                        print(f"Attached {len(by_app)} isolated per-app tracks to {clip_id}", flush=True)
                except Exception as exc:
                    print(f"Dynamic audio export failed for {clip_id}: {exc}", flush=True)

            ending.wait(1.0)
    finally:
        for st in list(active_streams.values()) + retired_streams:
            st.stop()
        shutil.rmtree(SHM_AUDIO_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
