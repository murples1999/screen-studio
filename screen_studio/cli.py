"""CLI controller for Screen Studio (drop-in replacement for ~/.local/bin/jeff-gsr)."""
from __future__ import annotations

import fcntl
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import uuid
from typing import Any

from .config import (
    RUNTIME_DIR,
    atomic_write_json,
    ensure_runtime_dir,
    load_settings,
)
from .ring_daemon import RING_SOCK, STATE_PATH, notify
from .storage import verify_recordings_root

INTENT_PATH = RUNTIME_DIR / "intent.json"


def desktop_id() -> str:
    return os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or os.environ.get("XDG_SESSION_ID", "unknown")


def intent_read(cfg: dict[str, Any]) -> dict[str, Any]:
    current = json.loads(INTENT_PATH.read_text()) if INTENT_PATH.exists() else {}
    if current.get("desktop_id") != desktop_id():
        return {
            "desktop_id": desktop_id(),
            "replay_enabled": cfg.get("auto_replay_on_login", True),
            "stop_all": False,
            "service_stopping": False,
            "reason": "desktop login",
        }
    return current


def intent_write(intent: dict[str, Any]) -> None:
    atomic_write_json(INTENT_PATH, intent)


def state_read() -> dict[str, Any]:
    return json.loads(STATE_PATH.read_text()) if STATE_PATH.exists() else {}


def send_ipc(payload: dict[str, Any], timeout: float = 15.0) -> dict[str, Any]:
    if not RING_SOCK.exists():
        raise RuntimeError("Ring daemon is not running.")
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(str(RING_SOCK))
        sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
        chunks = []
        while True:
            data = sock.recv(65536)
            if not data:
                break
            chunks.append(data)
            if b"\n" in data:
                break
        return json.loads(b"".join(chunks).decode("utf-8"))
    finally:
        sock.close()


def daemon_alive() -> bool:
    try:
        resp = send_ipc({"cmd": "status"}, timeout=2.0)
        return bool(resp.get("ok"))
    except (OSError, RuntimeError, ValueError):
        return False


def start_daemon() -> None:
    if daemon_alive():
        return
    # Ensure no stray gpu-screen-recorder is holding KMS
    existing = subprocess.run(["/usr/bin/pgrep", "-f", "^(/usr/bin/)?gpu-screen-recorder( |$)"], capture_output=True)
    if existing.returncode == 0:
        raise RuntimeError("Another gpu-screen-recorder instance is already running; stop it first.")

    log_path = RUNTIME_DIR / "ring-daemon.log"
    env = os.environ.copy()
    project_root = str(pathlib.Path(__file__).resolve().parent.parent)
    env["PYTHONPATH"] = project_root + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    with log_path.open("ab") as log:
        proc = subprocess.Popen(
            ["/usr/bin/python3", "-m", "screen_studio.ring_daemon"],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            env=env,
            start_new_session=True,
        )
    for _ in range(80):
        if daemon_alive():
            return
        if proc.poll() is not None:
            tail = log_path.read_text(errors="replace")[-600:]
            raise RuntimeError(f"Ring daemon exited ({proc.returncode}): {tail}")
        time.sleep(0.1)
    raise RuntimeError("Ring daemon startup timed out; check /run/user/1000/jeff-gsr/ring-daemon.log.")


def stop_daemon() -> None:
    if not daemon_alive():
        return
    try:
        send_ipc({"cmd": "stop-daemon"}, timeout=5.0)
    except (OSError, RuntimeError):
        pass
    for _ in range(120):
        if not daemon_alive():
            return
        time.sleep(0.1)
    raise RuntimeError("Ring daemon is still shutting down.")


def _require_resp(resp: dict[str, Any]) -> dict[str, Any]:
    if not resp.get("ok"):
        raise RuntimeError(resp.get("error") or "Command failed.")
    return resp


def _ensure_running_for_capture(cfg: dict[str, Any]) -> None:
    if not cfg.get("capture_enabled"):
        raise RuntimeError("Capture is disabled in settings.json.")
    if not daemon_alive():
        start_daemon()


