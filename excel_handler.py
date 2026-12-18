import os
import re
import copy
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

# Colors & Styling
HEADER_FILL_NAVY = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
HEADER_FILL_BLUE = PatternFill(start_color="2563EB", end_color="2563EB", fill_type="solid")
HEADER_FILL_EMERALD = PatternFill(start_color="059669", end_color="059669", fill_type="solid")
HEADER_FILL_PURPLE = PatternFill(start_color="6D28D9", end_color="6D28D9", fill_type="solid")
SUBHEADER_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
TOTAL_FILL = PatternFill(start_color="EFF6FF", end_color="EFF6FF", fill_type="solid")

WHITE_BOLD_FONT = Font(name="Arial", size=11, bold=True, color="FFFFFF")
DARK_BOLD_FONT = Font(name="Arial", size=11, bold=True, color="0F172A")
TITLE_FONT = Font(name="Arial", size=15, bold=True, color="1E3A8A")
SECTION_FONT = Font(name="Arial", size=12, bold=True, color="1E293B")
REGULAR_FONT = Font(name="Arial", size=10, color="1E293B")
BOLD_FONT = Font(name="Arial", size=10, bold=True, color="1E293B")

THIN_BORDER_SIDE = Side(border_style="thin", color="CBD5E1")
THIN_BORDER = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=THIN_BORDER_SIDE, bottom=THIN_BORDER_SIDE)
DOUBLE_BOTTOM = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=THIN_BORDER_SIDE, bottom=Side(border_style="double", color="1E293B"))

VALID_MONTHS = ["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus", "september", "oktober", "november", "desember"]
MONTHS_LIST = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]

def apply_header_styles(ws, row_idx, fill=HEADER_FILL_NAVY, font=WHITE_BOLD_FONT):
    for cell in ws[row_idx]:
        if cell.value is not None:
            cell.fill = fill
            cell.font = font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = THIN_BORDER

def auto_fit_columns(ws, max_width_limit=50):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = str(cell.value or '')
            if cell.number_format and 'Rp' in cell.number_format:
                max_len = max(max_len, len(val) + 6)
            else:
                max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), max_width_limit)

def safe_int(val, default=0):
    try:
        if val is None or str(val).strip() == '':
            return default
        if isinstance(val, (int, float)):
            return int(val)
        cleaned = re.sub(r'[^\d\-]', '', str(val))
        return int(cleaned) if cleaned else default
    except Exception:
        return default

def safe_float(val, default=0.0):
    try:
        if val is None or str(val).strip() == '':
            return default
        if isinstance(val, (int, float)):
            return float(val)
        cleaned = str(val).replace('%', '').replace(',', '.').strip()
        match = re.search(r'[-+]?\d*\.?\d+', cleaned)
        return float(match.group(0)) if match else default
    except Exception:
        return default

