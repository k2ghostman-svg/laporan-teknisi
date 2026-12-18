import os
import re
import csv
import copy
import urllib.request
import urllib.parse
import urllib.error
import traceback
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

VALID_MONTHS = ["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september", "oktober", "november", "desember"]


def extract_sheet_info(url_or_id):
    """
    Mengekstrak Spreadsheet ID, GID (jika ada), dan status published dari berbagai format link Google Sheets.
    Mendukung format:
    - Standard: https://docs.google.com/spreadsheets/d/{ID}/edit...
    - Multiple Account: https://docs.google.com/spreadsheets/u/0/d/{ID}/edit...
    - Published to Web: https://docs.google.com/spreadsheets/d/e/{PUB_ID}/pubhtml...
    - Google Drive view: https://drive.google.com/file/d/{ID}/view...
    - Google Drive open: https://drive.google.com/open?id={ID}
    - Plain ID string (20+ karakter alfanumerik)
    - Fragment/Query GID: #gid=123 atau ?gid=123
    """
    if not url_or_id or not isinstance(url_or_id, str):
        return None, None, False

    raw = url_or_id.strip()

    # Extract GID jika ada
    gid_match = re.search(r'[#&?]gid=([0-9]+)', raw)
    gid = gid_match.group(1) if gid_match else None

    # 1. Plain ID (20+ chars tanpa slash)
    if re.match(r'^[a-zA-Z0-9-_]{20,}$', raw):
        return raw, gid, False

    # 2. Published link: /spreadsheets/d/e/{PUB_ID}
    pub_match = re.search(r'/spreadsheets(?:/u/\d+)?/d/e/([a-zA-Z0-9-_]+)', raw)
    if pub_match:
        return pub_match.group(1), gid, True

    # 3. Standard link: /(spreadsheets|file)/d/{ID}
    std_match = re.search(r'/(?:spreadsheets|file)(?:/u/\d+)?/d/([a-zA-Z0-9-_]+)', raw)
    if std_match:
        return std_match.group(1), gid, False

    # 4. Drive open?id={ID}
    open_match = re.search(r'[?&]id=([a-zA-Z0-9-_]+)', raw)
    if open_match:
        return open_match.group(1), gid, False

    return None, None, False


def extract_sheet_id(url):
    """Backwards compatibility helper."""
    sheet_id, _, _ = extract_sheet_info(url)
    return sheet_id


def get_sheet_tabs(sheet_id, timeout=5):
    """
    Mencoba membaca daftar sheet tab dan GID dari /htmlview secara publik.
    Mengembalikan list dict: [{'name': '...', 'gid': '...'}, ...]
    """
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/htmlview"
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    tabs = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            final_url = resp.geturl()
            if 'accounts.google.com' in final_url:
                return tabs
            html = resp.read().decode('utf-8', errors='ignore')
            items = re.findall(r'items\.push\((\{.+?\})\);', html)
            for it in items:
                name_m = re.search(r'name:\s*\"([^\"]+)\"', it)
                gid_m = re.search(r'gid:\s*\"([^\"]+)\"', it)
                if name_m and gid_m:
                    tabs.append({'name': name_m.group(1), 'gid': gid_m.group(1)})
    except Exception as e:
        logger.debug(f"get_sheet_tabs notice: {e}")
    return tabs


def fetch_sheet_csv(sheet_id, sheet_name=None, gid=None, is_published=False, timeout=8):
    """
    Mengambil data sheet dalam format CSV dari Google Sheets yang dapat diakses publik/link.
    """
    if is_published:
        if gid is not None:
            csv_url = f"https://docs.google.com/spreadsheets/d/e/{sheet_id}/pub?output=csv&gid={gid}"
        else:
            csv_url = f"https://docs.google.com/spreadsheets/d/e/{sheet_id}/pub?output=csv"
    elif gid is not None:
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
    elif sheet_name:
        encoded_name = urllib.parse.quote(sheet_name)
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={encoded_name}"
    else:
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv"

    req = urllib.request.Request(
        csv_url,
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )

    with urllib.request.urlopen(req, timeout=timeout) as response:
        final_url = response.geturl()
        if 'accounts.google.com' in final_url:
            raise PermissionError("Google Sheet memerlukan izin akses. Pastikan setelan berbagi diubah ke 'Siapa saja yang memiliki link dapat melihat'.")
        content = response.read().decode('utf-8', errors='ignore')
        if '<!DOCTYPE html' in content[:100] and 'ServiceLogin' in content:
            raise PermissionError("Google Sheet memerlukan izin akses. Pastikan setelan berbagi diubah ke 'Siapa saja yang memiliki link dapat melihat'.")
        lines = content.splitlines()
        reader = csv.reader(lines)
        return list(reader)


