#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

if ! command -v python3 >/dev/null 2>&1; then
    echo "❌ Error: Python 3 belum terpasang di perangkat ini!"
    echo "👉 Silakan install Python 3 terlebih dahulu (contoh: sudo apt install python3 python3-pip)"
    exit 1
fi

# Cek dependensi Flask
if ! python3 -c "import flask, openpyxl" 2>/dev/null; then
    echo "📦 Menginstall dependensi requirements.txt..."
    python3 -m pip install -r requirements.txt --quiet
fi

PORT="${1:-${PORT:-5000}}"

# Deteksi IP LAN
LOCAL_IP=$(hostname -I 2>/dev/null | awk '{print $1}')
[ -z "$LOCAL_IP" ] && LOCAL_IP="127.0.0.1"

echo "============================================================"
echo "  🏢 STARCOMP INDONESIA (Cabang Rajawali)"
echo "  📊 Laporan Performa Teknisi & KPI Kinerja"
echo "============================================================"
echo "  💻 Komputer Lokal : http://localhost:$PORT"
echo "  🌐 Akses Jaringan : http://$LOCAL_IP:$PORT"
if command -v tailscale >/dev/null 2>&1; then
    TS_IP=$(tailscale ip -4 2>/dev/null || true)
    [ -n "$TS_IP" ] && echo "  🔗 Tailscale IP  : http://$TS_IP:$PORT"
fi
echo "============================================================"

export PORT="$PORT"
exec python3 app.py
