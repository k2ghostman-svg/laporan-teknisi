import os
import json
import copy
import threading
import uuid
import re
from datetime import datetime

_file_lock = threading.Lock()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, 'data', 'report_data.json')
BACKUP_FILE = os.path.join(BASE_DIR, 'data', 'report_data_default.json')

_cached_default_data = None

INDONESIAN_MONTHS = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

ALLOWED_PROJECT_NAMES = ["PC & LAPTOP", "CCTV & JARINGAN"]

def normalize_project_category(name):
    """
    Menormalisasi nama project ke salah satu dari 2 pilihan resmi:
    1. 'PC & LAPTOP' (alias: pc&laptop, pc/laptop, pc, laptop)
    2. 'CCTV & JARINGAN' (alias: cctv&jaringan, cctv&jarigan, cctv, jaringan)
    """
    if not name:
        return "CCTV & JARINGAN"
    lower = str(name).strip().lower()
    if any(k in lower for k in ['pc', 'laptop', 'komputer']):
        return "PC & LAPTOP"
    elif any(k in lower for k in ['cctv', 'jaring', 'network', 'kamera', 'dvr', 'nvr']):
        return "CCTV & JARINGAN"
    return "CCTV & JARINGAN"

def get_bulan_indonesia(date_str):
    """Mendeteksi nama bulan dalam Bahasa Indonesia dari format tanggal YYYY-MM-DD, DD/MM/YYYY, dll."""
    if not date_str:
        return ""
    try:
        cleaned = str(date_str).strip().split('T')[0].split(' ')[0]
        parts = re.split(r'[-/.]', cleaned)
        m_idx = None
        if len(parts) >= 3:
            if len(parts[0]) == 4:  # YYYY-MM-DD
                m_idx = int(parts[1])
            else:  # DD-MM-YYYY
                m_idx = int(parts[1])
        elif len(parts) == 2 and len(parts[0]) == 4:  # YYYY-MM
            m_idx = int(parts[1])

        if m_idx and 1 <= m_idx <= 12:
            return INDONESIAN_MONTHS[m_idx - 1]
    except Exception:
        pass
    return ""

def get_default_data():
    global _cached_default_data
    if _cached_default_data is not None:
        return copy.deepcopy(_cached_default_data)
        
    if os.path.exists(BACKUP_FILE):
        with open(BACKUP_FILE, 'r', encoding='utf-8') as f:
            _cached_default_data = json.load(f)
            return copy.deepcopy(_cached_default_data)
            
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            _cached_default_data = json.load(f)
            # Create backup file
            with open(BACKUP_FILE, 'w', encoding='utf-8') as bf:
                json.dump(_cached_default_data, bf, indent=2, ensure_ascii=False)
            return copy.deepcopy(_cached_default_data)
            
    raise FileNotFoundError("Data benchmark awal tidak ditemukan")

