#!/usr/bin/python3
"""Read-only screen-capture status for Quickshell bar widget."""
import json
import os
from pathlib import Path


def collect():
    uid = os.getuid()
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{uid}")) / "screen-studio"
    try:
        state = json.loads((runtime / "state.json").read_text())
    except (OSError, ValueError):
        state = {}
    try:
        intent = json.loads((runtime / "intent.json").read_text())
    except (OSError, ValueError):
        intent = {}
    try:
        cfg = json.loads((Path.home() / ".config/screen-studio/settings.json").read_text())
    except (OSError, ValueError):
        cfg = {}

    alive = False
    pid = state.get("pid")
    if isinstance(pid, int) and pid > 0 and not state.get("stopped"):
        try:
            proc = Path("/proc") / str(pid)
            if proc.stat().st_uid == uid and b"ring_daemon" in (proc / "cmdline").read_bytes():
                alive = True
        except OSError:
            pass

    if alive:
        rec = state.get("active_recording")
        if rec:
            mode = "highlight" if rec.get("kind") == "recording_retro" else "manual"
        else:
            mode = "replay"
    else:
        mode = "inactive"

    desktop_id = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or os.environ.get("XDG_SESSION_ID", "unknown")
    if intent.get("desktop_id") == desktop_id:
        replay_enabled = bool(intent.get("replay_enabled"))
    else:
        replay_enabled = bool(cfg.get("auto_replay_on_login", True))

    return {
        "mode": mode,
        "pids": [pid] if alive else [],
        "replay_enabled": replay_enabled,
        "managed": True,
        "buffered_seconds": state.get("buffered_seconds", 0) if alive else 0,
        "ring_ram_mb": state.get("ring_ram_mb", 0) if alive else 0,
    }


if __name__ == "__main__":
    print(json.dumps(collect()))