def populate_cctv_sheet(ws_cctv, projects, max_template_rows=52):
    """
    Mengisi sheet Divisi_CCTV lengkap dengan:
    1. Tabel Project (No, Tanggal, Bulan, Nama Project, Total Nilai Project, Omset Jasa)
    2. Baris TOTAL dengan rumus Excel SUM dinamis
    3. Dropdown validasi kategori (PC & LAPTOP, CCTV & JARINGAN) dan bulan (12 bulan)
    4. Tabel PERBANDINGAN NILAI PROJECT VS OMSET JASA (PER BULAN & KATEGORI)
       dengan rumus Excel aktif: COUNTIFS, SUMIFS, IFERROR untuk seluruh 12 bulan!
    5. Subtotal PC & LAPTOP, Subtotal CCTV & JARINGAN, dan TOTAL SEMUA KATEGORI
    """
    ws_cctv.views.sheetView[0].showGridLines = True
    
    ws_cctv.merge_cells('A1:F1')
    ws_cctv['A1'] = "DIVISI CCTV: LAPORAN PROJECT, TOTAL NILAI PROJECT & OMSET JASA"
    ws_cctv['A1'].font = TITLE_FONT
    ws_cctv.append([])
    
    prj_headers = [
        "No", "Tanggal", "Bulan", "Nama Project", "Total Nilai Project (Rp)", "Omset Jasa yang Didapatkan (Rp)"
    ]
    ws_cctv.append(prj_headers)
    apply_header_styles(ws_cctv, ws_cctv.max_row, HEADER_FILL_EMERALD)
    
    start_row = 4
    num_projects = len(projects)
    end_data_row = max(start_row + num_projects - 1, max_template_rows)
    
    for idx in range(1, end_data_row - start_row + 2):
        p_idx = idx - 1
        if p_idx < num_projects:
            p = projects[p_idx]
            tgl = p.get('tanggal', '')
            bulan = p.get('bulan', '')
            nama = p.get('nama_project') or p.get('client_name', '')
            val = p.get('total_nilai_project', p.get('contract_value', 0))
            omset = p.get('omset_jasa', p.get('tech_omset', round(val * 0.38) if val else 0))
            ws_cctv.append([idx, tgl, bulan, nama, val, omset])
        else:
            ws_cctv.append([idx, None, None, None, None, None])
            
        r = ws_cctv.max_row
        for col_idx in range(1, 7):
            cell = ws_cctv.cell(row=r, column=col_idx)
            cell.border = THIN_BORDER
            cell.font = REGULAR_FONT
            if col_idx in [1, 2, 3]:
                cell.alignment = Alignment(horizontal="center")
            elif col_idx in [5, 6]:
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = '"Rp "#,##0'
                
    # TOTAL baris tabel project dengan rumus SUM dinamis
    tot_row = end_data_row + 1
    ws_cctv.append(["TOTAL", "", "", "", f"=SUM(E{start_row}:E{end_data_row})", f"=SUM(F{start_row}:F{end_data_row})"])
    r = ws_cctv.max_row
    for col_idx in range(1, 7):
        cell = ws_cctv.cell(row=r, column=col_idx)
        cell.font = BOLD_FONT
        cell.border = Border(top=Side(style='thin', color="000000"), bottom=Side(style='double', color="000000"))
        if col_idx in [5, 6]:
            cell.alignment = Alignment(horizontal="right")
            cell.number_format = '"Rp "#,##0'
        else:
            cell.alignment = Alignment(horizontal="center")

    # Dropdown Validasi
    dv_cat = DataValidation(type="list", formula1='"PC & LAPTOP,CCTV & JARINGAN"', allow_blank=True)
    ws_cctv.add_data_validation(dv_cat)
    dv_cat.add(f"D{start_row}:D{end_data_row + 50}")

    dv_month = DataValidation(type="list", formula1='"Januari,Februari,Maret,April,Mei,Juni,Juli,Agustus,September,Oktober,November,Desember"', allow_blank=True)
    ws_cctv.add_data_validation(dv_month)
    dv_month.add(f"C{start_row}:C{end_data_row + 50}")

    # Spacer
    ws_cctv.append([])
    ws_cctv.append([])

    # Judul Rekapitulasi Perbandingan
    ws_cctv.append(["PERBANDINGAN NILAI PROJECT VS OMSET JASA (PER BULAN & KATEGORI)"])
    r_hdr = ws_cctv.max_row
    ws_cctv.merge_cells(f'A{r_hdr}:G{r_hdr}')
    ws_cctv[f'A{r_hdr}'].font = TITLE_FONT
    ws_cctv.append([])

    comp_headers = [
        "No", "Bulan", "Kategori Project", "Jumlah Project", "Total Nilai Project (Rp)", "Omset Jasa yang Didapatkan (Rp)", "Rasio Jasa (%)"
    ]
    ws_cctv.append(comp_headers)
    apply_header_styles(ws_cctv, ws_cctv.max_row, HEADER_FILL_NAVY)

    c_idx_num = 1
    for m in MONTHS_LIST:
        for cat_name in ["PC & LAPTOP", "CCTV & JARINGAN"]:
            r_now = ws_cctv.max_row + 1
            f_count = f'=COUNTIFS($C${start_row}:$C${end_data_row}, B{r_now}, $D${start_row}:$D${end_data_row}, C{r_now})'
            f_val = f'=SUMIFS($E${start_row}:$E${end_data_row}, $C${start_row}:$C${end_data_row}, B{r_now}, $D${start_row}:$D${end_data_row}, C{r_now})'
            f_omset = f'=SUMIFS($F${start_row}:$F${end_data_row}, $C${start_row}:$C${end_data_row}, B{r_now}, $D${start_row}:$D${end_data_row}, C{r_now})'
            f_rasio = f'=IFERROR(F{r_now}/E{r_now}, 0)'

            ws_cctv.append([
                c_idx_num,
                m,
                cat_name,
                f_count,
                f_val,
                f_omset,
                f_rasio
            ])
            c_idx_num += 1

            r = ws_cctv.max_row
            for col_idx in range(1, 8):
                cell = ws_cctv.cell(row=r, column=col_idx)
                cell.border = THIN_BORDER
                cell.font = REGULAR_FONT
                if col_idx in [1, 2, 3, 4]:
                    cell.alignment = Alignment(horizontal="center")
                elif col_idx in [5, 6]:
                    cell.alignment = Alignment(horizontal="right")
                    cell.number_format = '"Rp "#,##0'
                elif col_idx == 7:
                    cell.alignment = Alignment(horizontal="center")
                    cell.number_format = '0.0%'

    # Subtotals
    sub1_r = ws_cctv.max_row + 1
    f_sub1_cnt = f'=COUNTIF($D${start_row}:$D${end_data_row}, "PC & LAPTOP")'
    f_sub1_val = f'=SUMIF($D${start_row}:$D${end_data_row}, "PC & LAPTOP", $E${start_row}:$E${end_data_row})'
    f_sub1_oms = f'=SUMIF($D${start_row}:$D${end_data_row}, "PC & LAPTOP", $F${start_row}:$F${end_data_row})'
    f_sub1_ras = f'=IFERROR(F{sub1_r}/E{sub1_r}, 0)'

    ws_cctv.append([
        "SUBTOTAL",
        "Semua Bulan",
        "PC & LAPTOP",
        f_sub1_cnt,
        f_sub1_val,
        f_sub1_oms,
        f_sub1_ras
    ])
    r = ws_cctv.max_row
    for col_idx in range(1, 8):
        cell = ws_cctv.cell(row=r, column=col_idx)
        cell.font = BOLD_FONT
        cell.border = THIN_BORDER
        cell.fill = TOTAL_FILL
        if col_idx in [1, 2, 3, 4]:
            cell.alignment = Alignment(horizontal="center")
        elif col_idx in [5, 6]:
            cell.alignment = Alignment(horizontal="right")
            cell.number_format = '"Rp "#,##0'
        elif col_idx == 7:
            cell.alignment = Alignment(horizontal="center")
            cell.number_format = '0.0%'

    sub2_r = ws_cctv.max_row + 1
    f_sub2_cnt = f'=COUNTIF($D${start_row}:$D${end_data_row}, "CCTV & JARINGAN")'
    f_sub2_val = f'=SUMIF($D${start_row}:$D${end_data_row}, "CCTV & JARINGAN", $E${start_row}:$E${end_data_row})'
    f_sub2_oms = f'=SUMIF($D${start_row}:$D${end_data_row}, "CCTV & JARINGAN", $F${start_row}:$F${end_data_row})'
    f_sub2_ras = f'=IFERROR(F{sub2_r}/E{sub2_r}, 0)'

    ws_cctv.append([
        "SUBTOTAL",
        "Semua Bulan",
        "CCTV & JARINGAN",
        f_sub2_cnt,
        f_sub2_val,
        f_sub2_oms,
        f_sub2_ras
    ])
    r = ws_cctv.max_row
    for col_idx in range(1, 8):
        cell = ws_cctv.cell(row=r, column=col_idx)
        cell.font = BOLD_FONT
        cell.border = THIN_BORDER
        cell.fill = TOTAL_FILL
        if col_idx in [1, 2, 3, 4]:
            cell.alignment = Alignment(horizontal="center")
        elif col_idx in [5, 6]:
            cell.alignment = Alignment(horizontal="right")
            cell.number_format = '"Rp "#,##0'
        elif col_idx == 7:
            cell.alignment = Alignment(horizontal="center")
            cell.number_format = '0.0%'

    # Total SEMUA KATEGORI
    tot_r = ws_cctv.max_row + 1
    f_tot_cnt = f'=SUM(D{sub1_r}, D{sub2_r})'
    f_tot_val = f'=SUM(E{sub1_r}, E{sub2_r})'
    f_tot_oms = f'=SUM(F{sub1_r}, F{sub2_r})'
    f_tot_ras = f'=IFERROR(F{tot_r}/E{tot_r}, 0)'

    ws_cctv.append([
        "TOTAL",
        "-",
        "SEMUA KATEGORI",
        f_tot_cnt,
        f_tot_val,
        f_tot_oms,
        f_tot_ras
    ])
    r = ws_cctv.max_row
    for col_idx in range(1, 8):
        cell = ws_cctv.cell(row=r, column=col_idx)
        cell.font = BOLD_FONT
        cell.border = Border(top=Side(style='thin', color="000000"), bottom=Side(style='double', color="000000"))
        if col_idx in [1, 2, 3, 4]:
            cell.alignment = Alignment(horizontal="center")
        elif col_idx in [5, 6]:
            cell.alignment = Alignment(horizontal="right")
            cell.number_format = '"Rp "#,##0'
        elif col_idx == 7:
            cell.alignment = Alignment(horizontal="center")
            cell.number_format = '0.0%'

    auto_fit_columns(ws_cctv)

