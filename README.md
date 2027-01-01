<div align="center">

<img src="assets/screen-studio.svg" alt="Screen Studio Logo" width="84" height="84" />

# Screen Studio

**A Quick Clip Recorder & Editor built for [Omarchy](https://omarchy.org) (Hyprland + PipeWire + Wayland)**

[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B.svg)](LICENSE)
[![Platform: Arch / Omarchy](https://img.shields.io/badge/Platform-Omarchy%20%2F%20Arch%20Linux-1793D1.svg)](#quick-install)
[![UI: Qt6 / QML](https://img.shields.io/badge/UI-PySide6%20%2F%20Qt6%20QML-41CD52.svg)](#features)
[![MCP Ready](https://img.shields.io/badge/AI-Built--in%20MCP%20Server-A855F7.svg)](#ai-collaboration-via-mcp)

Zero-wear RAM replay buffering, dynamic per-app PipeWire audio isolation, ±5ms auto-synced webcam sidecars, non-destructive jump cuts, local GPU TikTok captions, live Omarchy theme syncing, and a native Quickshell bar widget.

</div>

---

<p align="center">
  <img src="docs/screenshot-editor.jpg" alt="Screen Studio Editor" width="100%" />
</p>

## Why Screen Studio?

Most Linux screen-recording setups force you to choose between clunky raw scripts or opening a full NLE just to trim a 30-second highlight for Discord, TikTok, or YouTube Shorts. **Screen Studio** gives Omarchy users a flagship clipping experience (like NVIDIA ShadowPlay / SteelSeries Moments) paired with a fast, modular clip editor that stays out of your way.

---

## Features

### Capture Engine (Zero Disk Wear)
- **RAM-Backed Segmented Replay Ring**: Continuously buffers a configurable rolling window of hardware-encoded HEVC/H.264 60fps video in `/dev/shm` with zero SSD/HDD wear until you actually save a clip.
- **Flagship Clipping Actions**:
  - **Quick Clip (`60s`)** — Instant last-60-seconds save.
  - **Extended Clip (`5m`)** — Save up to 5 minutes when a great moment ran long.
  - **Retro + Continue Recording** — *"I wasn't recording, start now and include the past 2 minutes"* — seamlessly stitches lookback + live recording with zero glitches.
  - **Bookmarks** — Drop timestamped highlight markers on the timeline.
- **Dynamic Per-App PipeWire Audio Isolation**: Automatically discovers active PipeWire audio streams (`Discord`, `Music`, `Browser`, games, etc.) and records each application to its own synced track — with individual mute toggles and volume sliders inside Studio.
- **±5ms Auto-Synced Webcam Sidecars**: Captures a rolling RAM webcam ring alongside a lightweight mic reference track and runs FFT audio cross-correlation on clip save to lock webcam lip-sync to ±5ms automatically.
- **Clickable Desktop Notifications**: Left-click **Clip Saved** to jump straight into Studio on that clip; right-click to dismiss.

### Modular Clip Editor
- **Live Omarchy Theme Sync**: Dynamically reads `~/.local/state/omarchy/current/theme/colors.toml` via kernel `inotify` (zero polling) so Studio chrome matches your desktop theme live — while keeping your exported videos 100% independent of your desktop theme.
- **4-Mode Waveform Timeline**:
  - **Result** *(default)* — Spliced output waveform after trims & jump cuts.
  - **Trim** — Full clip with tactile trim handles.
  - **Cut** — Zoomed into the trimmed range to drop, slide, and resize non-destructive jump-cut blocks.
  - **Original** — Inspect and scrub the untouched raw clip.
- **Multi-Aspect Framing**: Switch between `9:16`, `16:9`, and `21:9`, zoom in or out (with `Fit H` / `Fit W`), toggle **Webcam-Only** mode, and snap cleanly with a square grid + center alignment guides.
- **Webcam Overlays & Auto Face Centering**: `Circle`, `Square`, `Rounded`, or `Top Split` layouts, `Fill H` / `Fill W`, plus live OpenCV **Auto-Center Face** tracking.
- **Animated Video Themes (Preview & Export)**: Built-in presets (`Minimal`, `Audio Reactive`, `Neon Sign`, `Wave`, `Prism Spin`, `Rainbow`, `Gold Pulse`, `Clean White`) with anti-aliased RGBA border rendering in both preview and MP4 export.
- **Local GPU TikTok Captions**: Word-level `faster-whisper` transcription across `Mic + Discord`, `Mic Only`, or `Discord Only`, with editable text, custom fonts, word-pop colors, and frame-accurate ASS burn-in across trims & jump cuts.
- **Fast NVENC MP4 Exports**: One-click presets for **High Quality (Full Res)**, **Discord (< 25 MB)**, and **Discord (< 10 MB)**.

### Omarchy Quickshell Bar Widget
<p align="center">
  <img src="docs/screenshot-widget.jpg" alt="Omarchy Quickshell Bar Widget" width="680" />
</p>

Color-coded status dot in your Omarchy bar with one-click controls for Replay Buffer, Manual Recording, Quick/Extended Clips, Retro+Continue, and launching Screen Studio.

---

## Quick Install

### One-Command Installer (Omarchy / Arch Linux)

```bash
curl -fsSL https://raw.githubusercontent.com/murples1999/screen-studio/main/install.sh | bash
```

Or clone and run locally:

```bash
git clone https://github.com/murples1999/screen-studio.git
cd screen-studio
./install.sh
```

The installer will:
1. Install Arch/Omarchy system dependencies (`pyside6`, `qt6-multimedia`, `ffmpeg`, `gpu-screen-recorder`, `pipewire`, `libnotify`, `noise-suppression-for-voice`).
2. Create an isolated `.venv` (inheriting system Qt6/PySide6) and install Python dependencies from [`requirements.txt`](requirements.txt).
3. Install executables (`screen-studio`, `screen-studio-cli`, `screen-studio-mcp`, and background daemons) into `~/.local/bin/`.
4. Install the `.desktop` launcher, SVG icon, **Omarchy Quickshell bar widget**, and systemd user services.
5. Generate an initial `~/.config/screen-studio/settings.json` using your detected Hyprland monitor and default PipeWire microphone (never overwriting an existing config).

---

## Dependencies

### System Packages (Arch / Omarchy)
| Package | Purpose |
| :--- | :--- |
| `gpu-screen-recorder` *(AUR)* | Hardware-accelerated Wayland screen capture |
| `ffmpeg` | Segmenting, lossless concat, audio mixing, NVENC MP4 export |
| `pyside6`, `qt6-multimedia`, `qt6-multimedia-ffmpeg` | Native Qt6/QML desktop UI & playback |
| `pipewire`, `pipewire-pulse` | Per-app audio stream capture & virtual mic routing |
| `libnotify` | Clickable desktop notifications |
| `noise-suppression-for-voice` *(optional)* | RNNoise VAD silence gate LADSPA plugin |
| `deepfilternet-ladspa` *(optional, AUR)* | Neural spectral noise suppression for keyboard/background noise |
| `v4l2loopback-dkms` *(optional)* | Share one physical webcam simultaneously with Discord + Recorder |

### Python Packages ([`requirements.txt`](requirements.txt))
- `faster-whisper>=1.1.0` — Local GPU/CPU speech-to-text with word timestamps
- `opencv-python-headless>=4.10.0,<5.0.0` — Face tracking for Auto-Center Face
- `numpy>=1.26.0` — Audio waveform envelope & ±5ms FFT webcam lip-sync

---

## Post-Install System Setup

### 1. Hyprland Keybindings (Omarchy `bindings.lua`)

Add your clipping hotkeys to `~/.config/hypr/bindings.lua` and reload Hyprland:

```lua
-- Screen Studio capture controls
o.rebind("SUPER + Home", "Screen Studio: manual recording", "~/.local/bin/screen-studio-cli record-toggle")
o.bind("SUPER + End", "Screen Studio: replay buffer on/off", "~/.local/bin/screen-studio-cli replay-toggle")
o.bind("SUPER + Prior", "Screen Studio: retro + continue recording", "~/.local/bin/screen-studio-cli clip-toggle")
o.bind("SUPER + Next", "Screen Studio: quick clip (last 60s)", "~/.local/bin/screen-studio-cli clip-quick")
o.bind("SUPER + SHIFT + Next", "Screen Studio: extended clip (last 5m)", "~/.local/bin/screen-studio-cli clip-extended")
o.bind("SUPER + Insert", "Screen Studio: drop bookmark", "~/.local/bin/screen-studio-cli bookmark")
o.bind("SUPER + ALT + F10", "Screen Studio: capture status", "~/.local/bin/screen-studio-cli status-notify")
o.bind("SUPER + ALT + F12", "Screen Studio: stop all capture", "~/.local/bin/screen-studio-cli stop")
```

### 2. Enable the Omarchy Quickshell Bar Widget

Add `screen-studio.recording` to your Omarchy bar plugin list and reload the shell:

```bash
omarchy-restart-shell
```

### 3. Optional: Studio-Grade Mic Filtering (DeepFilterNet + RNNoise)

To eliminate keyboard clicks, desk thumps, and background noise for both recordings **and** Discord:

1. Install `noise-suppression-for-voice` and `deepfilternet-ladspa` (from AUR).
2. Find your physical microphone's PipeWire node name:
   ```bash
   pactl list short sources
   ```
3. Copy [`assets/pipewire/recording-mic.conf.template`](assets/pipewire/recording-mic.conf.template) to `~/.config/screen-studio/recording-mic.conf`, replace `__TARGET_MIC_NODE__` with your mic node name, and enable the service:
   ```bash
   systemctl --user enable --now screen-studio-mic.service
   ```
4. Set `"microphone": "screen_studio_mic"` in `~/.config/screen-studio/settings.json` (and optionally set it as your system default mic via `pactl set-default-source screen_studio_mic`).

### 4. Optional: Shared Webcam (Use Webcam in Discord + Recorder Simultaneously)

Linux V4L2 normally allows only one app to read `/dev/video0` at a time. To use your webcam in Discord while Screen Studio's background webcam ring is active:

1. Install `v4l2loopback-dkms` and create two virtual cameras (`/dev/video10` for Discord, `/dev/video11` for Recorder):
   ```bash
   sudo tee /etc/modprobe.d/v4l2loopback.conf <<'EOF'
   options v4l2loopback devices=2 video_nr=10,11 card_label="ScreenStudio-Discord,ScreenStudio-Recorder" exclusive_caps=1,1
   EOF
   sudo tee /etc/modules-load.d/v4l2loopback.conf <<< "v4l2loopback"
   sudo modprobe v4l2loopback
   ```
2. Find your stable webcam path under `/dev/v4l/by-id/` and set it in `~/.config/screen-studio/settings.json`:
   ```json
   "webcam": {
     "enabled": true,
     "device": "/dev/v4l/by-id/usb-YOUR_WEBCAM-video-index0",
     "sharing_enabled": true,
     "recording_device": "/dev/video11",
     "discord_device": "/dev/video10",
     "standby_fps": 1
   }
   ```
3. Enable the low-CPU camera broker:
   ```bash
   systemctl --user enable --now screen-studio-camera-broker.service screen-studio-webcam.service
   ```

---

## AI Collaboration via MCP

Screen Studio ships a zero-dependency **Model Context Protocol (MCP)** stdio server (`~/.local/bin/screen-studio-mcp`) that reads and edits the exact same non-destructive `.project.json` sidecars as the GUI. Studio watches project files via `inotify` and live-reloads any edits an AI makes.

Add to your MCP client config:

```json
{
  "mcpServers": {
    "screen-studio": {
      "command": "/home/YOUR_USER/.local/bin/screen-studio-mcp"
    }
  }
}
```

Available MCP tools: `list_clips`, `get_clip_project`, `update_clip_project`, `generate_captions`, `edit_caption_segment`, `export_clip`, `trigger_capture`, `get_capture_status`, `delete_clip`.

---

## Project Structure

```text
screen-studio/
├── install.sh                       # One-command installer for Omarchy / Arch Linux
├── requirements.txt                 # Python dependencies
├── pyproject.toml                   # Package metadata & entry points
├── screen_studio/
│   ├── ring_daemon.py               # RAM-backed HEVC replay ring & clip saver
│   ├── audio_ring_daemon.py         # Dynamic per-app PipeWire audio ring
│   ├── webcam_daemon.py             # RAM webcam ring + FFT audio lip-sync
│   ├── camera_broker.py             # Low-CPU 1fps standby v4l2loopback broker
│   ├── captions.py                  # Local GPU/CPU faster-whisper + ASS generator
│   ├── border_render.py             # Anti-aliased RGBA static & animated cam borders
│   ├── face_track.py                # OpenCV smoothed face tracker
│   ├── exporter.py                  # NVENC MP4 renderer (trims, jump cuts, overlays)
│   ├── mcp_server.py                # Built-in stdio MCP server
│   ├── library.py / storage.py / config.py / theme.py / cli.py
│   └── ui/
│       ├── Main.qml                 # Native Qt6/QML Bento Studio interface
│       ├── controller.py            # Qt/Python bridge + kernel inotify watchers
│       └── app.py                   # Application entry point
└── assets/
    ├── quickshell-plugin/           # Omarchy Quickshell bar widget
    ├── systemd/                     # User systemd service units
    ├── pipewire/                    # DeepFilterNet + RNNoise virtual mic template
    ├── screen-studio.svg            # Theme-agnostic application icon
    └── screen-studio.desktop        # Desktop launcher entry
```

---

## License

MIT — see [LICENSE](LICENSE).
