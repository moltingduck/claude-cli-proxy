#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="claude-cli-proxy"
USER_SYSTEMD_DIR="$HOME/.config/systemd/user"

echo "=== Claude CLI Proxy Uninstaller ==="
echo ""

echo "[1/3] Stopping service..."
systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true

echo "[2/3] Disabling service..."
systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true

echo "[3/3] Removing service file..."
rm -f "$USER_SYSTEMD_DIR/$SERVICE_NAME.service"
systemctl --user daemon-reload

echo ""
echo "=== Done! Service removed. ==="
