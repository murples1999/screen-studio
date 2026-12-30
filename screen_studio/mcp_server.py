"""Built-in MCP (Model Context Protocol) stdio server for Screen Studio.

Exposes the exact same core library, project editing, transcription, export, and live capture
tools used by the Studio Hub UI so an AI can collaborate on the same clip/project seamlessly.
Zero external dependencies (pure Python JSON-RPC 2.0 over stdio).
"""
from __future__ import annotations

import json
import sys
import traceback
from typing import Any

from . import __version__
from .captions import transcribe_clip
from .cli import daemon_alive, run_action, state_read
from .config import load_settings, save_settings
from .exporter import EXPORT_PRESETS, export_clip
from .library import delete_clip, list_clips, load_project, patch_project

SERVER_INFO = {"name": "screen-studio", "version": __version__}
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_clips",
        "description": "List all saved clips and recordings in the Screen Studio library with durations, paired webcam status, and bookmarks.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_project",
        "description": "Get clip metadata and its non-destructive .project.json edit state (trim, aspect ratio, crop, webcam layout, audio tracks, captions).",
        "inputSchema": {
            "type": "object",
            "properties": {"clip_id": {"type": "string"}},
            "required": ["clip_id"],
        },
    },
    {
        "name": "update_project",
        "description": "Deep-merge edits into a clip's .project.json (trim_start, trim_end, aspect_ratio ['21:9'|'16:9'|'9:16'], crop {x,y,zoom}, webcam {enabled,mode,x,y,width,corner_style,split_ratio,sync_offset}, audio {tracks,auto_level}, captions, export_preset). The Studio UI live-reloads changes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "clip_id": {"type": "string"},
                "patch": {"type": "object"},
            },
            "required": ["clip_id", "patch"],
        },
    },
    {
        "name": "generate_captions",
        "description": "Run local GPU faster-whisper on a clip's audio (mic, mic_discord, or all) to generate editable TikTok-style word-level captions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "clip_id": {"type": "string"},
                "source": {"type": "string", "enum": ["mic", "mic_discord", "all"]},
                "model_size": {"type": "string", "default": "small.en"},
            },
            "required": ["clip_id"],
        },
    },
    {
        "name": "export_clip",
        "description": "Render and export a clip using its current .project.json settings via NVENC H.264 MP4 into HDD Exports/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "clip_id": {"type": "string"},
                "preset": {"type": "string", "enum": list(EXPORT_PRESETS.keys())},
                "output_name": {"type": "string"},
            },
            "required": ["clip_id"],
        },
    },
    {
        "name": "delete_clip",
        "description": "Delete a clip/recording and its sidecar files from the library.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "clip_id": {"type": "string"},
                "delete_webcam": {"type": "boolean", "default": True},
            },
            "required": ["clip_id"],
        },
    },
    {
        "name": "capture_status",
        "description": "Inspect live RAM replay buffer status, active recording state, and current recorder settings.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "capture_action",
        "description": "Control live screen capture: clip-quick, clip-extended, clip-toggle (retroactive+continue), record-toggle, replay-toggle, bookmark, stop.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["clip-quick", "clip-extended", "clip-toggle", "record-toggle", "replay-toggle", "bookmark", "stop"],
                },
                "arg": {"type": "string", "description": "Optional duration seconds or bookmark label"},
            },
            "required": ["action"],
        },
    },
    {
        "name": "update_settings",
        "description": "Update Screen Studio capture settings (quick_clip_seconds, extended_clip_seconds, retro_lookback_seconds, replay_seconds, webcam.enabled, etc.).",
        "inputSchema": {
            "type": "object",
            "properties": {"patch": {"type": "object"}},
            "required": ["patch"],
        },
    },
]


def _dispatch_tool(name: str, args: dict[str, Any]) -> Any:
    if name == "list_clips":
        return {"clips": list_clips(generate_thumbs=False)}
    if name == "get_project":
        clip, project = load_project(args["clip_id"])
        return {"clip": clip, "project": project}
    if name == "update_project":
        return {"project": patch_project(args["clip_id"], args["patch"])}
    if name == "generate_captions":
        return transcribe_clip(
            args["clip_id"],
            source=args.get("source"),
            model_size=args.get("model_size", "small.en"),
        )
    if name == "export_clip":
        return export_clip(
            args["clip_id"],
            preset_id=args.get("preset"),
            output_name=args.get("output_name"),
        )
    if name == "delete_clip":
        return delete_clip(args["clip_id"], delete_webcam=args.get("delete_webcam", True))
    if name == "capture_status":
        return {"running": daemon_alive(), "state": state_read(), "settings": load_settings()}
    if name == "capture_action":
        extra = [args["arg"]] if args.get("arg") else []
        run_action(args["action"], extra)
        return {"ok": True, "action": args["action"]}
    if name == "update_settings":
        cfg = load_settings()
        for k, v in args["patch"].items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
        save_settings(cfg)
        if daemon_alive():
            run_action("reload-config")
        return {"ok": True, "settings": cfg}
    raise ValueError(f"Unknown tool: {name}")


def _send(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params") or {}

            if method == "initialize":
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": PROTOCOL_VERSION,
                        "capabilities": {"tools": {}},
                        "serverInfo": SERVER_INFO,
                    },
                })
            elif method == "notifications/initialized":
                continue
            elif method == "ping":
                _send({"jsonrpc": "2.0", "id": req_id, "result": {}})
            elif method == "tools/list":
                _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
            elif method == "tools/call":
                tool_name = params.get("name", "")
                tool_args = params.get("arguments") or {}
                try:
                    result = _dispatch_tool(tool_name, tool_args)
                    _send({
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
                            "isError": False,
                        },
                    })
                except Exception as exc:
                    _send({
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": f"Error: {exc}\n{traceback.format_exc()}"}],
                            "isError": True,
                        },
                    })
            elif req_id is not None:
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                })
        except Exception as exc:
            if req_id is not None:
                _send({
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32603, "message": str(exc)},
                })


if __name__ == "__main__":
    main()
