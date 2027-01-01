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
from .storage import update_clip_manifest_audio_tracks, verify_recordings_root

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

    def prune(self, cutoff: float, protected_after: float | None = None) -> bool:
        self.read_rows()
        eff_cutoff = min(cutoff, protected_after) if protected_after is not None else cutoff
        keep = {r["path"].name for r in self.rows if r["end"] >= eff_cutoff}
        for p in self.stream_dir.glob("seg_*.mka"):
            if p.name not in keep and any(r["path"].name == p.name for r in self.rows):
                p.unlink(missing_ok=True)
        if not self.alive() and not any(self.stream_dir.glob("seg_*.mka")):
            shutil.rmtree(self.stream_dir, ignore_errors=True)
            return True
        return False

    def stop(self) -> None:
        # Stop pw-cat first so FFmpeg sees EOF and flushes its final in-flight .mka segment cleanly!
        if self.pw_proc and self.pw_proc.poll() is None:
            self.pw_proc.terminate()
            try:
                self.pw_proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.pw_proc.kill()
        if self.ff_proc and self.ff_proc.poll() is None:
            try:
                self.ff_proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.ff_proc.terminate()
                try:
                    self.ff_proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.ff_proc.kill()


def _export_app_audio(stream_rows: list[list[dict[str, Any]]], out_path: pathlib.Path) -> float:
    """Export one or more PipeWire streams belonging to the same app into a single synced .mka.

    - Single stream: lossless concat (-c:a copy).
    - Multiple streams (concurrent or reopened mid-clip): concat each stream independently,
      then mix in parallel with exact per-stream adelay offsets so concurrent streams NEVER
      interleave into alternating 2-second dropouts!
    Returns the earliest monotonic start timestamp across all streams.
    """
    non_empty = [sorted(rows, key=lambda r: r["start"]) for rows in stream_rows if rows]
    if not non_empty:
        raise RuntimeError("No audio segments to export")
    app_start = min(rows[0]["start"] for rows in non_empty)

    def _concat_one(rows: list[dict[str, Any]], dest: pathlib.Path) -> None:
        concat_file = dest.with_suffix(".concat.txt")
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
                    "-map", "0:a:0", "-c:a", "copy", "-f", "matroska", str(dest),
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode != 0:
                raise RuntimeError(f"Per-app audio concat failed: {res.stderr[-300:]}")
        finally:
            concat_file.unlink(missing_ok=True)

    if len(non_empty) == 1:
        _concat_one(non_empty[0], out_path)
        return app_start

    # Multiple streams for the same app: concat each stream separately, then mix in parallel!
    tmp_files: list[tuple[pathlib.Path, int]] = []
    try:
        for idx, rows in enumerate(non_empty):
            tmp_p = out_path.with_name(f".{out_path.stem}_s{idx}_{uuid.uuid4().hex[:6]}.mka")
            _concat_one(rows, tmp_p)
            delay_ms = max(0, int(round((rows[0]["start"] - app_start) * 1000)))
            tmp_files.append((tmp_p, delay_ms))

        cmd = ["/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error"]
        parts: list[str] = []
        labels: list[str] = []
        for idx, (tmp_p, delay_ms) in enumerate(tmp_files):
            cmd += ["-i", str(tmp_p)]
            lbl = f"[s{idx}]"
            ch = f"[{idx}:a:0]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
            if delay_ms > 0:
                ch += f",adelay={delay_ms}|{delay_ms}"
            parts.append(f"{ch}{lbl}")
            labels.append(lbl)
        fc = ";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[aout]"
        cmd += ["-filter_complex", fc, "-map", "[aout]", "-c:a", "aac", "-b:a", "160k", "-f", "matroska", str(out_path)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if res.returncode != 0:
            raise RuntimeError(f"Per-app multi-stream mix failed: {res.stderr[-300:]}")
        return app_start
    finally:
        for tmp_p, _ in tmp_files:
            tmp_p.unlink(missing_ok=True)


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
    # Unbounded recording jobs (manual / retro): stage per-app .mka chunks to HDD so recordings have zero length limit!
    recording_jobs: dict[str, dict[str, Any]] = {}

    def _stage_job(job: dict[str, Any], streams: list[AppStreamCapture]) -> None:
        start_m = float(job["start_monotonic"])
        end_m = job["end_monotonic"]
        stage_dir: pathlib.Path = job["stage_dir"]
        for st in streams:
            for r in st.read_rows():
                if r["end"] <= start_m:
                    continue
                if end_m is not None and r["start"] >= float(end_m):
                    continue
                seg_key = f"{st.stream_dir.name}/{r['path'].name}"
                if seg_key in job["staged_keys"]:
                    continue
                if not r["path"].exists():
                    continue
                app_stage = stage_dir / st.slug
                app_stage.mkdir(mode=0o700, parents=True, exist_ok=True)
                dst = app_stage / f"{st.stream_dir.name}_{r['path'].name}"
                try:
                    shutil.copy2(r["path"], dst)
                except OSError:
                    continue
                job["staged_keys"].add(seg_key)
                if st.slug not in job["by_app"]:
                    job["by_app"][st.slug] = (st.label, {})
                streams_map = job["by_app"][st.slug][1]
                streams_map.setdefault(st.stream_dir.name, []).append({
                    "path": dst,
                    "start": r["start"],
                    "end": r["end"],
                })

    def _finalize_audio_export(
        clip_id: str,
        manifest_path: pathlib.Path,
        start_m: float,
        by_app: dict[str, tuple[str, dict[str, list[dict[str, Any]]]]],
        cfg: dict[str, Any],
    ) -> None:
        if not by_app or not manifest_path.exists():
            return
        storage = verify_recordings_root(cfg, create=True, check_space=False)
        audio_dir = pathlib.Path(storage["root"]) / "Audio"
        audio_dir.mkdir(mode=0o700, exist_ok=True)
        attached: list[dict[str, Any]] = []
        for slug, (label, streams_map) in sorted(by_app.items()):
            valid_streams = [
                [r for r in rows if r["path"].exists()]
                for rows in streams_map.values()
            ]
            valid_streams = [rows for rows in valid_streams if rows]
            if not valid_streams:
                continue
            out_file = audio_dir / f"{clip_id}_{slug}.mka"
            app_start = _export_app_audio(valid_streams, out_file)
            offset_s = round(max(0.0, app_start - start_m), 3)
            attached.append({
                "id": f"app_{slug}",
                "label": label,
                "external_file": f"Audio/{out_file.name}",
                "offset_seconds": offset_s,
            })
        if attached:
            update_clip_manifest_audio_tracks(manifest_path, attached)
            print(f"Attached {len(attached)} isolated per-app tracks to {clip_id}", flush=True)

    def _process_requests(state: dict[str, Any], cfg: dict[str, Any], final: bool = False) -> None:
        all_streams = list(active_streams.values()) + retired_streams

        # 1. Register / update unbounded recording jobs as soon as they start (end_monotonic is None)
        for req in state.get("webcam_requests", []):
            clip_id = req.get("clip_id")
            manifest_str = req.get("manifest_path")
            if not clip_id or not manifest_str or clip_id in processed_clips:
                continue
            end_m = req.get("end_monotonic")
            if end_m is None and clip_id not in recording_jobs:
                try:
                    storage = verify_recordings_root(cfg, create=True, check_space=False)
                    stage_dir = pathlib.Path(storage["root"]) / f".audio_staging_{clip_id}"
                    stage_dir.mkdir(mode=0o700, exist_ok=True)
                    recording_jobs[clip_id] = {
                        "clip_id": clip_id,
                        "manifest_path": pathlib.Path(manifest_str),
                        "start_monotonic": float(req["start_monotonic"]),
                        "end_monotonic": None,
                        "stage_dir": stage_dir,
                        "staged_keys": set(),
                        "by_app": {},
                    }
                except Exception as exc:
                    print(f"Could not init audio staging for {clip_id}: {exc}", flush=True)
            elif clip_id in recording_jobs:
                recording_jobs[clip_id]["start_monotonic"] = float(req["start_monotonic"])
                recording_jobs[clip_id]["manifest_path"] = pathlib.Path(manifest_str)
                if end_m is not None:
                    recording_jobs[clip_id]["end_monotonic"] = float(end_m)

        # 2. Continuously stage segments for all active unbounded recording jobs
        for clip_id, job in list(recording_jobs.items()):
            _stage_job(job, all_streams)
            end_m = job["end_monotonic"]
            manifest_path: pathlib.Path = job["manifest_path"]
            ready = False
            if end_m is not None and manifest_path.exists():
                if final or time.monotonic() >= float(end_m) + 3.2:
                    ready = True
            elif final and manifest_path.exists():
                ready = True
            if ready:
                processed_clips.add(clip_id)
                finished = recording_jobs.pop(clip_id)
                try:
                    _finalize_audio_export(
                        clip_id,
                        finished["manifest_path"],
                        float(finished["start_monotonic"]),
                        finished["by_app"],
                        cfg,
                    )
                except Exception as exc:
                    print(f"Dynamic audio export failed for recording {clip_id}: {exc}", flush=True)
                finally:
                    shutil.rmtree(finished["stage_dir"], ignore_errors=True)

        # 3. Handle short clips (and any bounded recording not previously staged)
        for req in state.get("webcam_requests", []):
            clip_id = req.get("clip_id")
            end_m = req.get("end_monotonic")
            manifest_str = req.get("manifest_path")
            if not clip_id or end_m is None or not manifest_str or clip_id in processed_clips or clip_id in recording_jobs:
                continue
            manifest_path = pathlib.Path(manifest_str)
            if not manifest_path.exists():
                continue
            if not final and time.monotonic() < float(end_m) + 3.2:
                continue
            processed_clips.add(clip_id)

            start_m = float(req["start_monotonic"])
            end_mf = float(end_m)
            try:
                by_app: dict[str, tuple[str, dict[str, list[dict[str, Any]]]]] = {}
                for st in all_streams:
                    matched = [r for r in st.read_rows() if r["end"] > start_m and r["start"] < end_mf]
                    if not matched:
                        continue
                    if st.slug not in by_app:
                        by_app[st.slug] = (st.label, {})
                    by_app[st.slug][1].setdefault(st.stream_dir.name, []).extend(matched)
                _finalize_audio_export(clip_id, manifest_path, start_m, by_app, cfg)
            except Exception as exc:
                print(f"Dynamic audio export failed for {clip_id}: {exc}", flush=True)

    was_running = False
    try:
        while not ending.is_set():
            cfg = load_settings()
            state = _read_json(STATE_PATH)
            running = _screen_daemon_alive(state)
            window = max(60, int(cfg.get("replay_seconds", 600)))

            if not running:
                if was_running or active_streams or retired_streams or recording_jobs:
                    # Flush all streams so final .mka segments close, then export any pending manual recordings!
                    for st in list(active_streams.values()):
                        st.stop()
                    final_state = _read_json(STATE_PATH)
                    _process_requests(final_state, cfg, final=True)
                    # Clean up any abandoned staging dirs
                    for job in list(recording_jobs.values()):
                        shutil.rmtree(job["stage_dir"], ignore_errors=True)
                    recording_jobs.clear()
                    active_streams.clear()
                    retired_streams.clear()
                    was_running = False
                ending.wait(0.5)
                continue

            was_running = True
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

            _process_requests(state, cfg, final=False)

            cutoff = time.monotonic() - (window + 15)
            for st in active_streams.values():
                st.prune(cutoff)
            retired_streams = [st for st in retired_streams if not st.prune(cutoff)]

            ending.wait(0.5)
    finally:
        for st in list(active_streams.values()) + retired_streams:
            st.stop()
        try:
            _process_requests(_read_json(STATE_PATH), load_settings(), final=True)
        except Exception:
            pass
        for job in list(recording_jobs.values()):
            shutil.rmtree(job["stage_dir"], ignore_errors=True)
        shutil.rmtree(SHM_AUDIO_DIR, ignore_errors=True)


if __name__ == "__main__":
    main()
