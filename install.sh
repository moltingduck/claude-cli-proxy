#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
SERVICE_NAME="claude-cli-proxy"
SERVICE_FILE="$PROJECT_DIR/$SERVICE_NAME.service"
USER_SYSTEMD_DIR="$HOME/.config/systemd/user"

echo "=== Claude CLI Proxy Installer ==="
echo ""

# Check prerequisites
missing=()
command -v uv  >/dev/null 2>&1 || missing+=("uv")
command -v claude >/dev/null 2>&1 || missing+=("claude")

if [ ${#missing[@]} -gt 0 ]; then
    echo "ERROR: Missing required tools: ${missing[*]}"
    echo "Install them before running this script."
    exit 1
fi

echo "[1/4] Installing dependencies..."
cd "$PROJECT_DIR"
uv sync

echo "[2/4] Installing systemd user service..."
mkdir -p "$USER_SYSTEMD_DIR"
cp "$SERVICE_FILE" "$USER_SYSTEMD_DIR/"

echo "[3/4] Reloading systemd and enabling service..."
systemctl --user daemon-reload
systemctl --user enable "$SERVICE_NAME"

echo "[4/4] Starting service..."
systemctl --user start "$SERVICE_NAME"

echo ""
echo "=== Done! ==="
echo ""
systemctl --user status "$SERVICE_NAME" --no-pager || true
echo ""
echo "Usage:"
echo "  systemctl --user status $SERVICE_NAME    # check status"
echo "  systemctl --user restart $SERVICE_NAME   # restart"
echo "  systemctl --user stop $SERVICE_NAME      # stop"
echo "  journalctl --user -u $SERVICE_NAME -f    # follow logs"
echo ""
echo "Test:"
echo "  curl http://localhost:8082/v1/models"
