"""Continuous RAM-backed HEVC segmented ring daemon using gpu-screen-recorder + FFmpeg.

Architecture:
  gpu-screen-recorder (KMS/NVENC HEVC + 4 AAC tracks)
    -> named FIFO pipe (/dev/shm/screen-studio-ring/run_<id>/pipe.mkv)
    -> ffmpeg -c copy -f segment (5s keyframe-aligned MKV chunks in RAM)

Operations:
  - Quick Clip (60s) / Extended Clip (5m): lossless concat of closed RAM segments -> HDD Clips/
  - Unbounded Retroactive+Continue / Manual Recording: copies past lookback segments + each new
    closed segment to HDD staging, then losslessly concats on Stop -> HDD Recordings/ (zero glitch!)
  - Bookmarks: lightweight timestamp pins attached to any overlapping clip or recording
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
import socket
import subprocess
import sys
import threading
import time
import uuid
from typing import Any

from .config import (
    RUNTIME_DIR,
    SHM_SCREEN_DIR,
    atomic_write_json,
    ensure_runtime_dir,
    load_settings,
)
from .storage import (
    probe_video,
    verify_recordings_root,
    write_clip_manifest,
)

RING_SOCK = RUNTIME_DIR / "ring.sock"
STATE_PATH = RUNTIME_DIR / "state.json"


ICON_PATH = str(pathlib.Path.home() / ".local/share/icons/screen-studio.svg")


def notify(
    message: str,
    title: str = "Screen Studio",
    icon: str = ICON_PATH,
    urgency: str = "normal",
    timeout_ms: int = 2500,
    open_studio_on_click: bool = False,
) -> None:
    print(f"[{title}] {message}", flush=True)
    if not pathlib.Path("/usr/bin/notify-send").exists():
        return
    use_icon = icon if pathlib.Path(icon).exists() else ICON_PATH
    cmd = [
        "/usr/bin/notify-send",
        "-a", "Screen Studio",
        "-i", use_icon,
        "-u", urgency,
        "-t", str(timeout_ms),
        "-h", "string:x-canonical-private-synchronous:screen-studio",
    ]
    if open_studio_on_click:
        cmd.append("--action=default=Open Studio")

        def _wait_click() -> None:
            try:
                res = subprocess.run(
                    [*cmd, title, message],
                    capture_output=True,
                    text=True,
                    timeout=max(10.0, (timeout_ms / 1000.0) + 5.0),
                    check=False,
                )
                if res.stdout.strip() == "default":
                    studio_bin = str(pathlib.Path.home() / ".local/bin/screen-studio")
                    subprocess.Popen(
                        [studio_bin],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                    )
            except (OSError, subprocess.SubprocessError):
                pass

        threading.Thread(target=_wait_click, daemon=True).start()
        return

    try:
        subprocess.run(
            [*cmd, title, message],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
    except OSError:
        pass


def detect_monitor(cfg: dict[str, Any]) -> str:
    res = subprocess.run(
        ["/usr/bin/hyprctl", "monitors", "-j"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    monitors = [m for m in json.loads(res.stdout) if not m.get("disabled")]
    if not monitors:
        raise RuntimeError("No active Hyprland monitors detected.")
    # If user pinned a specific monitor model/serial in settings.json, enforce exact match
    if cfg.get("monitor_model") or cfg.get("monitor_serial"):
        matches = [
            m for m in monitors
            if (not cfg.get("monitor_model") or m.get("model") == cfg["monitor_model"])
            and (not cfg.get("monitor_serial") or m.get("serial") == cfg["monitor_serial"])
        ]
        if len(matches) != 1:
            raise RuntimeError("Cannot uniquely identify the configured monitor. Capture refused.")
        return matches[0]["name"]
    if cfg.get("monitor"):
        for m in monitors:
            if m.get("name") == cfg["monitor"]:
                return m["name"]
    focused = [m for m in monitors if m.get("focused")]
    return (focused[0] if focused else monitors[0])["name"]


def verify_mic_available(cfg: dict[str, Any]) -> None:
    res = subprocess.run(
        ["/usr/bin/pactl", "list", "short", "sources"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    names = [line.split("\t")[1] for line in res.stdout.splitlines() if "\t" in line]
    if cfg["microphone"] not in names:
        raise RuntimeError(f"Expected microphone '{cfg['microphone']}' is unavailable.")


def configured_audio_tracks(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Base MKV audio tracks: Full Mix (fallback) + Mic. Individual app tracks are attached dynamically by audio_ring_daemon."""
    return [
        {"index": 0, "id": "mix", "label": "Full Mix"},
        {"index": 1, "id": "mic", "label": "Mic"},
    ]


