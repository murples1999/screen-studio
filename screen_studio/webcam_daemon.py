"""RAM-backed 5-second webcam ring daemon with automatic clip & recording pairing.

- Buffers 1080p30 H.264 NVENC webcam segments in /dev/shm/screen-studio-webcam-ring/ (zero HDD wear).
- Watches /run/user/<uid>/screen-studio/state.json for clip & recording requests.
- Exports matching webcam clips to HDD/Webcams/<clip_id>_webcam.mkv and updates <clip_id>.clip.json
  with exact webcam_file and webcam_sync_offset_seconds for instant auto-pairing in Studio Hub.
- Eliminates the boot-time 30s Discord race by waiting cleanly while camera_broker switches to camera.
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
import tempfile
import threading
import time
import uuid
import wave
from typing import Any

import numpy as np

from .config import (
    RUNTIME_DIR,
    SHM_WEBCAM_DIR,
    atomic_write_json,
    ensure_runtime_dir,
    load_settings,
)
from .ring_daemon import STATE_PATH, notify
from .storage import probe_video, update_clip_manifest_webcam, verify_recordings_root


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


def _concat_webcam_segments(rows: list[dict[str, Any]], seg_dir: pathlib.Path, out_path: pathlib.Path) -> None:
    concat_file = seg_dir / f".concat_{uuid.uuid4().hex[:8]}.txt"
    lines = ["ffconcat version 1.0"]
    for row in rows:
        dur = max(0.001, row["end"] - row["start"])
        lines.append(f"file '{(seg_dir / row['name']).as_posix()}'")
        lines.append(f"duration {dur:.6f}")
    concat_file.write_text("\n".join(lines) + "\n")
    try:
        res = subprocess.run(
            [
                "/usr/bin/ffmpeg",
                "-hide_banner",
                "-nostdin",
                "-y",
                "-loglevel", "error",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-map", "0:v:0",
                "-map", "0:a:0?",
                "-c", "copy",
                "-f", "matroska",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=300,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Webcam concat failed: {res.stderr.strip()[-400:]}")
    finally:
        concat_file.unlink(missing_ok=True)


def _extract_mono_8k(mkv_path: pathlib.Path, audio_stream_idx: int, out_wav: pathlib.Path) -> np.ndarray | None:
    res = subprocess.run(
        [
            "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
            "-i", str(mkv_path),
            "-map", f"0:a:{audio_stream_idx}",
            "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le",
            str(out_wav),
        ],
        capture_output=True, text=True, timeout=30,
    )
    if res.returncode != 0 or not out_wav.exists():
        return None
    try:
        with wave.open(str(out_wav), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        return arr if arr.size >= 4000 else None
    except Exception:
        return None


def _compute_fft_sync_offset(
    screen_mkv: pathlib.Path,
    webcam_mkv: pathlib.Path,
    raw_offset: float,
) -> tuple[float, float] | None:
    """Compute exact (+/- 5ms) sync_offset = t_screen - t_webcam via FFT cross-correlation of shared mic track."""
    if not screen_mkv.is_file() or not webcam_mkv.is_file():
        return None
    with tempfile.TemporaryDirectory(prefix="webcam_sync_") as tmpdir:
        tmp = pathlib.Path(tmpdir)
        # Screen MKV: stream 0:a:1 is isolated Mic (fallback to 0:a:0 if only 1 audio track)
        s = _extract_mono_8k(screen_mkv, 1, tmp / "s.wav")
        if s is None:
            s = _extract_mono_8k(screen_mkv, 0, tmp / "s0.wav")
        w = _extract_mono_8k(webcam_mkv, 0, tmp / "w.wav")
        if s is None or w is None:
            return None
        # Require non-silent mic signal so we don't correlate noise floor
        if float(np.std(s)) < 0.002 or float(np.std(w)) < 0.002:
            return None
        sr = 8000
        # Use up to first 60s for ultra-fast FFT (<25ms)
        s = s[: sr * 60] - float(np.mean(s[: sr * 60]))
        w = w[: sr * 60] - float(np.mean(w[: sr * 60]))
        n = len(s) + len(w) - 1
        nfft = 1 << (n - 1).bit_length()
        corr = np.fft.irfft(np.fft.rfft(s, nfft) * np.conj(np.fft.rfft(w, nfft)), nfft)
        # Search within +/- 8.0s around raw_offset
        max_lag = int(8.0 * sr)
        best_idx = 0
        best_val = -1.0
        vals = []
        center = int(round(raw_offset * sr))
        lo = center - max_lag
        hi = center + max_lag
        for lag in range(lo, hi + 1):
            idx = lag % nfft
            v = float(corr[idx])
            vals.append(abs(v))
            if v > best_val:
                best_val = v
                best_idx = lag
        mean_abs = float(np.mean(vals)) if vals else 1e-9
        snr = best_val / max(1e-9, mean_abs)
        if snr < 5.0:
            return None
        return (round(best_idx / float(sr), 4), round(snr, 1))


class WebcamRing:
    def __init__(self, cfg: dict[str, Any], session: str) -> None:
        self.cfg = cfg
        self.settings = cfg.get("webcam", {})
        self.session = session
        self.storage = verify_recordings_root(cfg, create=True, check_space=True)
        self.hdd_root = pathlib.Path(self.storage["root"])
        self.webcams_dir = self.hdd_root / "Webcams"
        self.webcams_dir.mkdir(mode=0o700, exist_ok=True)

        self.segment_seconds = max(2, min(10, int(self.settings.get("segment_seconds", 5))))
        self.window = max(30, int(cfg.get("replay_seconds", 600)))

        SHM_WEBCAM_DIR.mkdir(mode=0o700, exist_ok=True)
        self._clean_stale_shm()

        self.run_dir = SHM_WEBCAM_DIR / f"run_{uuid.uuid4().hex[:12]}"
        self.run_dir.mkdir(mode=0o700)
        atomic_write_json(self.run_dir / "owner.json", {"pid": os.getpid(), "session": session})

        self.anchor_monotonic: float | None = None
        self.calibrated_delta: float = 0.0
        self.rows: list[dict[str, Any]] = []
        self.seen: set[str] = set()
        self.jobs: dict[str, dict[str, Any]] = {}
        self.threads: list[threading.Thread] = []
        self.last_progress = time.monotonic()

        self.log = (self.run_dir / "capture.log").open("wb")
        self.proc = subprocess.Popen(
            self._build_command(),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=self.log,
            start_new_session=True,
            cwd=self.run_dir,
        )

    def _clean_stale_shm(self) -> None:
        for entry in SHM_WEBCAM_DIR.iterdir():
            if not entry.is_dir() or entry.is_symlink() or not entry.name.startswith("run_"):
                continue
            owner_file = entry / "owner.json"
            alive = False
            if owner_file.exists():
                try:
                    pid = json.loads(owner_file.read_text()).get("pid")
                    if isinstance(pid, int) and pathlib.Path(f"/proc/{pid}/cmdline").exists():
                        if b"webcam_daemon" in pathlib.Path(f"/proc/{pid}/cmdline").read_bytes():
                            alive = True
                except (OSError, ValueError):
                    pass
            if not alive:
                shutil.rmtree(entry, ignore_errors=True)

    def _build_command(self) -> list[str]:
        device = self.settings.get("recording_device", self.settings["device"])
        input_fmt = "mjpeg"
        if self.settings.get("sharing_enabled") and device == "/dev/video11":
            name_path = pathlib.Path("/sys/class/video4linux/video11/name")
            if not name_path.exists():
                raise RuntimeError("Shared recorder virtual camera (/dev/video11) is not loaded.")
            input_fmt = "yuv420p"
        fps = str(self.settings.get("fps", 30))
        size = self.settings.get("size", "1920x1080")
        mic_src = str(self.cfg.get("microphone") or "screen_studio_mic")
        return [
            "/usr/bin/ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-y",
            "-loglevel", "warning",
            "-threads", "2",
            "-filter_threads", "2",
            "-f", "v4l2",
            "-input_format", input_fmt,
            "-framerate", fps,
            "-video_size", size,
            "-i", device,
            "-f", "pulse",
            "-channels", "1",
            "-sample_rate", "48000",
            "-i", mic_src,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "h264_nvenc",
            "-preset", "p4",
            "-rc", "vbr",
            "-cq", "22",
            "-b:v", "6M",
            "-maxrate", "10M",
            "-bufsize", "20M",
            "-pix_fmt", "yuv420p",
            "-bf", "0",
            "-g", fps,
            "-force_key_frames", f"expr:gte(t,n_forced*{self.segment_seconds})",
            "-c:a", "aac",
            "-b:a", "48k",
            "-ac", "1",
            "-ar", "48000",
            "-f", "segment",
            "-segment_format", "matroska",
            "-segment_time", str(self.segment_seconds),
            "-reset_timestamps", "1",
            "-segment_list", str(self.run_dir / "index.csv"),
            "-segment_list_type", "csv",
            "-segment_list_flags", "+live",
            str(self.run_dir / "seg_%09d.mkv"),
        ]

    def _read_index(self) -> list[dict[str, Any]]:
        index = self.run_dir / "index.csv"
        if not index.exists():
            return []
        rows: list[dict[str, Any]] = []
        now = time.monotonic()
        try:
            text = index.read_text()
        except OSError:
            return self.rows
        for parts in csv.reader(text.splitlines()):
            if len(parts) != 3 or not re.fullmatch(r"seg_\d{9}\.mkv", parts[0]):
                continue
            try:
                start, end = float(parts[1]), float(parts[2])
            except ValueError:
                continue
            if not (math.isfinite(start) and math.isfinite(end)) or end <= start:
                continue
            if self.anchor_monotonic is None:
                self.anchor_monotonic = now - end
            rows.append({
                "name": parts[0],
                "start": self.anchor_monotonic + start,
                "end": self.anchor_monotonic + end,
            })
        return rows

    def _export_job_worker(self, job: dict[str, Any]) -> None:
        clip_id = job["clip_id"]
        stage_dir: pathlib.Path = job["stage_dir"]
        manifest_path = pathlib.Path(job["manifest_path"])
        try:
            rows = sorted(job["staged"], key=lambda r: r["start"])
            if not rows:
                update_clip_manifest_webcam(manifest_path, None, 0.0, "unavailable", "No overlapping webcam segments")
                return
            partial = self.webcams_dir / f".{clip_id}_webcam.partial.mkv"
            final = self.webcams_dir / f"{clip_id}_webcam.mkv"
            _concat_webcam_segments(rows, stage_dir, partial)
            probe_video(partial)
            partial.replace(final)
            raw_offset = rows[0]["start"] - job["start_monotonic"]
            sync_offset = raw_offset + self.calibrated_delta
            sync_src = "monotonic"
            try:
                manifest_data = _read_json(manifest_path)
                screen_rel = manifest_data.get("screen_file")
                if screen_rel:
                    fft_res = _compute_fft_sync_offset(self.hdd_root / screen_rel, final, raw_offset)
                    if fft_res is not None:
                        sync_offset, snr = fft_res
                        self.calibrated_delta = sync_offset - raw_offset
                        sync_src = f"fft(snr={snr})"
            except Exception as sync_exc:
                print(f"FFT webcam sync fallback for {clip_id}: {sync_exc}", flush=True)
            update_clip_manifest_webcam(manifest_path, f"Webcams/{final.name}", sync_offset, "paired")
            print(f"Webcam paired: {final.name} (offset {sync_offset:+.4f}s via {sync_src})", flush=True)
        except Exception as exc:
            update_clip_manifest_webcam(manifest_path, None, 0.0, "failed", str(exc))
            print(f"Webcam pairing failed for {clip_id}: {exc}", flush=True)
        finally:
            shutil.rmtree(stage_dir, ignore_errors=True)

    def update(self, state: dict[str, Any], final: bool = False) -> None:
        now = time.monotonic()
        rows = self._read_index()
        if rows and (not self.rows or rows[-1]["name"] != self.rows[-1]["name"]):
            self.last_progress = now
        self.rows = rows

        # Observe webcam_requests from screen ring state
        for req in state.get("webcam_requests", []):
            clip_id = req.get("clip_id")
            if not clip_id or clip_id in self.seen:
                continue
            if clip_id not in self.jobs:
                is_unbounded = req.get("end_monotonic") is None
                # Unbounded recordings stage on HDD; short clips pin in RAM
                stage_dir = (self.hdd_root / f".webcam_staging_{clip_id}") if is_unbounded else (self.run_dir / f".pin_{clip_id}")
                stage_dir.mkdir(mode=0o700, exist_ok=True)
                self.jobs[clip_id] = {
                    "clip_id": clip_id,
                    "manifest_path": req["manifest_path"],
                    "start_monotonic": float(req["start_monotonic"]),
                    "end_monotonic": float(req["end_monotonic"]) if req.get("end_monotonic") is not None else None,
                    "stage_dir": stage_dir,
                    "is_unbounded": is_unbounded,
                    "staged": [],
                    "staged_names": set(),
                }
            else:
                if req.get("start_monotonic") is not None:
                    self.jobs[clip_id]["start_monotonic"] = float(req["start_monotonic"])
                if req.get("end_monotonic") is not None:
                    self.jobs[clip_id]["end_monotonic"] = float(req["end_monotonic"])
                    self.jobs[clip_id]["manifest_path"] = req["manifest_path"]

        # Stage/pin overlapping segments for each active job
        for clip_id, job in list(self.jobs.items()):
            end_m = job["end_monotonic"]
            for row in self.rows:
                if row["end"] <= job["start_monotonic"]:
                    continue
                if end_m is not None and row["start"] > end_m:
                    continue
                if row["name"] in job["staged_names"]:
                    continue
                src = self.run_dir / row["name"]
                if not src.exists():
                    continue
                dst = job["stage_dir"] / row["name"]
                if job["is_unbounded"]:
                    shutil.copy2(src, dst)
                else:
                    os.link(src, dst)
                job["staged_names"].add(row["name"])
                job["staged"].append(dict(row))

            ready_to_export = False
            if end_m is not None:
                last_end = self.rows[-1]["end"] if self.rows else 0.0
                if final or last_end >= end_m - 0.1 or now - end_m >= self.segment_seconds + 2.0:
                    ready_to_export = True
            elif final:
                job["end_monotonic"] = now
                ready_to_export = True

            if ready_to_export:
                self.seen.add(clip_id)
                finished = self.jobs.pop(clip_id)
                t = threading.Thread(target=self._export_job_worker, args=(finished,), daemon=False)
                t.start()
                self.threads.append(t)

        # Prune old RAM segments
        cutoff = now - (self.window + self.segment_seconds * 2)
        keep = {r["name"] for r in self.rows if r["end"] >= cutoff}
        for job in self.jobs.values():
            for r in self.rows:
                if r["end"] > job["start_monotonic"] and r["name"] not in job["staged_names"]:
                    keep.add(r["name"])
        for p in self.run_dir.glob("seg_*.mkv"):
            if p.name not in keep and any(r["name"] == p.name for r in self.rows):
                p.unlink(missing_ok=True)

        self.threads = [t for t in self.threads if t.is_alive()]

        if not final and self.proc.poll() is None and now - self.last_progress > max(20, 4 * self.segment_seconds):
            raise RuntimeError("Webcam RAM ring stopped receiving segments.")

    def status(self) -> dict[str, Any]:
        existing = [r for r in self.rows if (self.run_dir / r["name"]).exists()]
        ram_mb = round(sum((self.run_dir / r["name"]).stat().st_size for r in existing) / (1024 * 1024), 1)
        return {
            "active": self.proc.poll() is None,
            "buffer_ready": bool(existing),
            "buffered_seconds": round(sum(r["end"] - r["start"] for r in existing), 1),
            "ring_ram_mb": ram_mb,
            "pending_exports": len(self.jobs) + len(self.threads),
        }

    def finish(self, state: dict[str, Any]) -> None:
        if self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=2)
        self.log.close()
        try:
            self.update(state, final=True)
        finally:
            for t in self.threads:
                t.join(timeout=30)
            shutil.rmtree(self.run_dir, ignore_errors=True)


def main() -> None:
    ensure_runtime_dir()
    ending = threading.Event()

    def _sig(_signum, _frame):
        ending.set()

    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)

    ring: WebcamRing | None = None
    previous_status: dict[str, Any] | None = None
    last_notified_error: str | None = None
    retry_at = 0.0

    def publish_status(status: dict[str, Any]) -> None:
        nonlocal previous_status
        if status != previous_status:
            atomic_write_json(RUNTIME_DIR / "webcam-status.json", status)
            previous_status = status

    try:
        while not ending.is_set():
            cfg = load_settings()
            settings = cfg.get("webcam", {})
            state = _read_json(STATE_PATH)
            want_ring = bool(cfg.get("capture_enabled") and settings.get("enabled") and _screen_daemon_alive(state))
            session = state.get("session", "")

            try:
                if ring:
                    if not want_ring or ring.session != session or ring.proc.poll() is not None:
                        ring.finish(state)
                        ring = None
                    else:
                        ring.update(state)

                if want_ring and not ring and time.monotonic() >= retry_at:
                    if settings.get("sharing_enabled"):
                        shared = _read_json(RUNTIME_DIR / "shared-camera.json")
                        if not shared.get("ready"):
                            # Wait cleanly while camera_broker transitions from 1fps standby -> physical Brio
                            if shared.get("switching_to_camera") or not shared.get("error"):
                                publish_status({"active": False, "status": "waiting_for_camera_broker", "error": None})
                                ending.wait(0.25)
                                continue
                            raise RuntimeError(shared["error"])
                    if not pathlib.Path(settings["device"]).exists():
                        raise RuntimeError("Configured Brio 101 is disconnected; screen capture continues without webcam.")
                    ring = WebcamRing(cfg, session)
                    last_notified_error = None
                    print(f"Webcam RAM ring started for session {session}", flush=True)

                if ring:
                    publish_status({"scope": "ram_ring", **ring.status(), "error": None})
                else:
                    publish_status({"active": False, "scope": "ram_ring", "error": None})
            except Exception as exc:
                if ring:
                    ring.finish(state)
                    ring = None
                err = str(exc)
                retry_at = time.monotonic() + 10.0
                publish_status({"active": False, "scope": "ram_ring", "error": err})
                if err != last_notified_error:
                    notify(err, title="Recording webcam")
                    last_notified_error = err

            ending.wait(0.25)
    finally:
        if ring:
            ring.finish(_read_json(STATE_PATH))
        publish_status({"active": False, "service_stopped": True})


if __name__ == "__main__":
    main()
