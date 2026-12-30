"""Live Omarchy theme loader (reads ~/.local/state/omarchy/current/theme/colors.toml)."""
from __future__ import annotations

import pathlib
import subprocess
import tomllib
from typing import Any

THEME_STATE_DIR = pathlib.Path.home() / ".local/state/omarchy/current"
COLORS_CANDIDATES = [
    THEME_STATE_DIR / "theme/colors.toml",
    pathlib.Path.home() / ".config/omarchy/current/theme/colors.toml",
]


def _fc_family(pattern: str, fallback: str) -> str:
    try:
        res = subprocess.run(
            ["/usr/bin/fc-match", "-f", "%{family[0]}", pattern],
            capture_output=True,
            text=True,
            timeout=2,
        )
        val = res.stdout.strip()
        if res.returncode == 0 and val:
            return val
    except OSError:
        pass
    return fallback


def list_caption_fonts() -> list[str]:
    """Return curated bold fonts installed on the system for TikTok subtitles."""
    preferred = [
        "DejaVu Sans",
        "Liberation Sans",
        "Noto Sans",
        "Adwaita Sans",
        "Nimbus Sans",
        "Nimbus Sans Narrow",
        "DejaVu Sans Condensed",
        "JetBrainsMono NF",
        "Maple Mono Normal NF",
    ]
    try:
        res = subprocess.run(
            ["/usr/bin/fc-list", ":style=Bold", "family"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        installed = {line.split(",")[0].strip() for line in res.stdout.splitlines() if line.strip()}
        found = [f for f in preferred if f in installed]
        if found:
            return found
    except OSError:
        pass
    return ["DejaVu Sans", "Liberation Sans", "Noto Sans"]


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    h = color.strip().lstrip("#")
    if len(h) != 6:
        return (16, 16, 20)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02X}{max(0, min(255, g)):02X}{max(0, min(255, b)):02X}"


def _blend(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex(
        int(round(r1 + (r2 - r1) * t)),
        int(round(g1 + (g2 - g1) * t)),
        int(round(b1 + (b2 - b1) * t)),
    )


def _contrast_text(bg_hex: str) -> str:
    r, g, b = _hex_to_rgb(bg_hex)
    # Relative luminance approximation
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    return "#000000" if lum > 0.58 else "#FFFFFF"


def _rgba_hex(color: str, alpha_0_to_1: float) -> str:
    a = max(0, min(255, int(round(alpha_0_to_1 * 255))))
    h = color.strip().lstrip("#")
    if len(h) != 6:
        h = "FFFFFF"
    return f"#{a:02X}{h.upper()}"


def theme_fingerprint() -> str:
    gen = THEME_STATE_DIR / "theme.generation"
    if gen.exists():
        try:
            return gen.read_text().strip()
        except OSError:
            pass
    for p in COLORS_CANDIDATES:
        if p.exists():
            try:
                return str(p.stat().st_mtime_ns)
            except OSError:
                pass
    return "default"


def load_omarchy_theme() -> dict[str, Any]:
    raw: dict[str, Any] = {}
    for path in COLORS_CANDIDATES:
        if path.exists():
            try:
                raw = tomllib.loads(path.read_text())
                break
            except Exception:
                pass

    name_file = THEME_STATE_DIR / "theme.name"
    theme_name = name_file.read_text().strip() if name_file.exists() else "default"

    mode = str(raw.get("mode", "dark"))
    bg = str(raw.get("background", "#0E1014"))
    dark_bg = str(raw.get("dark_background", _blend(bg, "#FFFFFF" if mode == "dark" else "#000000", 0.04)))
    light_bg = str(raw.get("lighter_background", _blend(bg, "#FFFFFF" if mode == "dark" else "#000000", 0.10)))
    fg = str(raw.get("foreground", "#FFFFFF"))
    muted = str(raw.get("muted", _blend(fg, bg, 0.42)))
    accent = str(raw.get("accent", "#5B9CF6"))
    danger = str(raw.get("red", "#EF5350"))
    warn = str(raw.get("yellow", "#F6B93B"))
    success = str(raw.get("green", "#4CAF50"))

    card_hover = _blend(light_bg, fg, 0.08)
    border_subtle = _blend(light_bg, fg, 0.16)
    border_strong = _blend(light_bg, fg, 0.30)

    return {
        "name": theme_name,
        "mode": mode,
        "fontFamily": _fc_family("sans-serif", "Liberation Sans"),
        "monoFontFamily": _fc_family("monospace", "Maple Mono Normal NF"),
        "bgBase": bg,
        "bgPanel": dark_bg,
        "bgCard": light_bg,
        "bgCardHover": card_hover,
        "borderSubtle": border_subtle,
        "borderStrong": border_strong,
        "accent": accent,
        "accentText": _contrast_text(accent),
        "accentSoft": _rgba_hex(accent, 0.18),
        "accentHover": _blend(accent, fg, 0.15),
        "textPrimary": fg,
        "textMuted": muted,
        "danger": danger,
        "dangerText": _contrast_text(danger),
        "dangerSoft": _rgba_hex(danger, 0.20),
        "warn": warn,
        "success": success,
        "successSoft": _rgba_hex(success, 0.18),
    }
