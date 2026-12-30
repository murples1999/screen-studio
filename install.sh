#!/usr/bin/env bash
# Screen Studio — One-Command Installer for Omarchy / Arch Linux (Hyprland + PipeWire)
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/murples1999/screen-studio/main/install.sh | bash
#   OR from a cloned repo: ./install.sh
set -euo pipefail

REPO_URL="https://github.com/murples1999/screen-studio.git"
DEFAULT_INSTALL_DIR="${HOME}/.local/share/screen-studio"
BIN_DIR="${HOME}/.local/bin"
CONFIG_DIR="${HOME}/.config/screen-studio"
SYSTEMD_DIR="${HOME}/.config/systemd/user"
ICON_DIR="${HOME}/.local/share/icons"
APP_DIR="${HOME}/.local/share/applications"
PLUGIN_DIR="${HOME}/.config/omarchy/plugins/screen-studio.recording"

echo "╔══════════════════════════════════════════════════════════╗"
echo "║      Screen Studio — Quick Clip Recorder & Editor        ║"
echo "║                   Built for Omarchy                      ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# 1. Locate or clone repository
if [[ -f "./pyproject.toml" && -d "./screen_studio" ]]; then
    INSTALL_DIR="$(pwd)"
    echo "→ Installing from local checkout: ${INSTALL_DIR}"
else
    INSTALL_DIR="${DEFAULT_INSTALL_DIR}"
    if [[ -d "${INSTALL_DIR}/.git" ]]; then
        echo "→ Updating existing checkout in ${INSTALL_DIR}..."
        git -C "${INSTALL_DIR}" pull --ff-only
    else
        echo "→ Cloning Screen Studio into ${INSTALL_DIR}..."
        mkdir -p "$(dirname "${INSTALL_DIR}")"
        git clone "${REPO_URL}" "${INSTALL_DIR}"
    fi
fi

# 2. Install Arch/Omarchy system packages
if command -v pacman >/dev/null 2>&1; then
    echo "→ Installing system dependencies via pacman (sudo may prompt)..."
    sudo pacman -S --needed --noconfirm \
        python python-pip pyside6 qt6-multimedia qt6-multimedia-ffmpeg \
        ffmpeg pipewire pipewire-pulse libnotify noise-suppression-for-voice || true

    if ! command -v gpu-screen-recorder >/dev/null 2>&1; then
        if command -v yay >/dev/null 2>&1; then
            echo "→ Installing gpu-screen-recorder via yay..."
            yay -S --needed --noconfirm gpu-screen-recorder || true
        elif command -v paru >/dev/null 2>&1; then
            echo "→ Installing gpu-screen-recorder via paru..."
            paru -S --needed --noconfirm gpu-screen-recorder || true
        else
            echo "⚠ Please install 'gpu-screen-recorder' from the AUR for hardware-accelerated replay buffering."
        fi
    fi
fi

# 3. Create Python venv inheriting system PySide6 / Qt6
echo "→ Setting up Python virtual environment (.venv)..."
if [[ ! -d "${INSTALL_DIR}/.venv" ]]; then
    python3 -m venv --system-site-packages "${INSTALL_DIR}/.venv"
fi
"${INSTALL_DIR}/.venv/bin/pip" install --quiet --upgrade pip
"${INSTALL_DIR}/.venv/bin/pip" install --quiet -r "${INSTALL_DIR}/requirements.txt"

# 4. Install CLI & App wrappers into ~/.local/bin
echo "→ Installing executables in ${BIN_DIR}..."
mkdir -p "${BIN_DIR}"

cat > "${BIN_DIR}/screen-studio" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec "${INSTALL_DIR}/.venv/bin/python3" -m screen_studio.ui.app "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-mcp" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec "${INSTALL_DIR}/.venv/bin/python3" -m screen_studio.mcp_server "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-cli" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m screen_studio.cli "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-daemon" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m screen_studio.ring_daemon "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-webcam" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec "${INSTALL_DIR}/.venv/bin/python3" -m screen_studio.webcam_daemon "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-audio-ring" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m screen_studio.audio_ring_daemon "\$@"
EOF

cat > "${BIN_DIR}/screen-studio-camera-broker" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="${INSTALL_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec /usr/bin/python3 -m screen_studio.camera_broker "\$@"
EOF

chmod +x \
    "${BIN_DIR}/screen-studio" \
    "${BIN_DIR}/screen-studio-mcp" \
    "${BIN_DIR}/screen-studio-cli" \
    "${BIN_DIR}/screen-studio-daemon" \
    "${BIN_DIR}/screen-studio-webcam" \
    "${BIN_DIR}/screen-studio-audio-ring" \
    "${BIN_DIR}/screen-studio-camera-broker"