def build_gsr_command(cfg: dict[str, Any], monitor: str, pipe_path: pathlib.Path) -> list[str]:
    mic = "device:" + cfg["microphone"]
    all_apps = "app-inverse:__screen_studio_unused_exclusion__"

    codec = cfg.get("codec", "hevc")
    bm = cfg.get("bitrate_mode", "qp")
    quality = str(cfg.get("quality", "very_high")) if bm == "qp" else str(cfg.get("bitrate_kbps", 22000))

    return [
        "/usr/bin/gpu-screen-recorder",
        "-w", monitor,
        "-s", "0x0",
        "-f", str(cfg.get("fps", 60)),
        "-fm", "vfr",
        "-k", codec,
        "-encoder", "gpu",
        "-fallback-cpu-encoding", "no",
        "-c", "mkv",
        "-bm", bm,
        "-q", quality,
        "-tune", "performance",
        "-cr", "limited",
        "-keyint", "1",
        "-ac", "aac",
        "-ab", "192",
        "-a", "|".join([all_apps, mic]),
        "-a", mic,
        "-o", str(pipe_path),
        "-v", "no",
    ]


def build_segmenter_command(pipe_path: pathlib.Path, run_dir: pathlib.Path, segment_seconds: int) -> list[str]:
    return [
        "/usr/bin/ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-loglevel", "warning",
        "-f", "matroska",
        "-i", str(pipe_path),
        "-map", "0",
        "-c", "copy",
        "-f", "segment",
        "-segment_format", "matroska",
        "-segment_time", str(segment_seconds),
        "-reset_timestamps", "1",
        "-segment_list", str(run_dir / "index.csv"),
        "-segment_list_type", "csv",
        "-segment_list_flags", "+live",
        str(run_dir / "seg_%09d.mkv"),
    ]


def _concat_segments(segments: list[dict[str, Any]], seg_dir: pathlib.Path, out_path: pathlib.Path) -> None:
    """Losslessly concatenate keyframe-aligned MKV segments into out_path."""
    concat_file = seg_dir / f".concat_{uuid.uuid4().hex[:8]}.txt"
    lines = ["ffconcat version 1.0"]
    for row in segments:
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
                "-map", "0",
                "-c", "copy",
                "-f", "matroska",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            timeout=600,
        )
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {res.stderr.strip()[-500:]}")
    finally:
        concat_file.unlink(missing_ok=True)