def export_to_excel(data, filepath):
    wb = Workbook()
    
    # -------------------------------------------------------------
    # Sheet 1: Ringkasan KPI & Tahunan Multi-Tahun
    # -------------------------------------------------------------
    ws_kpi = wb.active
    ws_kpi.title = "Ringkasan_KPI"
    ws_kpi.views.sheetView[0].showGridLines = True
    
    company = data.get('company', {})
    ws_kpi.merge_cells('A1:G1')
    ws_kpi['A1'] = f"{company.get('name', 'STARCOMP RAJAWALI')} - {company.get('report_title', 'LAPORAN KINERJA')}"
    ws_kpi['A1'].font = TITLE_FONT
    ws_kpi['A1'].alignment = Alignment(horizontal="left", vertical="center")
    
    ws_kpi['A2'] = f"Alamat: {company.get('address', '')} | Telp: {company.get('phone', '')} | Terakhir Diperbarui: {company.get('last_updated', '')}"
    ws_kpi['A2'].font = Font(name="Arial", size=9, italic=True, color="64748B")
    ws_kpi.append([])
    
    # Header Tabel KPI
    kpi_headers = ["Tahun", "Total Nota Masuk", "Total Nota Keluar (Selesai)", "Total Nota Cancel", "Completion Rate (%)", "Cancel Rate (%)", "Total Omset Servis (Rp)"]
    ws_kpi.append(kpi_headers)
    apply_header_styles(ws_kpi, ws_kpi.max_row, HEADER_FILL_NAVY)
    
    summaries = data.get('annual_summaries', {})
    years = sorted(list(summaries.keys()), reverse=True)
    
    for y in years:
        s = summaries[y]
        ws_kpi.append([
            int(y),
            s.get('total_nota_masuk', 0),
            s.get('total_nota_keluar', 0),
            s.get('total_nota_cancel', 0),
            f"{s.get('completion_rate', 0)}%",
            f"{s.get('cancel_rate', 0)}%",
            s.get('total_omset', 0)
        ])
        r = ws_kpi.max_row
        for col_idx in range(1, 8):
            cell = ws_kpi.cell(row=r, column=col_idx)
            cell.border = THIN_BORDER
            cell.font = REGULAR_FONT
            if col_idx in [1, 5, 6]:
                cell.alignment = Alignment(horizontal="center")
            elif col_idx in [2, 3, 4]:
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = '#,##0'
            elif col_idx == 7:
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = '"Rp "#,##0'
                
    ws_kpi.append([])
    ws_kpi.append(["Catatan Analisis Pertumbuhan Finansial & Operasional Multi-Tahun (2021–2026):"])
    ws_kpi[ws_kpi.max_row][0].font = DARK_BOLD_FONT
    
    s26 = summaries.get('2026', {})
    nota_comps = s26.get('growth_nota_comparisons', {})
    omset_comps = s26.get('growth_omset_comparisons', {})
    
    for k in ["1", "2", "3", "4", "5"]:
        if k in omset_comps and k in nota_comps:
            oc = omset_comps[k]
            nc = nota_comps[k]
            ws_kpi.append([f"- Komparasi {oc.get('label', '')}: Pertumbuhan Omset +{oc.get('percent', 0)}% (+Rp {oc.get('diff_omset', 0):,}) | Volume Nota Selesai +{nc.get('percent', 0)}% (+{nc.get('diff_nota', 0)} nota)"])
            ws_kpi[ws_kpi.max_row][0].font = REGULAR_FONT

    auto_fit_columns(ws_kpi)

    # -------------------------------------------------------------
    # Sheet 2: Komparasi Bulanan Multi-Tahun (2021 - 2026)
    # -------------------------------------------------------------
    ws_month = wb.create_sheet(title="Omset_dan_Nota_Multi_Tahun")
    ws_month.views.sheetView[0].showGridLines = True
    
    # Ambil list tahun dari available_years
    avail_years = sorted([int(y) for y in data.get('available_years', [2026, 2025, 2024, 2023, 2022, 2021])], reverse=True)
    
    total_cols = 1 + (len(avail_years) * 4)
    ws_month.merge_cells(start_row=1, start_column=1, end_row=1, end_column=total_cols)
    ws_month['A1'] = f"KOMPARASI OMSET DAN NOTA BULANAN MULTI-TAHUN ({min(avail_years)} - {max(avail_years)})"
    ws_month['A1'].font = TITLE_FONT
    ws_month.append([])
    
    # Susun header kolom: Bulan, [Omset YYYY...], [Masuk YYYY...], [Keluar YYYY...], [Cancel YYYY...]
    month_headers = ["Bulan"]
    for y in avail_years:
        month_headers.append(f"Omset {y} (Rp)")
    for y in avail_years:
        month_headers.append(f"Masuk {y}")
    for y in avail_years:
        month_headers.append(f"Keluar {y}")
    for y in avail_years:
        month_headers.append(f"Cancel {y}")
        
    ws_month.append(month_headers)
    apply_header_styles(ws_month, ws_month.max_row, HEADER_FILL_BLUE)
    
    m_data = data.get('monthly_data', {})
    
    for idx, month_name in enumerate(MONTHS_LIST):
        row_vals = [month_name]
        
        # Omset per tahun
        for y in avail_years:
            m_list = m_data.get(str(y), [])
            m_item = m_list[idx] if idx < len(m_list) else {}
            row_vals.append(m_item.get('omset', 0))
            
        # Nota Masuk per tahun
        for y in avail_years:
            m_list = m_data.get(str(y), [])
            m_item = m_list[idx] if idx < len(m_list) else {}
            row_vals.append(m_item.get('nota_masuk', 0))

        # Nota Keluar per tahun
        for y in avail_years:
            m_list = m_data.get(str(y), [])
            m_item = m_list[idx] if idx < len(m_list) else {}
            row_vals.append(m_item.get('nota_keluar', 0))

        # Nota Cancel per tahun
        for y in avail_years:
            m_list = m_data.get(str(y), [])
            m_item = m_list[idx] if idx < len(m_list) else {}
            row_vals.append(m_item.get('nota_cancel', 0))
            
        ws_month.append(row_vals)
        r = ws_month.max_row
        
        for col_idx in range(1, total_cols + 1):
            cell = ws_month.cell(row=r, column=col_idx)
            cell.border = THIN_BORDER
            cell.font = REGULAR_FONT
            if col_idx == 1:
                cell.alignment = Alignment(horizontal="left")
            elif col_idx <= 1 + len(avail_years):
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = '"Rp "#,##0'
            else:
                cell.alignment = Alignment(horizontal="right")
                cell.number_format = '#,##0'
                
    auto_fit_columns(ws_month)

    # -------------------------------------------------------------
    # Sheet 3: Divisi CCTV (Format: No, Tanggal, Bulan, Nama Project, Total Nilai Project, Omset Jasa)
    # -------------------------------------------------------------
    ws_cctv = wb.create_sheet(title="Divisi_CCTV")
    cctv_div = data.get('cctv_division') or data.get('project_division', {})
    projects = cctv_div.get('projects', [])
    populate_cctv_sheet(ws_cctv, projects, max_template_rows=max(52, len(projects)))
    
    wb.save(filepath)
    return filepath

