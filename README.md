# STARCOMP INDONESIA (Cabang Rajawali) - Sistem Laporan Performa Teknisi & Kinerja Tahunan

Aplikasi web interaktif, modern, dan komprehensif untuk pelaporan kinerja tahunan teknisi dan analisis bisnis **STARCOMP INDONESIA - Cabang Rajawali (Headquarter, Sleman, D.I. Yogyakarta)**.

---

## 🌟 Fitur Utama

### 1. Ringkasan Nota Servis & KPI Operasional
- **Nota Masuk, Nota Selesai (Keluar), dan Nota Cancel**: Dilengkapi kalkulasi otomatis rasio penyelesaian (*Completion Rate*) dan rasio pembatalan (*Cancel Rate*).
- **Distribusi Tiket Bulanan**: Visualisasi status penanganan nota sepanjang 12 bulan (Januari - Desember).
- **Doughnut Ratio Chart**: Perbandingan proporsi nota selesai vs cancel secara interaktif.

### 2. Omset Bulanan & Grafik Komparasi 5 Tahun (Multi-Year 2021–2026)
- **Komparasi 5 Tahun (2021 s/d 2026)**:
  - Grafik multi-line omset bulanan dengan tooltip nilai Rupiah dan agregasi kumulatif YTD.
  - Grafik multi-line & bar komparasi volume nota selesai, masuk, cancel, dan *success rate*.
  - Perhitungan otomatis persentase pertumbuhan tahunan (*Year-over-Year Growth* - YoY 1 tahun lalu hingga 5 tahun lalu vs 2021).
- **Matriks Rekapitulasi Finansial & Export Excel Multi-Sheet**: Analisis data menyeluruh 6 tahun buku.

### 3. Divisi Baru: Project CCTV, Jaringan & Maintenance Device
- **Modul & Showcase Eksekutif**: Khusus untuk unit bisnis B2B / Enterprise.
- **5 Metrik Divisi**: Total Nilai Kontrak, Titik CCTV Terpasang, Access Point/Jaringan Aktif, Klien Kontrak Rutin, dan SLA Uptime (99.5%).
- **Filter Kategori Cepat**: CCTV, Jaringan, dan Maintenance Perangkat Lain.
- **Monitoring Project**: Detail klien, nilai kontrak (Rp), PIC teknisi, jadwal, dan status pengerjaan (Survey, Pengerjaan, Selesai, Maintenance Rutin).

### 4. Import & Export Berbasis Excel (.xlsx)
- **Ekspor Excel Multi-Sheet**:
  - Sheet 1: `Ringkasan_KPI`
  - Sheet 2: `Omset_dan_Nota_3_Tahun`
  - Sheet 3: `Performa_Teknisi`
  - Sheet 4: `Divisi_CCTV_dan_Jaringan`
  - Dilengkapi format cell Rupiah (`Rp #,##0`), header warna korporat elegan, border, dan auto-fit lebar kolom.
- **Unduh Template Excel**: Menyediakan format blank/sample yang langsung siap diisi oleh pengguna.
- **Import File Excel**: Unggah file `.xlsx`, sistem otomatis memvalidasi dan memperbarui data serta grafik secara instan.

### 5. Mode Edit Interaktif & Mode Presentasi Eksekutif
- **Mode Edit**:
  - Tombol switch di topbar untuk mengaktifkan/menonaktifkan.
  - Saat aktif, pengguna dapat mengedit data bulanan, menambah/mengedit/menghapus teknisi, dan menambah/mengedit project divisi baru.
  - Perubahan tersimpan secara persistent di file backend (`data/report_data.json`).
  - Tersedia tombol **Reset Data ke Default Benchmark**.
- **Mode Presentasi (Slide Deck Fullscreen)**:
  - Tampilan slide presentasi layar penuh berkualitas tinggi untuk meeting owner / stakeholder.
  - Navigasi keyboard interaktif: Panah Kiri (`⬅️`), Panah Kanan (`➡️`), Spasi, atau `ESC` untuk keluar.
  - Terdiri dari 6 slide presentasi:
    1. *Cover & Ringkasan Eksekutif*
    2. *Evaluasi Nota Masuk, Selesai & Cancel*
    3. *Grafik Tren Omset & Pertumbuhan Multi-Tahun*
    4. *Leaderboard Kinerja Tim Teknisi*
    5. *Ekspansi Divisi Baru CCTV & Jaringan*
    6. *Rencana Strategis & Target Periode Berikutnya*

---

## 🚀 Cara Menjalankan Aplikasi

Aplikasi telah dikonfigurasi sebagai **persistent background service (systemd user daemon)** dengan auto-restart on-failure, logging terstruktur, dan pemulihan otomatis saat crash.

### Manajemen Service Operasional (Rekomendasi)
Gunakan helper script `service.sh` di direktori proyek:

```bash
# Cek status service
./service.sh status

# Cek URL Akses (Local, LAN, & Tailscale)
./service.sh urls

# Restart service
./service.sh restart

# Stop service
./service.sh stop

# Start service
./service.sh start

# Pantau log secara real-time
./service.sh logs

# Jalankan pengujian otomatis & safeguard regresi
./service.sh verify
# atau: python3 verify_service.py
# atau: python3 -m unittest discover -s tests

# Pasang / Copot service systemd
./service.sh install
./service.sh uninstall
```

### Akses Aplikasi & Integrasi Tailscale
Aplikasi dapat diakses melalui berbagai jaringan:
- **Localhost**: [`http://127.0.0.1:5000`](http://127.0.0.1:5000)
- **Jaringan LAN / Wi-Fi**: `http://<IP-Lokal>:5000` (misal: `http://192.168.0.91:5000`)
- **Tailscale (VPN Internal)**: [`http://100.114.225.71:5000`](http://100.114.225.71:5000) atau `http://bengkel-thinkpad-x270-w10dg.tail40351c.ts.net:5000`
- **Tailscale Funnel (Akses Publik / Luar Jaringan via HTTPS)**:
  👉 **`https://bengkel-thinkpad-x270-w10dg.tail40351c.ts.net`**

### Manajemen via Systemctl Langsung
```bash
# Cek status
systemctl --user status laporan-teknisi.service

# Restart
systemctl --user restart laporan-teknisi.service
```

---

## 📁 Struktur Direktori

```
laporan-teknisi/
├── app.py                     # Server backend Flask, routing REST API, & structured logging
├── data_manager.py            # Modul logika data, kalkulasi YoY, dan backup
├── excel_handler.py           # Engine import/export openpyxl & template generator
├── verify_service.py          # Automated verification script (health, kill recovery, routes)
├── service.sh                 # Operational management helper script
├── laporan-teknisi.service    # Unit file systemd user service dengan auto-restart
├── data/
│   ├── report_data.json       # Dataset aktif STARCOMP RAJAWALI
│   └── report_data_default.json # Benchmark default data (untuk fitur reset)
├── logs/
│   ├── server.log             # Structured rotating log file (10MB x 5 backups)
│   └── app.log                # Symlink ke server.log
├── templates/
│   └── index.html             # Tampilan dashboard utama, modal, & slide deck
├── static/
│   ├── css/
│   │   └── style.css          # Styling custom & animasi presentasi
│   └── js/
│       └── app.js             # Kontroler JavaScript & grafik Chart.js
└── uploads/                   # Direktori penyimpanan sementara file Excel
```

---

*Dikelola dan diarsiteki oleh **Key (K)** — Lead Architect & Project Orchestrator.*