class RingDaemon:
    def __init__(self) -> None:
        ensure_runtime_dir()
        self.cfg = load_settings()
        if not self.cfg.get("capture_enabled"):
            raise RuntimeError("Capture is disabled in settings.json.")
        self.storage = verify_recordings_root(self.cfg, create=True, check_space=True)
        self.hdd_root = pathlib.Path(self.storage["root"])
        self.monitor = detect_monitor(self.cfg)
        verify_mic_available(self.cfg)

        self.segment_seconds = max(2, min(10, int(self.cfg.get("segment_seconds", 5))))
        self.replay_seconds = max(30, int(self.cfg.get("replay_seconds", 600)))

        SHM_SCREEN_DIR.mkdir(mode=0o700, exist_ok=True)
        self._clean_stale_shm()

        self.session_id = time.strftime("%Y-%m-%d_%H-%M-%S") + "_ring_" + uuid.uuid4().hex[:8]
        self.run_dir = SHM_SCREEN_DIR / f"run_{self.session_id}"
        self.run_dir.mkdir(mode=0o700)
        self.pipe_path = self.run_dir / "pipe.mkv"
        os.mkfifo(self.pipe_path, 0o600)

        self.stop_event = threading.Event()
        self.lock = threading.RLock()
        self.rows: list[dict[str, Any]] = []
        self.anchor_monotonic: float | None = None
        self.started_monotonic = time.monotonic()
        self.bookmarks: list[dict[str, Any]] = []
        self.webcam_requests: list[dict[str, Any]] = []
        self.active_recording: dict[str, Any] | None = None
        self.export_threads: list[threading.Thread] = []
        self.last_state_write = 0.0

        self.gsr_log = (self.run_dir / "gsr.log").open("wb")
        self.ff_log = (self.run_dir / "ffmpeg.log").open("wb")
        self.ff_proc: subprocess.Popen | None = None
        self.gsr_proc: subprocess.Popen | None = None
        self.sock: socket.socket | None = None

    def _clean_stale_shm(self) -> None:
        for entry in SHM_SCREEN_DIR.iterdir():
            if not entry.is_dir() or entry.is_symlink() or not entry.name.startswith("run_"):
                continue
            owner_file = entry / "owner.json"
            alive = False
            if owner_file.exists():
                try:
                    pid = json.loads(owner_file.read_text()).get("pid")
                    if isinstance(pid, int) and pathlib.Path(f"/proc/{pid}/cmdline").exists():
                        cmd = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes()
                        if b"ring_daemon" in cmd or b"screen_studio" in cmd:
                            alive = True
                except (OSError, ValueError):
                    pass
            if not alive:
                shutil.rmtree(entry, ignore_errors=True)

    def start(self) -> None:
        atomic_write_json(self.run_dir / "owner.json", {"pid": os.getpid(), "session": self.session_id})
        ff_cmd = build_segmenter_command(self.pipe_path, self.run_dir, self.segment_seconds)
        gsr_cmd = build_gsr_command(self.cfg, self.monitor, self.pipe_path)

        # Start FFmpeg FIFO reader before GSR writer to avoid blocking open()
        self.ff_proc = subprocess.Popen(
            ff_cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=self.ff_log,
            start_new_session=True,
            cwd=self.run_dir,
        )
        self.gsr_proc = subprocess.Popen(
            gsr_cmd,
            stdin=subprocess.DEVNULL,
            stdout=self.gsr_log,
            stderr=self.gsr_log,
            start_new_session=True,
            cwd=self.run_dir,
        )

        # Wait briefly to confirm both stay alive
        for _ in range(30):
            if self.gsr_proc.poll() is not None:
                err = (self.run_dir / "gsr.log").read_text(errors="replace")[-800:]
                raise RuntimeError(f"gpu-screen-recorder exited ({self.gsr_proc.returncode}): {err}")
            if self.ff_proc.poll() is not None:
                err = (self.run_dir / "ffmpeg.log").read_text(errors="replace")[-800:]
                raise RuntimeError(f"ffmpeg segmenter exited ({self.ff_proc.returncode}): {err}")
            time.sleep(0.1)

        self._start_ipc_server()
        self._write_state(force=True)
        notify(
            f"Replay buffer ready · {self.cfg.get('codec', 'hevc').upper()}",
            title="Replay Buffer On",
            icon="camera-video",
        )

    def _start_ipc_server(self) -> None:
        if RING_SOCK.exists():
            RING_SOCK.unlink()
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.bind(str(RING_SOCK))
        os.chmod(RING_SOCK, 0o600)
        self.sock.listen(16)
        self.sock.settimeout(0.5)
        threading.Thread(target=self._ipc_loop, daemon=True).start()

    def _ipc_loop(self) -> None:
        assert self.sock is not None
        while not self.stop_event.is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle_client, args=(conn,), daemon=True).start()

    def _handle_client(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(10)
            raw = conn.recv(65536).decode("utf-8", errors="replace").strip()
            req = json.loads(raw) if raw else {}
            resp = self.handle_command(req)
        except Exception as exc:
            resp = {"ok": False, "error": str(exc)}
        try:
            conn.sendall((json.dumps(resp) + "\n").encode("utf-8"))
        except OSError:
            pass
        finally:
            conn.close()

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
                "rel_start": start,
                "rel_end": end,
                "start": self.anchor_monotonic + start,
                "end": self.anchor_monotonic + end,
            })
        return rows

    def _ring_ram_mb(self) -> float:
        total = 0
        for p in self.run_dir.glob("seg_*.mkv"):
            try:
                total += p.stat().st_size
            except OSError:
                pass
        return round(total / (1024 * 1024), 1)

    def _write_state(self, force: bool = False, stopped_override: bool | None = None) -> None:
        now = time.monotonic()
        if not force and now - self.last_state_write < 1.0:
            return
        with self.lock:
            buffered = round(sum(r["end"] - r["start"] for r in self.rows if (self.run_dir / r["name"]).exists()), 1)
            rec_info = None
            if self.active_recording:
                rec = self.active_recording
                rec_info = {
                    "clip_id": rec["clip_id"],
                    "kind": rec["kind"],
                    "started_monotonic": rec["start_monotonic"],
                    "requested_monotonic": rec["requested_monotonic"],
                    "staged_segments": len(rec["staged"]),
                    "finalizing": rec.get("finalizing", False),
                }
            state = {
                "version": 2,
                "architecture": "ram_segmented_ring",
                "session": self.session_id,
                "mode": "recording" if self.active_recording else "replay",
                "pid": os.getpid(),
                "gsr_pid": self.gsr_proc.pid if self.gsr_proc else None,
                "ffmpeg_pid": self.ff_proc.pid if self.ff_proc else None,
                "stopped": self.stop_event.is_set() if stopped_override is None else stopped_override,
                "started_monotonic": self.started_monotonic,
                "anchor_monotonic": self.anchor_monotonic,
                "buffered_seconds": buffered,
                "ring_ram_mb": self._ring_ram_mb(),
                "segment_count": len(self.rows),
                "storage": self.storage,
                "active_recording": rec_info,
                "bookmarks_count": len(self.bookmarks),
                "webcam_requests": self.webcam_requests[-20:],
            }
            atomic_write_json(STATE_PATH, state)
            self.last_state_write = now

    def _stage_recording_segments(self) -> None:
        rec = self.active_recording
        if not rec:
            return
        stage_dir: pathlib.Path = rec["stage_dir"]
        staged_names: set[str] = rec["staged_names"]
        for row in self.rows:
            if row["end"] <= rec["start_monotonic"]:
                continue
            if rec.get("stop_monotonic") is not None and row["start"] > rec["stop_monotonic"]:
                continue
            if row["name"] in staged_names:
                continue
            src = self.run_dir / row["name"]
            if not src.exists():
                continue
            dst = stage_dir / row["name"]
            shutil.copy2(src, dst)
            staged_names.add(row["name"])
            rec["staged"].append(dict(row))

    def _prune_ring(self) -> None:
        if not self.rows:
            return
        now = time.monotonic()
        cutoff = now - (self.replay_seconds + self.segment_seconds * 2)
        keep_names = {r["name"] for r in self.rows if r["end"] >= cutoff}
        # Keep any segment still needed by an active recording that hasn't been copied yet
        if self.active_recording:
            rec = self.active_recording
            for r in self.rows:
                if r["end"] > rec["start_monotonic"] and r["name"] not in rec["staged_names"]:
                    keep_names.add(r["name"])
        for p in self.run_dir.glob("seg_*.mkv"):
            if p.name not in keep_names:
                # Only delete if it's already listed in index.csv (never delete the active in-flight segment!)
                if any(r["name"] == p.name for r in self.rows):
                    p.unlink(missing_ok=True)
        # Prune old bookmarks beyond retention window
        self.bookmarks = [b for b in self.bookmarks if b["monotonic"] >= cutoff]

    def _register_webcam_request(
        self,
        clip_id: str,
        kind: str,
        manifest_path: pathlib.Path,
        start_monotonic: float,
        end_monotonic: float | None,
    ) -> None:
        self.webcam_requests.append({
            "clip_id": clip_id,
            "kind": kind,
            "manifest_path": str(manifest_path),
            "start_monotonic": start_monotonic,
            "end_monotonic": end_monotonic,
        })
        self._write_state(force=True)

    def _update_webcam_request_end(
        self, clip_id: str, start_monotonic: float, end_monotonic: float, manifest_path: pathlib.Path
    ) -> None:
        for req in self.webcam_requests:
            if req["clip_id"] == clip_id:
                req["start_monotonic"] = start_monotonic
                req["end_monotonic"] = end_monotonic
                req["manifest_path"] = str(manifest_path)
                break
        # Keep stopped=False here during shutdown so webcam & audio daemons finish pairing cleanly before teardown
        self._write_state(force=True, stopped_override=False)

    def _wait_and_save_clip(
        self,
        clip_id: str,
        kind: str,
        seconds: int,
        requested_end: float,
        created_utc: str,
    ) -> None:
        """Wait for GSR -> FFmpeg pipeline latency (~3s) + in-flight segment so clips end right on the hotkey."""
        target_end = requested_end + 3.0
        deadline = time.monotonic() + self.segment_seconds + 4.5
        while time.monotonic() < deadline and not self.stop_event.is_set():
            with self.lock:
                if self.rows and self.rows[-1]["end"] >= target_end:
                    break
            time.sleep(0.1)

        with self.lock:
            cutoff = target_end - seconds
            selected = [
                r for r in self.rows
                if r["end"] > cutoff and r["start"] < target_end + 0.1 and (self.run_dir / r["name"]).exists()
            ]
            if not selected:
                notify("No completed segments available to save.", title="Clip Failed")
                return
            pin_dir = self.run_dir / f".pin_{clip_id}"
            pin_dir.mkdir(mode=0o700, exist_ok=True)
            pinned_rows = []
            for r in selected:
                src = self.run_dir / r["name"]
                if src.exists():
                    os.link(src, pin_dir / r["name"])
                    pinned_rows.append(dict(r))
            bm_snapshot = list(self.bookmarks)

        if not pinned_rows:
            shutil.rmtree(pin_dir, ignore_errors=True)
            return
        self._save_clip_worker(clip_id, kind, pin_dir, pinned_rows, bm_snapshot, created_utc)

    def _save_clip_worker(
        self,
        clip_id: str,
        kind: str,
        pin_dir: pathlib.Path,
        segments: list[dict[str, Any]],
        bookmarks: list[dict[str, Any]],
        created_utc: str,
    ) -> None:
        try:
            verify_recordings_root(self.cfg, create=True, check_space=True)
            partial = self.hdd_root / "Clips" / f".{clip_id}.partial.mkv"
            final = self.hdd_root / "Clips" / f"{clip_id}.mkv"
            _concat_segments(segments, pin_dir, partial)
            probe_info = probe_video(partial)
            partial.replace(final)
            start_m = segments[0]["start"]
            end_m = segments[-1]["end"]
            rel_bookmarks = [
                {"offset_seconds": round(b["monotonic"] - start_m, 2), "label": b["label"]}
                for b in bookmarks
                if start_m <= b["monotonic"] <= end_m
            ]
            manifest_path = write_clip_manifest(
                self.hdd_root,
                "Clips",
                clip_id,
                f"Clips/{final.name}",
                kind,
                start_m,
                end_m,
                created_utc,
                probe_info,
                rel_bookmarks,
                audio_tracks=configured_audio_tracks(self.cfg)[: probe_info["audio_count"]],
            )
            with self.lock:
                self._register_webcam_request(clip_id, kind, manifest_path, start_m, end_m)
            notify(
                f"Saved {probe_info['duration_seconds']:.0f}s clip · Click to open Studio",
                title="Clip Saved",
                timeout_ms=4000,
                open_studio_on_click=True,
            )
        except Exception as exc:
            notify(f"Clip save failed ({clip_id}): {exc}")
        finally:
            shutil.rmtree(pin_dir, ignore_errors=True)

    def _finalize_recording_worker(self, rec: dict[str, Any]) -> None:
        clip_id = rec["clip_id"]
        stage_dir: pathlib.Path = rec["stage_dir"]
        try:
            segments = sorted(rec["staged"], key=lambda r: r["start"])
            if not segments:
                raise RuntimeError("No video segments were captured for this recording.")
            verify_recordings_root(self.cfg, create=True, check_space=True)
            partial = self.hdd_root / "Recordings" / f".{clip_id}.partial.mkv"
            final = self.hdd_root / "Recordings" / f"{clip_id}.mkv"
            _concat_segments(segments, stage_dir, partial)
            probe_info = probe_video(partial)
            partial.replace(final)
            start_m = segments[0]["start"]
            end_m = segments[-1]["end"]
            rel_bookmarks = [
                {"offset_seconds": round(b["monotonic"] - start_m, 2), "label": b["label"]}
                for b in rec["bookmarks"]
                if start_m <= b["monotonic"] <= end_m
            ]
            manifest_path = write_clip_manifest(
                self.hdd_root,
                "Recordings",
                clip_id,
                f"Recordings/{final.name}",
                rec["kind"],
                start_m,
                end_m,
                rec["created_utc"],
                probe_info,
                rel_bookmarks,
                audio_tracks=configured_audio_tracks(self.cfg)[: probe_info["audio_count"]],
            )
            with self.lock:
                self._update_webcam_request_end(clip_id, start_m, end_m, manifest_path)
            notify(
                f"Saved {probe_info['duration_seconds']:.0f}s recording · Click to open Studio",
                title="Recording Saved",
                timeout_ms=4000,
                open_studio_on_click=True,
            )
        except Exception as exc:
            notify(f"Recording finalize failed ({clip_id}): {exc}")
        finally:
            shutil.rmtree(stage_dir, ignore_errors=True)

    def handle_command(self, req: dict[str, Any]) -> dict[str, Any]:
        cmd = req.get("cmd", "")
        with self.lock:
            if cmd == "status":
                self._write_state(force=True)
                return {"ok": True, "state": json.loads(STATE_PATH.read_text())}

            if cmd == "reload-config":
                self.cfg = load_settings()
                self.replay_seconds = max(30, int(self.cfg.get("replay_seconds", 600)))
                return {"ok": True, "message": "Settings reloaded."}

            if cmd == "bookmark":
                now = time.monotonic()
                label = str(req.get("label") or "Highlight")
                bm = {"monotonic": now, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "label": label}
                self.bookmarks.append(bm)
                if self.active_recording:
                    self.active_recording["bookmarks"].append(bm)
                self._write_state(force=True)
                notify(f"Bookmark added: {label}")
                return {"ok": True, "bookmark": bm}

            if cmd == "save-clip":
                seconds = int(req.get("seconds") or self.cfg.get("quick_clip_seconds", 60))
                kind = str(req.get("kind") or ("clip_extended" if seconds > 120 else "clip_quick"))
                requested_end = time.monotonic()
                if not self.rows:
                    return {"ok": False, "error": "Buffer is still warming up (wait a few seconds for the first segment)."}
                ts = time.strftime("%Y-%m-%d_%H-%M-%S")
                clip_id = f"Clip_{ts}_{uuid.uuid4().hex[:4]}"
                created_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                t = threading.Thread(
                    target=self._wait_and_save_clip,
                    args=(clip_id, kind, seconds, requested_end, created_utc),
                    daemon=False,
                )
                t.start()
                self.export_threads.append(t)
                return {"ok": True, "clip_id": clip_id, "seconds": seconds, "status": "saving"}

            if cmd == "start-recording":
                if self.active_recording:
                    return {"ok": False, "error": "A recording is already active."}
                verify_recordings_root(self.cfg, create=True, check_space=True)
                lookback = max(0, int(req.get("lookback_seconds", 0)))
                kind = "recording_retro" if lookback > 0 else "recording_manual"
                now = time.monotonic()
                start_m = now - lookback
                ts = time.strftime("%Y-%m-%d_%H-%M-%S")
                clip_id = f"Recording_{ts}_{uuid.uuid4().hex[:4]}"
                stage_dir = self.hdd_root / f".staging_{clip_id}"
                stage_dir.mkdir(mode=0o700)
                created_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                self.active_recording = {
                    "clip_id": clip_id,
                    "kind": kind,
                    "start_monotonic": start_m,
                    "requested_monotonic": now,
                    "stop_monotonic": None,
                    "finalizing": False,
                    "stage_dir": stage_dir,
                    "staged": [],
                    "staged_names": set(),
                    "bookmarks": [b for b in self.bookmarks if b["monotonic"] >= start_m],
                    "created_utc": created_utc,
                }
                self._stage_recording_segments()
                self._register_webcam_request(
                    clip_id,
                    kind,
                    self.hdd_root / "Recordings" / f"{clip_id}.clip.json",
                    start_m,
                    None,
                )
                self._write_state(force=True)
                if lookback > 0:
                    notify(f"Past {lookback}s + live recording active", title="Recording Started", icon="media-record")
                else:
                    notify("Manual recording active", title="Recording Started", icon="media-record")
                return {"ok": True, "clip_id": clip_id, "kind": kind, "lookback_seconds": lookback}

            if cmd == "stop-recording":
                if not self.active_recording:
                    return {"ok": False, "error": "No active recording to stop."}
                if self.active_recording.get("finalizing"):
                    return {"ok": False, "error": "Recording is already finalizing."}
                # Account for GSR -> FFmpeg pipeline latency (~3s), matching _wait_and_save_clip
                self.active_recording["stop_monotonic"] = time.monotonic() + 3.0
                self.active_recording["finalizing"] = True
                clip_id = self.active_recording["clip_id"]
                self._write_state(force=True)
                notify("Finalizing recording…", title="Stopping Recording", icon="media-playback-stop", timeout_ms=1500)
                return {"ok": True, "clip_id": clip_id, "status": "finalizing"}

            if cmd == "stop-daemon":
                self.stop_event.set()
                return {"ok": True, "status": "stopping"}

            return {"ok": False, "error": f"Unknown command: {cmd}"}

    def run_forever(self) -> None:
        try:
            while not self.stop_event.is_set():
                if self.gsr_proc and self.gsr_proc.poll() is not None:
                    raise RuntimeError(f"gpu-screen-recorder exited unexpectedly ({self.gsr_proc.returncode})")
                if self.ff_proc and self.ff_proc.poll() is not None:
                    raise RuntimeError(f"ffmpeg segmenter exited unexpectedly ({self.ff_proc.returncode})")

                with self.lock:
                    self.rows = self._read_index()
                    self._stage_recording_segments()

                    # Check if a finalizing recording has captured up to stop_monotonic (or waited enough)
                    if self.active_recording and self.active_recording.get("finalizing"):
                        rec = self.active_recording
                        stop_m = rec["stop_monotonic"]
                        last_end = self.rows[-1]["end"] if self.rows else 0.0
                        if last_end >= stop_m or time.monotonic() - stop_m >= self.segment_seconds + 2.0:
                            self._stage_recording_segments()
                            finished = self.active_recording
                            self.active_recording = None
                            t = threading.Thread(target=self._finalize_recording_worker, args=(finished,), daemon=False)
                            t.start()
                            self.export_threads.append(t)
                            self._write_state(force=True)

                    self._prune_ring()
                    self.export_threads = [t for t in self.export_threads if t.is_alive()]

                self._write_state(force=False)
                self.stop_event.wait(0.25)
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        self.stop_event.set()
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        RING_SOCK.unlink(missing_ok=True)

        # Stop GSR cleanly so FFmpeg flushes the final in-flight segment!
        if self.gsr_proc and self.gsr_proc.poll() is None:
            self.gsr_proc.send_signal(signal.SIGINT)
            try:
                self.gsr_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.gsr_proc.kill()
                self.gsr_proc.wait(timeout=2)

        if self.ff_proc and self.ff_proc.poll() is None:
            try:
                self.ff_proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.ff_proc.terminate()
                try:
                    self.ff_proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.ff_proc.kill()
                    self.ff_proc.wait(timeout=2)

        # Finalize any active recording BEFORE marking state stopped so webcam & audio daemons see end_monotonic + manifest!
        with self.lock:
            self.rows = self._read_index()
            if self.active_recording:
                self.active_recording["stop_monotonic"] = time.monotonic() + 10.0
                self._stage_recording_segments()
                rec = self.active_recording
                self.active_recording = None
                self._finalize_recording_worker(rec)

        for t in self.export_threads:
            t.join(timeout=60)

        self.gsr_log.close()
        self.ff_log.close()
        self._write_state(force=True, stopped_override=True)
        shutil.rmtree(self.run_dir, ignore_errors=True)


def main() -> None:
    daemon = RingDaemon()

    def _sig(_signum, _frame):
        daemon.stop_event.set()

    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)
    daemon.start()
    daemon.run_forever()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        notify(f"Ring daemon error: {exc}")
        sys.exit(1)
