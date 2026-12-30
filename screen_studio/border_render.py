"""Render crisp anti-aliased static & animated RGBA webcam borders for FFmpeg MP4 export."""
from __future__ import annotations

import math
import pathlib
import subprocess
import wave
from typing import Any

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QConicalGradient, QImage, QPainter, QPainterPath, QPen

from .logging_util import get_logger

log = get_logger("border_render")


def _compute_audio_envelope_30fps(
    audio_path: pathlib.Path | None,
    duration: float,
    out_dir: pathlib.Path,
    trim_start: float = 0.0,
    fps: int = 30,
) -> list[float]:
    n_frames = max(1, int(math.ceil(duration * fps)))
    if not audio_path or not audio_path.is_file():
        return [0.0] * n_frames
    try:
        tmp_wav = out_dir / "border_env.wav"
        trim_end = trim_start + duration
        res = subprocess.run(
            [
                "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
                "-i", str(audio_path),
                "-af", f"atrim=start={trim_start:.3f}:end={trim_end:.3f},asetpts=PTS-STARTPTS",
                "-ac", "1", "-ar", "8000", "-c:a", "pcm_s16le", str(tmp_wav),
            ],
            capture_output=True, text=True, timeout=30,
        )
        if res.returncode != 0 or not tmp_wav.exists():
            return [0.0] * n_frames
        with wave.open(str(tmp_wav), "rb") as wf:
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        tmp_wav.unlink(missing_ok=True)
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        step = max(1, int(sr / fps))
        n_bins = len(samples) // step
        if n_bins <= 0:
            return [0.0] * n_frames
        bins = samples[: n_bins * step].reshape(n_bins, step)
        rms = np.sqrt(np.mean(bins * bins, axis=1))
        p95 = float(np.percentile(rms, 95))
        scale = max(0.03, p95)
        norm = np.clip(rms / scale, 0.0, 1.0)
        # Apply the same silky attack/release smoothing as QML preview
        out: list[float] = []
        smooth = 0.0
        for i in range(n_frames):
            target = float(norm[min(i, len(norm) - 1)])
            alpha = 0.35 if target > smooth else 0.14
            smooth += (target - smooth) * alpha
            out.append(smooth)
        return out
    except Exception as exc:
        log.warning("Export audio envelope failed: %s", exc)
        return [0.0] * n_frames


def _shape_path(pad: float, bw: float, bh: float, is_circle: bool, rad: float, expand: float) -> QPainterPath:
    path = QPainterPath()
    if is_circle:
        r = rad + expand
        cx, cy = pad + bw / 2.0, pad + bh / 2.0
        path.addEllipse(QPointF(cx, cy), r, r)
    else:
        r = max(0.0, rad + expand)
        rect = QRectF(pad - expand, pad - expand, bw + expand * 2.0, bh + expand * 2.0)
        if r > 0.5:
            path.addRoundedRect(rect, r, r)
        else:
            path.addRect(rect)
    return path