def create_template_excel(filepath):
    """Membuat template kosong/berisi contoh 2021-2026 yang siap diisi pengguna."""
    wb = Workbook()
    
    # Template Sheet 1: Petunjuk
    ws_info = wb.active
    ws_info.title = "PETUNJUK_PENGISIAN"
    ws_info.merge_cells('A1:F1')
    ws_info['A1'] = "PANDUAN TEMPLATE IMPORT EXCEL MULTI-TAHUN - STARCOMP INDONESIA (CABANG RAJAWALI)"
    ws_info['A1'].font = TITLE_FONT
    
    instructions = [
        "1. File ini terdiri dari 2 sheet data yang dapat Anda modifikasi:",
        "   - 'Omset_dan_Nota_Multi_Tahun': Data bulanan untuk omset dan jumlah nota (2021 s/d 2026).",
        "   - 'Divisi_CCTV': Daftar project Divisi CCTV. Kolom 'Nama Project' HANYA memiliki 2 pilihan: 'PC & LAPTOP' atau 'CCTV & JARINGAN'.",
        "2. Jangan ubah nama sheet atau kata kunci tahun (2021, 2022, 2023, 2024, 2025, 2026) pada header kolom.",
        "3. Untuk nilai uang/rupiah, cukup masukkan angka murni (contoh: 55000000 untuk 55 juta), tanpa 'Rp' atau titik.",
        "4. Pada sheet 'Divisi_CCTV', tabel 'PERBANDINGAN NILAI PROJECT VS OMSET JASA' dilengkapi rumus otomatis (COUNTIFS/SUMIFS). Rumus akan langsung terhitung otomatis saat Anda mengisi data project di baris atas.",
        "5. Setelah selesai mengisi, simpan file dan upload melalui tombol 'Import Excel' di website STARCOMP INDONESIA.",
        "6. Seluruh angka perbandingan (1 s/d 5 tahun), grafik pertumbuhan, dan matriks rekapitulasi akan langsung diperbarui secara otomatis."
    ]
    for ins in instructions:
        ws_info.append([ins])
        ws_info[ws_info.max_row][0].font = REGULAR_FONT
        
    auto_fit_columns(ws_info)
    
    avail_years = [2026, 2025, 2024, 2023, 2022, 2021]
    
    # Template Sheet 2: Bulanan
    ws_m = wb.create_sheet(title="Omset_dan_Nota_Multi_Tahun")
    month_headers = ["Bulan"]
    for y in avail_years:
        month_headers.append(f"Omset {y}")
    for y in avail_years:
        month_headers.append(f"Masuk {y}")
    for y in avail_years:
        month_headers.append(f"Keluar {y}")
    for y in avail_years:
        month_headers.append(f"Cancel {y}")
    ws_m.append(month_headers)
    apply_header_styles(ws_m, 1, HEADER_FILL_BLUE)
    
    for m in MONTHS_LIST:
        row = [m]
        # Contoh omset: 70M down to 25M
        row.extend([70000000, 55000000, 42000000, 38000000, 32000000, 25000000])
        # Contoh nota masuk
        row.extend([175, 145, 115, 110, 100, 80])
        # Contoh nota keluar
        row.extend([165, 135, 107, 102, 92, 72])
        # Contoh nota cancel
        row.extend([6, 7, 6, 6, 5, 4])
        ws_m.append(row)
    auto_fit_columns(ws_m)

    # Template Sheet 3: Project CCTV (Format lengkap dengan rumus dinamis!)
    ws_p = wb.create_sheet(title="Divisi_CCTV")
    sample_prjs = [
        {"tanggal": "2026-06-04", "bulan": "Juni", "nama_project": "CCTV & JARINGAN", "total_nilai_project": 125000, "omset_jasa": 125000},
        {"tanggal": "2026-06-06", "bulan": "Juni", "nama_project": "PC & LAPTOP", "total_nilai_project": 200000, "omset_jasa": 200000},
        {"tanggal": "2026-07-01", "bulan": "Juli", "nama_project": "CCTV & JARINGAN", "total_nilai_project": 45000000, "omset_jasa": 12500000},
        {"tanggal": "2026-07-05", "bulan": "Juli", "nama_project": "PC & LAPTOP", "total_nilai_project": 16000000, "omset_jasa": 3800000}
    ]
    populate_cctv_sheet(ws_p, sample_prjs, max_template_rows=52)
    
    wb.save(filepath)
    return filepath