def run_action(action: str, extra_args: list[str] | None = None) -> None:
    extra_args = extra_args or []
    cfg = load_settings()
    ensure_runtime_dir()

    if action == "doctor":
        print("Capture enabled:", cfg["capture_enabled"])
        print("Daemon alive:", daemon_alive())
        print(json.dumps(verify_recordings_root(cfg), indent=2))
        return

    if action == "status":
        running = daemon_alive()
        print(json.dumps({
            "capture_enabled": cfg["capture_enabled"],
            "running": running,
            "intent": intent_read(cfg),
            "state": state_read() if running else {},
        }, indent=2))
        return

    if action == "status-notify":
        running = daemon_alive()
        if not running:
            notify("Capture stopped. Press Super+End to enable the 10m RAM replay buffer.")
            return
        st = state_read()
        rec = st.get("active_recording")
        buf = st.get("buffered_seconds", 0)
        ram = st.get("ring_ram_mb", 0)
        if rec:
            notify(f"Recording active ({rec['kind']}) · Buffer: {buf:.0f}s ({ram:.0f} MB RAM)")
        else:
            notify(f"Replay buffer active · {buf:.0f}s buffered ({ram:.0f} MB RAM)")
        return

    if action == "open-studio":
        project_root = pathlib.Path(__file__).resolve().parent.parent
        venv_py = project_root / ".venv/bin/python3"
        py_bin = str(venv_py) if venv_py.exists() else "/usr/bin/python3"
        env = os.environ.copy()
        env["PYTHONPATH"] = str(project_root) + (":" + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        subprocess.Popen(
            [py_bin, "-m", "screen_studio.ui.app"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            start_new_session=True,
        )
        return

    with (RUNTIME_DIR / "command.lock").open("a") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX if action == "session-stop" else fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Another capture command is still completing; try again shortly.")

        intent = intent_read(cfg)
        running = daemon_alive()
        st = state_read() if running else {}
        recording = bool(running and st.get("active_recording"))

        if action == "supervisor-init":
            intent["service_stopping"] = False
            intent_write(intent)
            return

        if action == "session-stop":
            intent["service_stopping"] = True
            intent_write(intent)
            if running:
                stop_daemon()
            return

        if action == "stop":
            intent.update(replay_enabled=False, stop_all=True, reason="explicit stop-all")
            intent_write(intent)
            if running:
                stop_daemon()
                notify("All capture stopped", title="Screen Studio", icon="media-playback-stop")
            else:
                notify("Capture is already off", title="Screen Studio", icon="media-playback-stop")
            return

        if action == "ensure-replay":
            intent_write(intent)
            if intent.get("service_stopping"):
                return
            if running:
                if intent.get("stop_all") or (not recording and not intent.get("replay_enabled")):
                    stop_daemon()
                return
            if intent.get("replay_enabled") and not intent.get("stop_all") and cfg.get("capture_enabled"):
                start_daemon()
            return

        if action in ("replay-toggle", "buffer-on", "buffer-off"):
            wanted = (not intent.get("replay_enabled", False)) if action == "replay-toggle" else (action == "buffer-on")
            intent.update(replay_enabled=wanted, stop_all=False, service_stopping=False, reason=action)
            intent_write(intent)
            if wanted:
                if not running:
                    start_daemon()
                else:
                    notify("Replay buffer is already active", title="Replay Buffer", icon="camera-video")
            else:
                if recording:
                    notify("Will stop buffer once recording finishes", title="Replay Buffer", icon="camera-video")
                elif running:
                    stop_daemon()
                    notify("10m RAM buffer turned off", title="Replay Buffer Off", icon="media-playback-stop")
            return

        if action in ("clip-quick", "replay-save"):
            if not running:
                raise RuntimeError("Replay buffer is off. Enable it with Super+End first.")
            secs = int(extra_args[0]) if extra_args else int(cfg.get("quick_clip_seconds", 60))
            _require_resp(send_ipc({"cmd": "save-clip", "seconds": secs, "kind": "clip_quick"}))
            return

        if action == "clip-extended":
            if not running:
                raise RuntimeError("Replay buffer is off. Enable it with Super+End first.")
            secs = int(extra_args[0]) if extra_args else int(cfg.get("extended_clip_seconds", 300))
            _require_resp(send_ipc({"cmd": "save-clip", "seconds": secs, "kind": "clip_extended"}))
            return

        if action == "bookmark":
            if not running:
                raise RuntimeError("Replay buffer is off; cannot place bookmark.")
            label = " ".join(extra_args) if extra_args else "Highlight"
            _require_resp(send_ipc({"cmd": "bookmark", "label": label}))
            return

        if action == "clip-toggle":
            if not running:
                raise RuntimeError("Enable replay buffer first (Super+End) to record retroactively.")
            if recording:
                _require_resp(send_ipc({"cmd": "stop-recording"}))
                if not intent.get("replay_enabled"):
                    stop_daemon()
            else:
                lookback = int(cfg.get("retro_lookback_seconds", 120))
                _require_resp(send_ipc({"cmd": "start-recording", "lookback_seconds": lookback}))
            return

        if action in ("record-toggle", "record-start", "record-stop"):
            if action == "record-stop" or (action == "record-toggle" and recording):
                if not recording:
                    return
                _require_resp(send_ipc({"cmd": "stop-recording"}))
                if not intent.get("replay_enabled"):
                    stop_daemon()
                return
            if recording:
                return
            intent["stop_all"] = False
            intent_write(intent)
            _ensure_running_for_capture(cfg)
            _require_resp(send_ipc({"cmd": "start-recording", "lookback_seconds": 0}))
            return

        if action == "ui-click":
            if recording:
                run_action("record-stop")
            elif intent.get("replay_enabled"):
                run_action("buffer-off")
            else:
                run_action("buffer-on")
            return

        if action == "reload-config":
            if running:
                _require_resp(send_ipc({"cmd": "reload-config"}))
            return

        raise RuntimeError(
            "Use: status | status-notify | doctor | clip-quick | clip-extended | clip-toggle | "
            "record-toggle | replay-toggle | bookmark | stop | open-studio"
        )


def main() -> None:
    action = sys.argv[1] if len(sys.argv) >= 2 else "help"
    extra = sys.argv[2:]
    try:
        run_action(action, extra)
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
        if action == "ensure-replay":
            print(str(error), file=sys.stderr, flush=True)
        else:
            notify(str(error))
        sys.exit(1)


if __name__ == "__main__":
    main()