def enrich_data_calculations(data):
    """Menghitung agregat tahunan, persentase pertumbuhan (YoY), dan rasio secara otomatis."""
    monthly_data = data.get('monthly_data', {})
    years = sorted([str(y) for y in data.get('available_years', [2026, 2025, 2024, 2023, 2022, 2021])])
    
    annual_summaries = {}
    for y in years:
        months = monthly_data.get(y, [])
        t_masuk = sum(m.get('nota_masuk', 0) for m in months)
        t_keluar = sum(m.get('nota_keluar', 0) for m in months)
        t_cancel = sum(m.get('nota_cancel', 0) for m in months)
        t_omset = sum(m.get('omset', 0) for m in months)
        
        comp_rate = round((t_keluar / t_masuk * 100), 1) if t_masuk > 0 else 0
        canc_rate = round((t_cancel / t_masuk * 100), 1) if t_masuk > 0 else 0
        
        annual_summaries[y] = {
            'year': int(y),
            'total_nota_masuk': t_masuk,
            'total_nota_keluar': t_keluar,
            'total_nota_cancel': t_cancel,
            'total_omset': t_omset,
            'completion_rate': comp_rate,
            'cancel_rate': canc_rate,
            'avg_monthly_omset': round(t_omset / len(months)) if months else 0
        }
        
    # Hitung Growth komparasi (1 sampai 5 tahun) untuk setiap tahun
    for y_str in years:
        y_int = int(y_str)
        s_curr = annual_summaries[y_str]
        
        nota_comps = {}
        omset_comps = {}
        
        for i in range(1, 6):
            yi_str = str(y_int - i)
            if yi_str in annual_summaries:
                s_previ = annual_summaries[yi_str]
                diff_nota_i = s_curr['total_nota_keluar'] - s_previ['total_nota_keluar']
                pct_nota_i = round((diff_nota_i / s_previ['total_nota_keluar'] * 100), 1) if s_previ['total_nota_keluar'] > 0 else 0
                diff_omset_i = s_curr['total_omset'] - s_previ['total_omset']
                pct_omset_i = round((diff_omset_i / s_previ['total_omset'] * 100), 1) if s_previ['total_omset'] > 0 else 0
                
                label_nota = f"vs {y_int - i} ({i} Tahun Lalu)"
                label_omset = f"vs {y_int - i} ({i} Tahun Lalu)"
                
                nota_comps[str(i)] = {
                    "percent": pct_nota_i,
                    "diff_nota": diff_nota_i,
                    "base_year": y_int - i,
                    "label": label_nota
                }
                omset_comps[str(i)] = {
                    "percent": pct_omset_i,
                    "diff_omset": diff_omset_i,
                    "base_year": y_int - i,
                    "label": label_omset
                }
                
                if i == 1:
                    s_curr['growth_omset_vs_last_year'] = pct_omset_i
                    s_curr['growth_nota_vs_last_year'] = pct_nota_i
                elif i == 2:
                    s_curr['growth_omset_vs_2_years_ago'] = pct_omset_i
                    s_curr['growth_nota_vs_2_years_ago'] = pct_nota_i
                    
        if nota_comps:
            s_curr['growth_nota_comparisons'] = nota_comps
        if omset_comps:
            s_curr['growth_omset_comparisons'] = omset_comps

    data['annual_summaries'] = annual_summaries
    
    # Recalculate CCTV Division Metrics (Format Sederhana: nama_project, total_nilai_project, omset_jasa)
    proj_div = data.get('cctv_division') or data.get('project_division', {})
    raw_projects = proj_div.get('projects', [])
    
    # Normalisasi setiap project CCTV agar mencantumkan: id, tanggal, bulan, nama_project, total_nilai_project, omset_jasa
    normalized_projects = []
    for idx, p in enumerate(raw_projects, 1):
        if not isinstance(p, dict):
            continue

        raw_nama = str(p.get('nama_project') or p.get('client_name') or p.get('name') or p.get('scope') or '').strip()
        lower_nama = raw_nama.lower()

        # Tolak baris yang merupakan baris total, subtotal, header ringkasan, atau digit count
        if not raw_nama or lower_nama in [
            'total', 'subtotal', 'grand total', 'jumlah', 'jumlah project',
            'kategori project', 'rekap', 'perbandingan', 'no', 'id', 'ringkasan',
            'nilai project', 'total nilai', 'omset jasa', 'rasio jasa'
        ]:
            continue
        if lower_nama.startswith('total') or lower_nama.startswith('subtotal') or lower_nama.startswith('jumlah'):
            continue
        if raw_nama.isdigit():
            continue

        bulan = str(p.get('bulan') or '').strip()
        # Jika kolom bulan berisi kategori, ini artefak tabel perbandingan bulanan
        if bulan.lower() in ['pc & laptop', 'cctv & jaringan', 'kategori project', 'kategori']:
            continue

        tgl = str(p.get('tanggal') or p.get('date') or p.get('start_date') or '').strip()
        if tgl.lower() in ['bulan', 'kategori project', 'tanggal', 'date']:
            continue

        if not tgl:
            tgl = datetime.now().strftime('%Y-%m-%d')
        if not bulan:
            bulan = get_bulan_indonesia(tgl) or "Lainnya"

        if lower_nama in ['pc/laptop', 'pc&laptop', 'pc & laptop', 'laptop', 'pc', 'pc / laptop', 'pc dan laptop']:
            nama = 'PC & LAPTOP'
        elif lower_nama in ['cctv & jaringan', 'cctv&jaringan', 'cctv&jarigan', 'cctv', 'jaringan', 'cctv & jarigan', 'cctv / jaringan', 'cctv dan jaringan']:
            nama = 'CCTV & JARINGAN'
        else:
            nama = raw_nama

        val = p.get('total_nilai_project')
        if val is None or val == "":
            val = p.get('contract_value', p.get('nilai_project', 0))
        try:
            val_int = int(float(val))
        except (ValueError, TypeError):
            val_int = 0

        omset = p.get('omset_jasa')
        if omset is None or omset == "":
            omset = p.get('tech_omset', p.get('omset_teknisi', round(val_int * 0.38)))
        try:
            omset_int = int(float(omset))
        except (ValueError, TypeError):
            omset_int = 0

        # Abaikan dummy entry kosong bernilai 0
        if not p.get('nama_project') and not p.get('client_name') and val_int == 0 and omset_int == 0:
            continue

        pid = f"CCTV-{len(normalized_projects)+1:02d}"
        normalized_projects.append({
            "id": pid,
            "tanggal": tgl,
            "bulan": bulan,
            "nama_project": nama,
            "total_nilai_project": val_int,
            "omset_jasa": omset_int
        })

    # Total Omset Teknisi Seluruh Toko Tahun Ini (2026 atau tahun aktif)
    total_techs_annual_omset = sum(t.get('omset_jasa', 0) for t in data.get('technicians', []))
    if total_techs_annual_omset <= 0:
        total_techs_annual_omset = 928000000
        
    current_year_str = str(data.get('current_year', 2026))
    annual_store_omset = data.get('annual_summaries', {}).get(current_year_str, {}).get('total_omset', 0)
    if not annual_store_omset or annual_store_omset <= 0:
        annual_store_omset = 848000000

    total_projects = len(normalized_projects)
    total_nilai_project = sum(p['total_nilai_project'] for p in normalized_projects)
    total_omset_jasa = sum(p['omset_jasa'] for p in normalized_projects)

    pct_tech_contribution = round((total_omset_jasa / total_techs_annual_omset * 100), 1) if total_techs_annual_omset > 0 else 0.0
    pct_store_contribution = round((total_omset_jasa / annual_store_omset * 100), 1) if annual_store_omset > 0 else 0.0

    # Rekapitulasi per bulan
    monthly_cctv = {}

    # Rekapitulasi per bulan dan per kategori project (HANYA 2 PILIHAN: PC & LAPTOP dan CCTV & JARINGAN)
    monthly_category_breakdown = {}
    category_totals = {
        'PC & LAPTOP': {'count': 0, 'total_nilai_project': 0, 'omset_jasa': 0, 'rasio_jasa': 0.0},
        'CCTV & JARINGAN': {'count': 0, 'total_nilai_project': 0, 'omset_jasa': 0, 'rasio_jasa': 0.0}
    }

    for p in normalized_projects:
        m = p.get('bulan') or 'Lainnya'
        cat = normalize_project_category(p.get('nama_project'))
        val = p.get('total_nilai_project', 0)
        oms = p.get('omset_jasa', 0)

        # 1. Total per bulan
        if m not in monthly_cctv:
            monthly_cctv[m] = {'count': 0, 'total_nilai_project': 0, 'omset_jasa': 0}
        monthly_cctv[m]['count'] += 1
        monthly_cctv[m]['total_nilai_project'] += val
        monthly_cctv[m]['omset_jasa'] += oms

        # 2. Total per bulan & kategori
        if m not in monthly_category_breakdown:
            monthly_category_breakdown[m] = {
                'PC & LAPTOP': {'count': 0, 'total_nilai_project': 0, 'omset_jasa': 0, 'rasio_jasa': 0.0},
                'CCTV & JARINGAN': {'count': 0, 'total_nilai_project': 0, 'omset_jasa': 0, 'rasio_jasa': 0.0}
            }
        monthly_category_breakdown[m][cat]['count'] += 1
        monthly_category_breakdown[m][cat]['total_nilai_project'] += val
        monthly_category_breakdown[m][cat]['omset_jasa'] += oms

        # 3. Total akumulatif kategori
        category_totals[cat]['count'] += 1
        category_totals[cat]['total_nilai_project'] += val
        category_totals[cat]['omset_jasa'] += oms

    # Hitung rasio jasa
    for cat in category_totals:
        tot_v = category_totals[cat]['total_nilai_project']
        tot_o = category_totals[cat]['omset_jasa']
        category_totals[cat]['rasio_jasa'] = round((tot_o / tot_v * 100), 1) if tot_v > 0 else 0.0

    for m in monthly_category_breakdown:
        for cat in monthly_category_breakdown[m]:
            mv = monthly_category_breakdown[m][cat]['total_nilai_project']
            mo = monthly_category_breakdown[m][cat]['omset_jasa']
            monthly_category_breakdown[m][cat]['rasio_jasa'] = round((mo / mv * 100), 1) if mv > 0 else 0.0

    proj_div['division_name'] = "Divisi CCTV"
    proj_div['description'] = "Pencatatan performa project Divisi CCTV: tanggal, bulan, nama project, total nilai project, serta omset jasa yang didapatkan."
    proj_div['projects'] = normalized_projects
    proj_div['kpi'] = {
        'total_projects': total_projects,
        'total_nilai_project': total_nilai_project,
        'total_omset_jasa': total_omset_jasa,
        'total_contract_value': total_nilai_project,  # backwards compatibility
        'total_tech_omset': total_omset_jasa,          # backwards compatibility
        'pct_tech_omset_contribution': pct_tech_contribution,
        'pct_store_omset_contribution': pct_store_contribution,
        'total_techs_annual_omset': total_techs_annual_omset,
        'annual_store_omset': annual_store_omset,
        'monthly_breakdown': monthly_cctv,
        'monthly_category_breakdown': monthly_category_breakdown,
        'category_totals': category_totals,
        'allowed_project_names': ALLOWED_PROJECT_NAMES
    }
    
    data['cctv_division'] = proj_div
    data['project_division'] = proj_div

    return data