def clean_int(val, default=0):
    if val is None or val == '':
        return default
    try:
        cleaned = re.sub(r'[^\d\-]', '', str(val))
        return int(cleaned) if cleaned else default
    except Exception:
        return default


def clean_float(val, default=0.0):
    if val is None or val == '':
        return default
    try:
        cleaned = str(val).replace('%', '').replace(',', '.').strip()
        match = re.search(r'[-+]?\d*\.?\d+', cleaned)
        return float(match.group(0)) if match else default
    except Exception:
        return default


def find_col(header_row, keywords, default_idx=None):
    """
    Mencari indeks kolom yang cocok dengan salah satu kata kunci.
    Hanya mengembalikan default_idx jika berada dalam rentang kolom yang valid.
    """
    for idx, h in enumerate(header_row):
        h_str = str(h or '').lower().strip()
        if any(k in h_str for k in keywords):
            return idx
    return default_idx if (default_idx is not None and default_idx < len(header_row)) else None


def find_header_row(rows, target_type):
    """
    Memeriksa baris 0-8 untuk menemukan baris header sebenarnya.
    Menghindari judul sheet di baris 0 yang belum menjadi kolom tabel.
    """
    for idx, r in enumerate(rows[:8]):
        non_empty = [c for c in r if str(c or '').strip()]
        if len(non_empty) < 3:
            continue
        r_clean = [str(c or '').strip().lower() for c in r]
        line = ' '.join(r_clean)

        if target_type == 'monthly':
            has_month = any('bulan' in c or 'month' in c for c in r_clean)
            has_year = any(re.search(r'20\d\d', c) for c in r_clean)
            has_proj = any('project' in c or 'proyek' in c for c in r_clean)
            if has_month and (has_year or ('omset' in line and 'nota' in line)) and not has_proj:
                return idx, r_clean

        elif target_type == 'cctv':
            has_proj = any(k in line for k in ['nama project', 'project', 'klien', 'client', 'instansi'])
            has_val = any(k in line for k in ['total nilai', 'nilai project', 'omset jasa', 'kontrak', 'nilai', 'omset'])
            if has_proj and has_val:
                return idx, r_clean

    return None, None


def parse_monthly_rows(rows, header_idx, header_cols):
    """
    Mem-parsing baris data bulanan multi-tahun dari CSV sheet.
    """
    bulan_col_idx = find_col(header_cols, ['bulan', 'month'], 0)
    col_map = {}

    for c_idx, h_text in enumerate(header_cols):
        if c_idx == bulan_col_idx:
            continue
        year_match = re.search(r'(20\d\d)', h_text)
        if not year_match:
            continue
        y_val = int(year_match.group(1))
        if y_val not in col_map:
            col_map[y_val] = {}
        if "omset" in h_text:
            col_map[y_val]['omset'] = c_idx
        elif "masuk" in h_text:
            col_map[y_val]['nota_masuk'] = c_idx
        elif "keluar" in h_text or "selesai" in h_text:
            col_map[y_val]['nota_keluar'] = c_idx
        elif "cancel" in h_text:
            col_map[y_val]['nota_cancel'] = c_idx

    if not col_map:
        return {}

    parsed = {str(y): [] for y in col_map.keys()}
    for row in rows[header_idx + 1:]:
        if not row or len(row) <= bulan_col_idx:
            continue
        m_name = str(row[bulan_col_idx]).strip()
        if m_name.lower() not in VALID_MONTHS:
            continue
        for y, mapping in col_map.items():
            o_idx = mapping.get('omset')
            m_idx = mapping.get('nota_masuk')
            k_idx = mapping.get('nota_keluar')
            c_idx = mapping.get('nota_cancel')
            parsed[str(y)].append({
                "month": m_name.capitalize(),
                "omset": clean_int(row[o_idx]) if o_idx is not None and o_idx < len(row) else 0,
                "nota_masuk": clean_int(row[m_idx]) if m_idx is not None and m_idx < len(row) else 0,
                "nota_keluar": clean_int(row[k_idx]) if k_idx is not None and k_idx < len(row) else 0,
                "nota_cancel": clean_int(row[c_idx]) if c_idx is not None and c_idx < len(row) else 0
            })
    return parsed