def import_from_excel(filepath, current_data):
    """
    Membaca file Excel yang diunggah secara dinamis mendeteksi semua kolom tahun (2021-2026 atau lainnya),
    memvalidasi nilainya, lalu menghasilkan struktur data dictionary yang siap disimpan.
    """
    try:
        wb = load_workbook(filename=filepath, data_only=True)
        updated = copy.deepcopy(current_data)
        
        # 1. Parse Monthly Data secara Dinamis
        monthly_sheet_candidates = [
            "Omset_dan_Nota_Multi_Tahun",
            "Omset_dan_Nota_6_Tahun",
            "Omset_dan_Nota_3_Tahun"
        ]
        target_m_sheet = None
        for name in monthly_sheet_candidates:
            if name in wb.sheetnames:
                target_m_sheet = wb[name]
                break
        if not target_m_sheet:
            for sname in wb.sheetnames:
                if "omset" in sname.lower() or "nota" in sname.lower():
                    target_m_sheet = wb[sname]
                    break

        if target_m_sheet:
            # Cari baris header yang memuat nama bulan atau omset
            header_row_idx = None
            headers = []
            for r_idx, row in enumerate(target_m_sheet.iter_rows(values_only=True), start=1):
                row_str = " ".join([str(c or '').lower() for c in row])
                if "bulan" in row_str or "omset" in row_str:
                    header_row_idx = r_idx
                    headers = [str(c or '').strip() for c in row]
                    break
            
            if header_row_idx and headers:
                # Petakan kolom ke tahun & metrik
                # Contoh header: 'Omset 2026 (Rp)', 'Masuk 2026', 'Keluar 2026', 'Cancel 2026'
                col_map = {} # { 2026: {'omset': col_idx, 'nota_masuk': col_idx, ...} }
                bulan_col_idx = 0
                
                for c_idx, h_text in enumerate(headers):
                    h_lower = h_text.lower()
                    if "bulan" in h_lower:
                        bulan_col_idx = c_idx
                        continue
                    
                    year_match = re.search(r'(20\d\d)', h_text)
                    if not year_match:
                        continue
                    year_val = int(year_match.group(1))
                    if year_val not in col_map:
                        col_map[year_val] = {}
                        
                    if "omset" in h_lower:
                        col_map[year_val]['omset'] = c_idx
                    elif "masuk" in h_lower:
                        col_map[year_val]['nota_masuk'] = c_idx
                    elif "keluar" in h_lower or "selesai" in h_lower:
                        col_map[year_val]['nota_keluar'] = c_idx
                    elif "cancel" in h_lower:
                        col_map[year_val]['nota_cancel'] = c_idx

                if col_map:
                    parsed_monthly = {str(y): [] for y in col_map.keys()}
                    
                    for row in target_m_sheet.iter_rows(min_row=header_row_idx + 1, values_only=True):
                        if not row or len(row) <= bulan_col_idx:
                            continue
                        m_name = str(row[bulan_col_idx] or '').strip()
                        if not m_name or m_name.lower() not in VALID_MONTHS:
                            continue
                        
                        m_title = m_name.capitalize()
                        for y, mapping in col_map.items():
                            o_idx = mapping.get('omset')
                            m_idx = mapping.get('nota_masuk')
                            k_idx = mapping.get('nota_keluar')
                            c_idx = mapping.get('nota_cancel')
                            
                            parsed_monthly[str(y)].append({
                                "month": m_title,
                                "omset": safe_int(row[o_idx]) if o_idx is not None and o_idx < len(row) else 0,
                                "nota_masuk": safe_int(row[m_idx]) if m_idx is not None and m_idx < len(row) else 0,
                                "nota_keluar": safe_int(row[k_idx]) if k_idx is not None and k_idx < len(row) else 0,
                                "nota_cancel": safe_int(row[c_idx]) if c_idx is not None and c_idx < len(row) else 0
                            })
                            
                    if 'monthly_data' not in updated:
                        updated['monthly_data'] = {}
                        
                    for y_str, m_list in parsed_monthly.items():
                        if m_list:
                            updated['monthly_data'][y_str] = m_list
                            
                    # Update available_years
                    all_detected_years = sorted([int(y) for y in updated['monthly_data'].keys()], reverse=True)
                    if all_detected_years:
                        updated['available_years'] = all_detected_years

        # 2. Parse Performa Teknisi
        tech_sheet_name = None
        for sname in ["Performa_Teknisi", "Teknisi"]:
            if sname in wb.sheetnames:
                tech_sheet_name = sname
                break
        if not tech_sheet_name:
            for sname in wb.sheetnames:
                if "teknisi" in sname.lower():
                    tech_sheet_name = sname
                    break

        if tech_sheet_name:
            ws_tech = wb[tech_sheet_name]
            new_techs = []
            for row in ws_tech.iter_rows(min_row=2, values_only=True):
                if not row or len(row) < 3:
                    continue
                t_id = str(row[0] or '').strip()
                t_name = str(row[1] or '').strip()
                if not t_id or not t_name or 'id' in t_id.lower() or 'nama' in t_name.lower():
                    continue
                new_techs.append({
                    "id": t_id,
                    "name": t_name,
                    "specialty": str(row[2] or '-').strip(),
                    "tier": str(row[3] or 'Teknisi').strip(),
                    "nota_masuk": safe_int(row[4]),
                    "nota_keluar": safe_int(row[5]),
                    "nota_cancel": safe_int(row[6]),
                    "omset_jasa": safe_int(row[8]) if len(row) > 8 else 0,
                    "avg_days": safe_float(row[9]) if len(row) > 9 else 1.8,
                    "rating": safe_float(row[10]) if len(row) > 10 else 4.8,
                    "status": str(row[11] or 'Aktif').strip() if len(row) > 11 else 'Aktif'
                })
            if new_techs:
                updated['technicians'] = new_techs

        # 3. Parse Projects (Divisi CCTV)
        prj_sheet_name = None
        for sname in ["Divisi_CCTV", "Divisi_CCTV_dan_Jaringan", "Project_CCTV_dan_Jaringan", "Projects", "CCTV"]:
            if sname in wb.sheetnames:
                prj_sheet_name = sname
                break
        if not prj_sheet_name:
            for sname in wb.sheetnames:
                if "cctv" in sname.lower() or "project" in sname.lower() or "jaringan" in sname.lower():
                    prj_sheet_name = sname
                    break

        if prj_sheet_name:
            ws_p = wb[prj_sheet_name]
            rows_data = list(ws_p.iter_rows(values_only=True))
            if rows_data and len(rows_data) > 1:
                # Cari baris header tabel yang sebenarnya (lewati judul sheet baris 1-2)
                header_row_idx = None
                for r_i, r_val in enumerate(rows_data[:8]):
                    non_empty = [c for c in r_val if str(c or '').strip()]
                    if len(non_empty) < 3:
                        continue
                    row_str = " ".join([str(c or '').lower() for c in r_val])
                    if ('project' in row_str or 'klien' in row_str or 'nama' in row_str) and ('nilai' in row_str or 'omset' in row_str or 'harga' in row_str or 'jasa' in row_str):
                        header_row_idx = r_i
                        break

                if header_row_idx is not None:
                    header_cols = [str(c or '').strip().lower() for c in rows_data[header_row_idx]]

                    def get_col(keywords, exclude=None, default_i=None):
                        for idx, h in enumerate(header_cols):
                            if exclude and any(ex in h for ex in exclude):
                                continue
                            if any(k in h for k in keywords):
                                return idx
                        return default_i if default_i is not None and default_i < len(header_cols) else None

                    c_date = get_col(['tanggal', 'tgl', 'date', 'waktu'], default_i=1)
                    c_bulan = get_col(['bulan', 'month'], default_i=2)
                    c_name = get_col(['nama project', 'project', 'kategori', 'klien', 'client', 'nama'], exclude=['nilai', 'omset', 'harga', 'jasa'], default_i=3)
                    c_val = get_col(['total nilai project', 'nilai project', 'total nilai', 'kontrak', 'harga', 'nilai', 'total'], exclude=['omset', 'jasa'], default_i=4)
                    c_tomset = get_col(['omset jasa yang didapatkan', 'omset jasa', 'omset teknisi', 'jasa teknisi', 'fee', 'omset', 'jasa'], exclude=['total nilai'], default_i=5)

                    new_projects = []
                    for row in rows_data[header_row_idx + 1:]:
                        if not row:
                            continue
                        first_c = str(row[0] or '').strip().lower()
                        row_str = " ".join([str(c or '').lower() for c in row])

                        # Hentikan pembacaan jika mencapai baris TOTAL, SUBTOTAL, atau tabel perbandingan/rekap
                        if any(first_c.startswith(k) for k in ['total', 'subtotal', 'grand total', 'jumlah']) or first_c in ['total', 'subtotal', 'grand total', 'jumlah', 'ringkasan']:
                            break
                        if any(term in row_str for term in ['perbandingan nilai project', 'kategori project', 'jumlah project', 'total semua kategori', 'subtotal pc & laptop', 'subtotal cctv & jaringan']):
                            break
                        if row_str.startswith('total') or row_str.startswith('subtotal'):
                            break

                        val_raw = row[c_val] if c_val is not None and c_val < len(row) else 0
                        oms_raw = row[c_tomset] if c_tomset is not None and c_tomset < len(row) else None
                        name_raw = str(row[c_name] if c_name is not None and c_name < len(row) else '').strip()
                        raw_bulan = str(row[c_bulan] if c_bulan is not None and c_bulan < len(row) else '').strip()

                        # Jika kolom bulan berisi kategori, ini adalah baris tabel perbandingan bulanan
                        if raw_bulan.lower() in ['pc & laptop', 'cctv & jaringan', 'kategori project', 'kategori']:
                            break

                        val_num = safe_int(val_raw)
                        if oms_raw is not None and str(oms_raw).strip() != '':
                            t_omset_num = safe_int(oms_raw)
                        else:
                            t_omset_num = round(val_num * 0.38)

                        # Jangan baca baris total/rekap sebagai data project
                        lower_name = name_raw.lower()
                        if lower_name in ['', 'none', '-', 'null']:
                            continue
                        if lower_name in ['total', 'subtotal', 'grand total', 'nama', 'nama project', 'no', 'ringkasan', 'klien', 'kategori project', 'jumlah', 'jumlah project', 'perbandingan']:
                            continue
                        if lower_name.startswith('total') or lower_name.startswith('subtotal') or lower_name.startswith('jumlah'):
                            break
                        if name_raw.isdigit():
                            continue

                        import data_manager
                        if lower_name in ['pc&laptop', 'pc & laptop', 'pc/laptop', 'pc', 'laptop', 'pc & lap']:
                            p_name = 'PC & LAPTOP'
                        elif lower_name in ['cctv&jaringan', 'cctv & jaringan', 'cctv&jarigan', 'cctv', 'jaringan', 'cctv & jarigan']:
                            p_name = 'CCTV & JARINGAN'
                        else:
                            p_name = name_raw

                        raw_date = row[c_date] if c_date is not None and c_date < len(row) else None
                        if hasattr(raw_date, 'strftime'):
                            p_date = raw_date.strftime('%Y-%m-%d')
                        else:
                            p_date = str(raw_date or '').strip()
                        if not p_date or p_date.lower() in ['tanggal', 'date', 'none']:
                            from datetime import datetime
                            p_date = datetime.now().strftime('%Y-%m-%d')

                        if raw_bulan.lower() in [m.lower() for m in MONTHS_LIST]:
                            p_bulan = raw_bulan.capitalize()
                        else:
                            p_bulan = data_manager.get_bulan_indonesia(p_date)

                        new_projects.append({
                            "id": f"CCTV-{len(new_projects)+1:02d}",
                            "tanggal": p_date,
                            "bulan": p_bulan or "Lainnya",
                            "nama_project": p_name,
                            "total_nilai_project": val_num,
                            "omset_jasa": t_omset_num
                        })

                    if new_projects:
                        if 'cctv_division' not in updated:
                            updated['cctv_division'] = {}
                        updated['cctv_division']['projects'] = new_projects
                        if 'project_division' not in updated:
                            updated['project_division'] = {}
                        updated['project_division']['projects'] = new_projects

        # Enrich calculations
        import data_manager
        enriched = data_manager.enrich_data_calculations(updated)
        return enriched, "Data berhasil diimpor dari Excel dan seluruh kalkulasi multi-tahun berhasil diperbarui!"
    except Exception as e:
        return None, f"Kesalahan saat membaca Excel: {str(e)}"