def _paint_border_frame(
    img: QImage,
    mode: str,
    color_hex: str,
    is_circle: bool,
    corner_frac: float,
    pad: int,
    bw: int,
    bh: int,
    phase: float,
    audio_lvl: float,
    scale_mult: float,
) -> None:
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    cx, cy = pad + bw / 2.0, pad + bh / 2.0
    rad = (bw / 2.0) if is_circle else (min(bw, bh) * corner_frac)
    base_col = QColor(color_hex)

    def stroke(path: QPainterPath, color: QColor | QConicalGradient, width: float, alpha: float = 1.0) -> None:
        p.save()
        p.setOpacity(max(0.0, min(1.0, alpha)))
        pen = QPen()
        if isinstance(color, QConicalGradient):
            pen.setBrush(color)
        else:
            pen.setColor(color)
        pen.setWidthF(max(1.0, width * scale_mult))
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.restore()

    if mode == "solid":
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 0), base_col, 2.8, 1.0)

    elif mode == "pulse":
        t = 0.5 + 0.5 * math.sin(phase * 0.75)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, (1.5 + t * 3.5) * scale_mult), base_col, 5.2, 0.22 + 0.36 * t)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 0), base_col, 2.6, 1.0)

    elif mode == "neon":
        flick = 0.92 + 0.08 * math.sin(phase * 1.1) * math.cos(phase * 2.3)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 3.0 * scale_mult), base_col, 10.0, 0.24 * flick)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 1.0 * scale_mult), base_col, 5.0, 0.58 * flick)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 0), QColor("#FFFFFF"), 1.9, 0.96 * flick)

    elif mode == "wave":
        steps = 96
        for layer in (0, 1):
            path = QPainterPath()
            for s in range(steps + 1):
                a = (s / steps) * math.pi * 2.0
                amp = (4.8 if layer == 0 else 2.8) * (0.65 + 0.35 * math.sin(phase * 0.7 + layer)) * scale_mult
                wv = math.sin(a * 7.0 + phase * (0.95 if layer == 0 else -0.75)) * amp + math.cos(a * 4.0 - phase * 0.55) * (amp * 0.45)
                if is_circle:
                    px = cx + math.cos(a) * (rad + 2.0 * scale_mult + wv)
                    py = cy + math.sin(a) * (rad + 2.0 * scale_mult + wv)
                else:
                    ca, sa = math.cos(a), math.sin(a)
                    px = cx + (bw / 2.0 + 2.0 * scale_mult + wv) * math.copysign(abs(ca) ** 0.35, ca)
                    py = cy + (bh / 2.0 + 2.0 * scale_mult + wv) * math.copysign(abs(sa) ** 0.35, sa)
                if s == 0:
                    path.moveTo(px, py)
                else:
                    path.lineTo(px, py)
            path.closeSubpath()
            stroke(path, base_col, 4.2 if layer == 0 else 2.1, 0.40 if layer == 0 else 0.92)

    elif mode == "audio":
        lvl = max(0.0, min(1.0, audio_lvl))
        stroke(_shape_path(pad, bw, bh, is_circle, rad, (1.5 + lvl * 7.0) * scale_mult), base_col, 3.0 + lvl * 6.5, 0.14 + 0.48 * lvl)
        if lvl > 0.03:
            steps = 96
            path = QPainterPath()
            for k in range(steps + 1):
                ang = (k / steps) * math.pi * 2.0
                wv = (math.sin(ang * 9.0 + phase * 1.4) * 0.65 + math.cos(ang * 5.0 - phase * 0.9) * 0.35) * (lvl * 6.5 * scale_mult)
                if is_circle:
                    rx = cx + math.cos(ang) * (rad + (1.5 + lvl * 3.0) * scale_mult + wv)
                    ry = cy + math.sin(ang) * (rad + (1.5 + lvl * 3.0) * scale_mult + wv)
                else:
                    c2, s2 = math.cos(ang), math.sin(ang)
                    rx = cx + (bw / 2.0 + (1.5 + lvl * 3.0) * scale_mult + wv) * math.copysign(abs(c2) ** 0.35, c2)
                    ry = cy + (bh / 2.0 + (1.5 + lvl * 3.0) * scale_mult + wv) * math.copysign(abs(s2) ** 0.35, s2)
                if k == 0:
                    path.moveTo(rx, ry)
                else:
                    path.lineTo(rx, ry)
            path.closeSubpath()
            stroke(path, base_col, 2.0 + lvl * 2.0, 0.35 + 0.60 * lvl)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 0), QColor("#FFFFFF") if lvl > 0.65 else base_col, 2.2 + lvl * 1.0, 0.85 + 0.15 * lvl)

    elif mode in ("spin", "rainbow"):
        # QConicalGradient takes degrees (0..360)
        deg = (math.degrees(phase * 0.55)) % 360.0
        grad = QConicalGradient(cx, cy, -deg)
        if mode == "rainbow":
            grad.setColorAt(0.0, QColor("#FF2E93"))
            grad.setColorAt(0.2, QColor("#FFE600"))
            grad.setColorAt(0.4, QColor("#4ADE80"))
            grad.setColorAt(0.6, QColor("#22D3EE"))
            grad.setColorAt(0.8, QColor("#A855F7"))
            grad.setColorAt(1.0, QColor("#FF2E93"))
        else:
            grad.setColorAt(0.0, base_col)
            grad.setColorAt(0.35, QColor("#FFFFFF"))
            grad.setColorAt(0.65, base_col)
            grad.setColorAt(1.0, QColor(0, 0, 0, 34))
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 2.0 * scale_mult), grad, 7.0, 0.36)
        stroke(_shape_path(pad, bw, bh, is_circle, rad, 0), grad, 3.0, 1.0)

    p.end()