def parse_cctv_rows(rows, header_idx, header_cols):
    """
    Mem-parsing baris project Divisi CCTV dari CSV sheet.
    Struktur standar: id, tanggal, bulan, nama_project, total_nilai_project, omset_jasa.
    """
    import data_manager

    col_date = find_col(header_cols, ['tanggal', 'tgl', 'date', 'waktu'], None)
    col_bulan = find_col(header_cols, ['bulan', 'month'], None)
    col_name = find_col(header_cols, ['nama project', 'project', 'klien', 'client', 'instansi', 'nama'], None)
    col_val = find_col(header_cols, ['total nilai project', 'nilai project', 'total nilai', 'kontrak', 'harga', 'nilai', 'total'], None)
    col_tech_omset = find_col(header_cols, ['omset jasa yang didapatkan', 'omset jasa', 'omset teknisi', 'jasa teknisi', 'fee teknisi', 'omset', 'jasa'], None)

    # Validasi bahwa sheet memiliki kolom nama project atau total nilai
    if col_name is None and col_val is None:
        return []

    if col_name is None:
        col_name = 0

    new_prjs = []
    for row in rows[header_idx + 1:]:
        if not row:
            continue

        first_c = str(row[0] or '').strip().lower()
        row_str = " ".join([str(c or '').strip().lower() for c in row])

        # Hentikan pembacaan begitu tabel project selesai dan mencapai baris TOTAL atau tabel perbandingan/rekap
        if any(first_c.startswith(k) for k in ['total', 'subtotal', 'grand total', 'jumlah']) or first_c in ['total', 'subtotal', 'grand total', 'jumlah', 'ringkasan']:
            break
        if any(term in row_str for term in ['perbandingan nilai project', 'kategori project', 'jumlah project', 'total semua kategori', 'subtotal pc & laptop', 'subtotal cctv & jaringan']):
            break
        if row_str.startswith('total') or row_str.startswith('subtotal'):
            break

        name = str(row[col_name]).strip() if col_name < len(row) else ''
        lower_name = name.lower()

        # Lewati atau abaikan baris yang bukan entri project asli
        if not name or lower_name in ['total', 'subtotal', 'grand total', 'nama', 'nama project', 'no', 'klien', 'id', 'ringkasan', 'jumlah', 'jumlah project', 'kategori project', 'perbandingan']:
            continue
        if lower_name.startswith('total') or lower_name.startswith('subtotal') or lower_name.startswith('jumlah'):
            break
        if lower_name in ['tanggal', 'bulan']:
            continue
        if name.isdigit():
            continue

        p_date = str(row[col_date]).strip() if col_date is not None and col_date < len(row) and row[col_date] else ''
        p_bulan = str(row[col_bulan]).strip() if col_bulan is not None and col_bulan < len(row) and row[col_bulan] else ''

        # Jika kolom bulan berisi nama kategori, berarti ini baris tabel rekapitulasi komparasi, hentikan loop
        if p_bulan.lower() in ['pc & laptop', 'cctv & jaringan', 'kategori project', 'kategori']:
            break

        if lower_name in ['pc&laptop', 'pc & laptop', 'pc/laptop', 'pc', 'laptop', 'pc & lap']:
            name = 'PC & LAPTOP'
        elif lower_name in ['cctv&jaringan', 'cctv & jaringan', 'cctv&jarigan', 'cctv', 'jaringan', 'cctv & jarigan']:
            name = 'CCTV & JARINGAN'

        # Ekstraksi Tanggal & Bulan
        if not p_date or p_date.lower() in ['tanggal', 'date', 'none', '-']:
            p_date = datetime.now().strftime('%Y-%m-%d')

        # Normalisasi format tanggal DD/MM/YYYY atau DD-MM-YYYY ke YYYY-MM-DD jika diperlukan
        if '/' in p_date or '.' in p_date:
            parts = re.split(r'[-/.]', p_date)
            if len(parts) == 3:
                try:
                    if len(parts[0]) == 4:
                        p_date = f"{parts[0]}-{int(parts[1]):02d}-{int(parts[2]):02d}"
                    elif len(parts[2]) == 4:
                        p_date = f"{parts[2]}-{int(parts[1]):02d}-{int(parts[0]):02d}"
                except Exception:
                    pass

        if not p_bulan or p_bulan.lower() in ['bulan', 'month', 'none', '-']:
            p_bulan = data_manager.get_bulan_indonesia(p_date)

        c_val = clean_int(row[col_val]) if col_val is not None and col_val < len(row) else 0
        if col_tech_omset is not None and col_tech_omset < len(row) and row[col_tech_omset]:
            t_omset = clean_int(row[col_tech_omset])
        else:
            t_omset = round(c_val * 0.38)

        # Abaikan baris dummy kosong
        if c_val == 0 and t_omset == 0 and not row[col_name]:
            continue

        new_prjs.append({
            "id": f"CCTV-{len(new_prjs)+1:02d}",
            "tanggal": p_date,
            "bulan": p_bulan or "Lainnya",
            "nama_project": name,
            "total_nilai_project": c_val,
            "omset_jasa": t_omset
        })

    return new_prjs


