"""Low-CPU shared webcam broker for Discord/Apps (/dev/video10) and Recorder (/dev/video11).

Fixes 24/7 idle CPU burn by running the v4l2loopback standby feed at 1 fps instead of 30 fps
(30x less CPU while keeping exclusive_caps devices visible in Discord's camera selector).
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import signal
import subprocess
import threading
import time
from typing import Any

from .config import RUNTIME_DIR, atomic_write_json, ensure_runtime_dir, load_settings
from .ring_daemon import STATE_PATH

DISCORD_DEVICE = "/dev/video10"
RECORD_DEVICE = "/dev/video11"
LABELS = {
    DISCORD_DEVICE: "Brio-Shared-Discord",
    RECORD_DEVICE: "Brio-Shared-Recorder",
}


def validate_virtual_devices() -> None:
    for device in (DISCORD_DEVICE, RECORD_DEVICE):
        name_path = pathlib.Path("/sys/class/video4linux") / pathlib.Path(device).name / "name"
        if not pathlib.Path(device).exists() or not name_path.exists():
            raise RuntimeError(f"Virtual camera device ({device}) is not loaded.")


def producer_command(settings: dict[str, Any], standby: bool = False) -> list[str]:
    device = settings["device"]
    if not (device.startswith("/dev/v4l/by-id/") or re.fullmatch(r"/dev/video\d+", device)):
        raise RuntimeError(f"Invalid webcam device path: {device}")
    validate_virtual_devices()

    size = settings.get("size", "1920x1080")
    fps = int(settings.get("fps", 30))
    standby_fps = max(1, int(settings.get("standby_fps", 1)))

    args = [
        "/usr/bin/ffmpeg",
        "-hide_banner",
        "-nostdin",
        "-y",
        "-loglevel", "warning",
        "-threads", "2",
        "-filter_threads", "2",
    ]
    if standby:
        args += ["-re", "-f", "lavfi", "-i", f"color=c=black:s={size}:r={standby_fps}"]
        out_fps = str(standby_fps)
    else:
        args += [
            "-f", "v4l2",
            "-input_format", "mjpeg",
            "-framerate", str(fps),
            "-video_size", size,
            "-i", device,
        ]
        out_fps = str(fps)

    for output in (DISCORD_DEVICE, RECORD_DEVICE):
        args += [
            "-map", "0:v:0",
            "-an",
            "-c:v", "rawvideo",
            "-threads:v", "1",
            "-pix_fmt", "yuv420p",
            "-r", out_fps,
            "-f", "v4l2",
            output,
        ]
    return args


def screen_capture_active() -> bool:
    if not STATE_PATH.exists():
        return False
    try:
        state = json.loads(STATE_PATH.read_text())
    except (OSError, ValueError):
        return False
    if state.get("stopped"):
        return False
    pid = state.get("pid")
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        proc = pathlib.Path("/proc") / str(pid)
        if proc.stat().st_uid != os.getuid():
            return False
        cmd = (proc / "cmdline").read_bytes()
        return b"ring_daemon" in cmd or b"gpu-screen-recorder" in cmd
    except OSError:
        return False


def other_discord_users(producer_pid: int) -> list[int]:
    try:
        res = subprocess.run(["/usr/bin/fuser", DISCORD_DEVICE], capture_output=True, text=True, timeout=3)
        return [int(v) for v in res.stdout.split() if v.isdigit() and int(v) != producer_pid]
    except (OSError, subprocess.SubprocessError):
        return []


def devices_ready() -> bool:
    for device in LABELS:
        res = subprocess.run(
            ["/usr/bin/v4l2-ctl", "--device", device, "--info"],
            capture_output=True,
            text=True,
            timeout=2,
            env={**os.environ, "LC_ALL": "C"},
        )
        if res.returncode or "Video Capture" not in res.stdout:
            return False
    return True


def stop_proc(proc: subprocess.Popen | None) -> None:
    if proc and proc.poll() is None:
        proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)


def main() -> None:
    ensure_runtime_dir()
    ending = threading.Event()

    def _sig(_signum, _frame):
        ending.set()

    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)

    producer: subprocess.Popen | None = None
    producer_kind: str | None = None
    previous: dict[str, Any] | None = None
    retry_at = 0.0
    last_needed = 0.0
    error: str | None = None

    log_path = RUNTIME_DIR / "shared-camera.log"
    log = log_path.open("ab", buffering=0)

    def publish(value: dict[str, Any]) -> None:
        nonlocal previous
        if value == previous:
            return
        atomic_write_json(RUNTIME_DIR / "shared-camera.json", value)
        previous = value

    try:
        while not ending.is_set():
            try:
                cfg = load_settings()
                settings = cfg.get("webcam", {})
                enabled = bool(cfg.get("capture_enabled") and settings.get("enabled") and settings.get("sharing_enabled"))
                screen_on = screen_capture_active()
                discord_on = bool(other_discord_users(producer.pid if producer else -1))
                wanted = enabled and (screen_on or discord_on)
                now = time.monotonic()
                if wanted:
                    last_needed = now

                if producer and producer.poll() is not None:
                    failed_kind = producer_kind
                    producer = None
                    producer_kind = None
                    if failed_kind == "camera":
                        error = "Brio 101 is busy in another app or disconnected."
                        print(error, flush=True)
                    else:
                        error = "Shared camera standby feed exited."
                    retry_at = now + 3.0

                needs_camera = wanted or (producer_kind == "camera" and now - last_needed <= 3.0)
                target_kind = ("camera" if (needs_camera and now >= retry_at) else "standby") if enabled else None

                if producer and producer_kind != target_kind:
                    stop_proc(producer)
                    producer = None
                    producer_kind = None

                if target_kind and not producer:
                    producer = subprocess.Popen(
                        producer_command(settings, standby=(target_kind == "standby")),
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=log,
                        start_new_session=True,
                    )
                    producer_kind = target_kind
                    if producer_kind == "camera":
                        error = None
                if not enabled:
                    error = None

                is_available = bool(producer and producer.poll() is None and devices_ready())
                is_ready = is_available and producer_kind == "camera"
                publish({
                    "active": is_ready,
                    "ready": is_ready,
                    "available": is_available,
                    "source": producer_kind,
                    "switching_to_camera": bool(enabled and needs_camera and not is_ready and error is None),
                    "producer_pid": producer.pid if producer else None,
                    "physical_device": settings.get("device"),
                    "discord_device": DISCORD_DEVICE,
                    "recording_device": RECORD_DEVICE,
                    "error": error,
                    "screen_capture_requested": screen_on,
                    "discord_active": discord_on,
                })

                if log_path.exists() and log_path.stat().st_size > 65536:
                    tail = log_path.read_bytes()[-32768:]
                    log.close()
                    log_path.write_bytes(tail)
                    log = log_path.open("ab", buffering=0)
            except Exception as exc:
                stop_proc(producer)
                producer = None
                producer_kind = None
                retry_at = time.monotonic() + 5.0
                publish({
                    "active": False,
                    "ready": False,
                    "error": str(exc),
                    "discord_device": DISCORD_DEVICE,
                    "recording_device": RECORD_DEVICE,
                })
            ending.wait(0.25)
    finally:
        stop_proc(producer)
        log.close()
        publish({"active": False, "ready": False, "service_stopped": True})


if __name__ == "__main__":
    main()