def get_data():
    if not os.path.exists(DATA_FILE):
        default_data = get_default_data()
        save_data(default_data)
        return enrich_data_calculations(default_data)
        
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError(f"Dataset root must be a dict, got {type(data).__name__}")
    except Exception as e:
        import logging
        logging.getLogger('data_manager').error(
            f"Dataset in {DATA_FILE} is corrupted or invalid ({e}). Auto-recovering from benchmark backup..."
        )
        default_data = get_default_data()
        save_data(default_data)
        return enrich_data_calculations(default_data)
        
    return enrich_data_calculations(data)

def save_data(new_data):
    if not isinstance(new_data, dict):
        return False, f"Data harus berupa JSON object/dict, bukan {type(new_data).__name__}"
    try:
        with _file_lock:
            enriched = enrich_data_calculations(copy.deepcopy(new_data))
            temp_file = f"{DATA_FILE}.tmp.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex}"
            try:
                with open(temp_file, 'w', encoding='utf-8') as f:
                    json.dump(enriched, f, indent=2, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temp_file, DATA_FILE)
                return True, "Data berhasil diperbarui"
            finally:
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                    except OSError:
                        pass
    except Exception as e:
        return False, str(e)

def reset_data():
    default_data = get_default_data()
    save_data(default_data)
    return get_data()

# Ensure backup exists
if os.path.exists(DATA_FILE) and not os.path.exists(BACKUP_FILE):
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            _d = json.load(f)
        with open(BACKUP_FILE, 'w', encoding='utf-8') as bf:
            json.dump(_d, bf, indent=2, ensure_ascii=False)
    except Exception:
        pass

# Clean up any leftover temporary files from previous unexpected process terminations
try:
    _data_dir = os.path.join(BASE_DIR, 'data')
    if os.path.exists(_data_dir):
        for _fname in os.listdir(_data_dir):
            if _fname.startswith('report_data.json.tmp.'):
                try:
                    os.remove(os.path.join(_data_dir, _fname))
                except OSError:
                    pass
except Exception:
    pass

