#!/usr/bin/env bash
# Operational helper script for STARCOMP Rajawali Laporan Performa Teknisi
set -e

SERVICE_NAME="laporan-teknisi.service"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_urls() {
    echo ""
    echo "============================================================"
    echo "  STARCOMP Rajawali Laporan Performa Teknisi - Access URLs"
    echo "============================================================"
    echo "  Localhost      : http://127.0.0.1:5000"
    LOCAL_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
    [ -n "$LOCAL_IP" ] && echo "  LAN Network    : http://${LOCAL_IP}:5000"

    if command -v tailscale >/dev/null 2>&1; then
        TS_IP=$(tailscale ip -4 2>/dev/null || true)
        [ -n "$TS_IP" ] && echo "  Tailscale IP   : http://${TS_IP}:5000"
        
        TS_DNS=$(tailscale status --json 2>/dev/null | grep -m 1 '"DNSName":' | cut -d'"' -f4 | sed 's/\.$//' || true)
        if [ -n "$TS_DNS" ]; then
            echo "  Tailscale DNS  : http://${TS_DNS}:5000"
            echo "  Tailscale Funnel: https://${TS_DNS}"
        fi
    fi
    echo "============================================================"
}

case "$1" in
    start)
        echo "Starting $SERVICE_NAME..."
        systemctl --user start "$SERVICE_NAME"
        systemctl --user status "$SERVICE_NAME" --no-pager
        show_urls
        ;;
    stop)
        echo "Stopping $SERVICE_NAME..."
        systemctl --user stop "$SERVICE_NAME"
        ;;
    restart)
        echo "Restarting $SERVICE_NAME..."
        systemctl --user restart "$SERVICE_NAME"
        systemctl --user status "$SERVICE_NAME" --no-pager
        show_urls
        ;;
    status)
        systemctl --user status "$SERVICE_NAME" --no-pager
        show_urls
        ;;
    urls)
        show_urls
        ;;
    logs)
        mkdir -p "$SCRIPT_DIR/logs"
        touch "$SCRIPT_DIR/logs/server.log"
        tail -n 50 -f "$SCRIPT_DIR/logs/server.log"
        ;;
    verify)
        python3 "$SCRIPT_DIR/verify_service.py"
        ;;
    install)
        echo "Installing $SERVICE_NAME to user systemd..."
        mkdir -p "$HOME/.config/systemd/user"
        PYTHON_BIN="$(which python3 || echo /usr/bin/python3)"
        sed -e "s|WorkingDirectory=.*|WorkingDirectory=$SCRIPT_DIR|" \
            -e "s|ExecStart=.*|ExecStart=$PYTHON_BIN $SCRIPT_DIR/app.py|" \
            "$SCRIPT_DIR/$SERVICE_NAME" > "$HOME/.config/systemd/user/$SERVICE_NAME"
        systemctl --user daemon-reload
        systemctl --user enable "$SERVICE_NAME"
        TARGET_USER="${USER:-$(id -un)}"
        loginctl enable-linger "$TARGET_USER" 2>/dev/null || true
        echo "Starting $SERVICE_NAME..."
        systemctl --user restart "$SERVICE_NAME"
        systemctl --user status "$SERVICE_NAME" --no-pager
        show_urls
        ;;
    uninstall)
        echo "Stopping and disabling $SERVICE_NAME..."
        systemctl --user stop "$SERVICE_NAME" 2>/dev/null || true
        systemctl --user disable "$SERVICE_NAME" 2>/dev/null || true
        rm -f "$HOME/.config/systemd/user/$SERVICE_NAME"
        systemctl --user daemon-reload
        echo "Service $SERVICE_NAME uninstalled."
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|urls|logs|verify|install|uninstall}"
        exit 1
        ;;
esac