def sync_from_google_sheets(sheet_url_or_id, current_data):
    """
    Menyinkronkan data dari Google Sheets ke format data dashboard STARCOMP RAJAWALI.
    Mendukung sheet nama: 'Omset_dan_Nota_Multi_Tahun', 'Divisi_CCTV', dsb.
    """
    sheet_id, user_gid, is_published = extract_sheet_info(sheet_url_or_id)
    if not sheet_id:
        return None, "Format URL atau ID Google Sheets tidak dikenali. Pastikan Anda memasukkan link Google Sheets yang valid."

    updated = copy.deepcopy(current_data)
    synced_sheets = []

    # 1. Coba deteksi tab-tab yang tersedia
    discovered_tabs = []
    if not is_published:
        discovered_tabs = get_sheet_tabs(sheet_id)

    sheets_to_check = []

    # Jika pengguna mencantumkan GID spesifik pada tautan, prioritaskan
    if user_gid is not None:
        sheets_to_check.append({'name': f"Sheet (GID: {user_gid})", 'gid': user_gid})

    # Jika tab berhasil ditemukan via htmlview, masukkan ke antrean
    if discovered_tabs:
        for t in discovered_tabs:
            if not any(s.get('gid') == t['gid'] for s in sheets_to_check):
                sheets_to_check.append(t)
    else:
        # Fallback ke nama-nama sheet standar
        for cand in ["Omset_dan_Nota_Multi_Tahun", "Omset_dan_Nota_6_Tahun", "Omset_dan_Nota_3_Tahun", "Divisi_CCTV", "Divisi_CCTV_dan_Jaringan", "CCTV", "Bulanan"]:
            sheets_to_check.append({'name': cand, 'sheet_name': cand})
        if not any(s.get('gid') == '0' for s in sheets_to_check):
            sheets_to_check.append({'name': 'Default Sheet (GID: 0)', 'gid': '0'})

    found_monthly = False
    found_cctv = False

    try:
        for target in sheets_to_check:
            if found_monthly and found_cctv:
                break

            try:
                rows = fetch_sheet_csv(
                    sheet_id=sheet_id,
                    sheet_name=target.get('sheet_name'),
                    gid=target.get('gid'),
                    is_published=is_published
                )
            except urllib.error.HTTPError as he:
                if he.code == 404:
                    continue
                elif he.code in [401, 403]:
                    return None, "Akses Google Sheets ditolak (Error 403). Pastikan link Google Sheet diset ke: 'Siapa saja yang memiliki link dapat melihat' (Anyone with the link can view)."
                else:
                    logger.warning(f"HTTPError on {target}: {he}")
                    continue
            except PermissionError as pe:
                return None, str(pe)
            except urllib.error.URLError as ue:
                logger.warning(f"URLError on {target}: {ue}")
                return None, f"Koneksi ke Google Sheets terputus atau timeout: {ue.reason}"
            except Exception as e:
                logger.warning(f"Fetch error on {target}: {e}")
                continue

            if not rows or len(rows) < 2:
                continue

            # Periksa apakah sheet ini berisi Data Bulanan
            if not found_monthly:
                idx_m, h_m = find_header_row(rows, 'monthly')
                if idx_m is not None:
                    parsed_m = parse_monthly_rows(rows, idx_m, h_m)
                    if parsed_m:
                        if 'monthly_data' not in updated:
                            updated['monthly_data'] = {}
                        for y_str, m_list in parsed_m.items():
                            if m_list:
                                updated['monthly_data'][y_str] = m_list
                        synced_sheets.append(f"Data Bulanan ({', '.join(sorted(parsed_m.keys(), reverse=True))})")
                        found_monthly = True
                        continue

            # Periksa apakah sheet ini berisi Project Divisi CCTV
            if not found_cctv:
                idx_c, h_c = find_header_row(rows, 'cctv')
                if idx_c is not None:
                    parsed_prjs = parse_cctv_rows(rows, idx_c, h_c)
                    if parsed_prjs:
                        if 'cctv_division' not in updated:
                            updated['cctv_division'] = {}
                        updated['cctv_division']['projects'] = parsed_prjs
                        if 'project_division' not in updated:
                            updated['project_division'] = {}
                        updated['project_division']['projects'] = parsed_prjs
                        synced_sheets.append(f"{len(parsed_prjs)} Project Divisi CCTV")
                        found_cctv = True
                        continue

    except Exception as e:
        logger.error(f"Error during sheet sync loop: {e}\n{traceback.format_exc()}")
        return None, f"Terjadi kesalahan saat memproses data sheet: {str(e)}"

    if not synced_sheets:
        return None, "Tidak dapat menemukan data laporan yang sesuai. Pastikan Google Sheet diset 'Siapa saja yang memiliki link dapat melihat' dan memiliki sheet 'Omset_dan_Nota_Multi_Tahun' atau 'Divisi_CCTV' sesuai format template dashboard."

    # Hitung ulang metrik KPI dan kalkulasi analitik
    import data_manager
    updated = data_manager.enrich_data_calculations(updated)
    msg = f"Berhasil menyinkronkan: {', '.join(synced_sheets)}"
    return updated, msg
