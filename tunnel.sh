#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$DIR"

export PATH="$HOME/.local/bin:$PATH"

if ! command -v cloudflared >/dev/null 2>&1; then
    echo "❌ Error: cloudflared belum terpasang."
    exit 1
fi

PORT="${1:-5000}"
mkdir -p logs
LOG_FILE="logs/cloudflared.log"
URL_FILE="logs/cloudflare_url.txt"

# Cek apakah service berjalan
if ! lsof -i :"$PORT" >/dev/null 2>&1; then
    echo "ℹ️  Service port $PORT belum aktif. Menyalakan laporan-teknisi..."
    systemctl --user start laporan-teknisi.service 2>/dev/null || ./run.sh "$PORT" &
    sleep 3
fi

echo "======================================================================"
echo "  ☁️  MENGHUBUNGKAN LAPORAN TEKNISI KE CLOUDFLARE TUNNEL..."
echo "======================================================================"

python3 -c "
import subprocess, re, sys, os, time

port = sys.argv[1]
url_file = sys.argv[2]
log_file = sys.argv[3]

cmd = ['cloudflared', 'tunnel', '--url', f'http://127.0.0.1:{port}']
with open(log_file, 'w') as lf:
    proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, text=True)

tunnel_url = None
start = time.time()
while time.time() - start < 25:
    time.sleep(0.5)
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            content = f.read()
            match = re.search(r'https://[a-zA-Z0-9-]+\.trycloudflare\.com', content)
            if match:
                tunnel_url = match.group(0)
                break

if not tunnel_url:
    print('❌ Timeout mendapatkan URL Cloudflare. Periksa koneksi internet.')
    proc.terminate()
    sys.exit(1)

with open(url_file, 'w') as f:
    f.write(tunnel_url + '\n')

print('======================================================================')
print('  ✅ CLOUDFLARE TUNNEL AKTIF & TERKONEKSI!')
print('======================================================================')
print(f'  🔗 URL Publik Global (HTTPS) : \033[1;32m{tunnel_url}\033[0m')
print(f'  💻 Dashboard Laporan Teknisi : \033[1;34m{tunnel_url}\033[0m')
print('======================================================================')
print('  💡 Tekan Ctrl+C untuk menghentikan tunnel.')
print('======================================================================')

try:
    proc.wait()
except KeyboardInterrupt:
    print('\nMenghentikan Cloudflare Tunnel...')
    proc.terminate()
" "$PORT" "$URL_FILE" "$LOG_FILE"