# 5. Install Icon & Desktop Entry
echo "→ Installing desktop launcher and SVG icon..."
mkdir -p "${ICON_DIR}" "${APP_DIR}"
cp "${INSTALL_DIR}/assets/screen-studio.svg" "${ICON_DIR}/screen-studio.svg"
cp "${INSTALL_DIR}/assets/screen-studio.desktop" "${APP_DIR}/screen-studio.desktop"

# 6. Install Omarchy Quickshell Bar Widget
if [[ -d "${HOME}/.config/omarchy" ]]; then
    echo "→ Installing Omarchy Quickshell bar widget..."
    mkdir -p "${PLUGIN_DIR}/i18n"
    cp "${INSTALL_DIR}/assets/quickshell-plugin/BarWidget.qml" "${PLUGIN_DIR}/"
    cp "${INSTALL_DIR}/assets/quickshell-plugin/status.py" "${PLUGIN_DIR}/"
    cp "${INSTALL_DIR}/assets/quickshell-plugin/manifest.json" "${PLUGIN_DIR}/"
    cp "${INSTALL_DIR}/assets/quickshell-plugin/i18n/en.json" "${PLUGIN_DIR}/i18n/"
fi

# 7. Create default settings.json if missing (never overwrites existing config)
mkdir -p "${CONFIG_DIR}"
if [[ ! -f "${CONFIG_DIR}/settings.json" ]]; then
    echo "→ Generating initial ${CONFIG_DIR}/settings.json..."
    DEFAULT_MIC="$(pactl get-default-source 2>/dev/null || echo 'default')"
    DEFAULT_MON="$(hyprctl monitors -j 2>/dev/null | python3 -c 'import sys,json; ms=[m for m in json.load(sys.stdin) if not m.get("disabled")]; print(ms[0]["name"] if ms else "")' 2>/dev/null || echo '')"
    HAS_WEBCAM="false"
    [[ -e /dev/video0 ]] && HAS_WEBCAM="true"
    cat > "${CONFIG_DIR}/settings.json" <<EOF
{
  "capture_enabled": true,
  "disk_uuid": "",
  "recordings_root": "${HOME}/Videos/ScreenStudio",
  "monitor": "${DEFAULT_MON}",
  "microphone": "${DEFAULT_MIC}",
  "fps": 60,
  "codec": "hevc",
  "segment_seconds": 2,
  "replay_seconds": 600,
  "quick_clip_seconds": 60,
  "extended_clip_seconds": 300,
  "retro_lookback_seconds": 120,
  "minimum_free_gib": 10,
  "auto_replay_on_login": true,
  "webcam": {
    "enabled": ${HAS_WEBCAM},
    "device": "/dev/video0",
    "size": "1920x1080",
    "fps": 30,
    "segment_seconds": 2,
    "sharing_enabled": false
  }
}
EOF
fi

# 8. Install & enable systemd user services
echo "→ Installing systemd user services..."
mkdir -p "${SYSTEMD_DIR}"
cp "${INSTALL_DIR}/assets/systemd/"*.service "${SYSTEMD_DIR}/"
systemctl --user daemon-reload
systemctl --user enable --now screen-studio-replay.service screen-studio-audio-ring.service || true

if [[ -e /dev/video0 ]]; then
    systemctl --user enable --now screen-studio-webcam.service || true
fi

# Optional: set up DeepFilterNet + RNNoise virtual mic if both LADSPA plugins exist
if [[ -f /usr/lib/ladspa/libdeep_filter_ladspa.so && -f /usr/lib/ladspa/librnnoise_ladspa.so && ! -f "${CONFIG_DIR}/recording-mic.conf" ]]; then
    RAW_MIC="$(pactl get-default-source 2>/dev/null || true)"
    if [[ -n "${RAW_MIC}" && "${RAW_MIC}" != "screen_studio_mic" ]]; then
        echo "→ Configuring DeepFilterNet + RNNoise virtual mic for ${RAW_MIC}..."
        sed "s|__TARGET_MIC_NODE__|${RAW_MIC}|g" \
            "${INSTALL_DIR}/assets/pipewire/recording-mic.conf.template" \
            > "${CONFIG_DIR}/recording-mic.conf"
        systemctl --user enable --now screen-studio-mic.service || true
    fi
fi

echo ""
echo "✅ Screen Studio installed successfully!"
echo ""
echo "Next steps:"
echo "  1. Ensure ~/.local/bin is in your PATH and launch: screen-studio"
echo "  2. Add Hyprland hotkeys (see README.md for the exact bindings snippet)"
echo "  3. Enable the 'Screen Studio' widget in your Omarchy bar & run: omarchy-restart-shell"
echo ""