def render_webcam_border_asset(
    wc_cfg: dict[str, Any],
    wc_w: int,
    wc_h: int,
    duration: float,
    out_dir: pathlib.Path,
    audio_path: pathlib.Path | None = None,
    trim_start: float = 0.0,
) -> tuple[pathlib.Path, int, bool] | None:
    """Render static PNG (solid) or 30fps RGBA MKV (animated) border overlay for FFmpeg export."""
    mode = str(wc_cfg.get("border_mode") or "none")
    if mode == "none":
        return None
    color_hex = str(wc_cfg.get("border_color") or "#FFFFFF")
    shape = str(wc_cfg.get("shape") or "circle")
    is_circle = shape == "circle"
    corner_frac = 0.0 if shape == "square" else float(wc_cfg.get("corner_radius", 0.16))

    # Scale border thickness proportionally to export webcam size vs ~220px preview size
    scale_mult = max(1.0, min(3.5, wc_w / 220.0))
    pad = int(round(16 * scale_mult))
    # Keep even dimensions for FFmpeg
    total_w = ((wc_w + pad * 2) + 1) // 2 * 2
    total_h = ((wc_h + pad * 2) + 1) // 2 * 2

    img = QImage(total_w, total_h, QImage.Format.Format_RGBA8888)

    if mode == "solid":
        out_png = out_dir / "webcam_border.png"
        _paint_border_frame(img, mode, color_hex, is_circle, corner_frac, pad, wc_w, wc_h, 0.0, 0.0, scale_mult)
        img.save(str(out_png), "PNG")
        return (out_png, pad, True)

    fps = 30
    n_frames = max(1, int(math.ceil(duration * fps)))
    env = _compute_audio_envelope_30fps(audio_path, duration, out_dir, trim_start=trim_start, fps=fps) if mode == "audio" else []

    out_mkv = out_dir / "webcam_border.mkv"
    cmd = [
        "/usr/bin/ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{total_w}x{total_h}", "-r", str(fps),
        "-i", "pipe:0",
        "-c:v", "utvideo", "-pix_fmt", "rgba",
        str(out_mkv),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    # Match Main.qml's 60fps (+0.011/frame) -> 30fps (+0.022/frame)
    phase_step = 0.022
    try:
        for i in range(n_frames):
            phase = (i * phase_step) % (math.pi * 200.0)
            lvl = env[i] if i < len(env) else 0.0
            _paint_border_frame(img, mode, color_hex, is_circle, corner_frac, pad, wc_w, wc_h, phase, lvl, scale_mult)
            ptr = img.constBits()
            proc.stdin.write(bytes(ptr))
    finally:
        proc.stdin.close()
    _, err = proc.communicate(timeout=120)
    if proc.returncode != 0 or not out_mkv.exists():
        log.error("Border video render failed: %s", err.decode(errors="ignore")[-400:])
        return None
    return (out_mkv, pad, False)
