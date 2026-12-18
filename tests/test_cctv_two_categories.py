import os
import sys
import unittest
import json
import io

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import data_manager
import excel_handler
import spreadsheet_sync


class TestCctvTwoCategories(unittest.TestCase):
    """
    Test suite komprehensif untuk memastikan divisi CCTV hanya memiliki 2 pilihan nama project:
    1. 'PC & LAPTOP' (alias: pc&laptop, pc/laptop, pc, laptop)
    2. 'CCTV & JARINGAN' (alias: cctv&jaringan, cctv&jarigan, cctv, jaringan)
    Serta perbandingan nilai project vs omset jasa hanya menampilkan 2 pilihan tersebut dan per bulan.
    """

    def setUp(self):
        self.sample_data = {
            "available_years": [2026],
            "current_year": 2026,
            "monthly_data": {
                "2026": [
                    {"month": "Juni", "omset": 50000000, "nota_masuk": 100, "nota_keluar": 95, "nota_cancel": 5},
                    {"month": "Juli", "omset": 60000000, "nota_masuk": 120, "nota_keluar": 110, "nota_cancel": 10}
                ]
            },
            "technicians": [
                {"id": "T01", "name": "Budi", "omset_jasa": 40000000},
                {"id": "T02", "name": "Doni", "omset_jasa": 50000000}
            ],
            "cctv_division": {
                "division_name": "Divisi CCTV",
                "projects": [
                    {
                        "id": "CCTV-01",
                        "tanggal": "2026-06-04",
                        "bulan": "Juni",
                        "nama_project": "cctv&jaringan",
                        "total_nilai_project": 10000000,
                        "omset_jasa": 3000000
                    },
                    {
                        "id": "CCTV-02",
                        "tanggal": "2026-06-06",
                        "bulan": "Juni",
                        "nama_project": "pc&laptop",
                        "total_nilai_project": 5000000,
                        "omset_jasa": 2000000
                    },
                    {
                        "id": "CCTV-03",
                        "tanggal": "2026-07-01",
                        "bulan": "Juli",
                        "nama_project": "CCTV & JARINGAN",
                        "total_nilai_project": 20000000,
                        "omset_jasa": 6000000
                    },
                    {
                        "id": "CCTV-04",
                        "tanggal": "2026-07-05",
                        "bulan": "Juli",
                        "nama_project": "PC/LAPTOP",
                        "total_nilai_project": 8000000,
                        "omset_jasa": 2500000
                    }
                ]
            }
        }

    def test_01_normalization_to_two_categories(self):
        """Uji normalisasi alias nama project ke 2 kategori resmi."""
        self.assertEqual(data_manager.normalize_project_category("pc&laptop"), "PC & LAPTOP")
        self.assertEqual(data_manager.normalize_project_category("PC/LAPTOP"), "PC & LAPTOP")
        self.assertEqual(data_manager.normalize_project_category("laptop kantor"), "PC & LAPTOP")
        self.assertEqual(data_manager.normalize_project_category("cctv&jarigan"), "CCTV & JARINGAN")
        self.assertEqual(data_manager.normalize_project_category("cctv & jaringan"), "CCTV & JARINGAN")
        self.assertEqual(data_manager.normalize_project_category("instalasi jaringan lan"), "CCTV & JARINGAN")
        self.assertEqual(data_manager.normalize_project_category(""), "CCTV & JARINGAN")

    def test_02_enrichment_monthly_and_category_breakdown(self):
        """Uji kalkulasi perbandingan nilai project vs omset jasa per bulan dan 2 kategori."""
        enriched = data_manager.enrich_data_calculations(self.sample_data)
        kpi = enriched["cctv_division"]["kpi"]

        # Verifikasi allowed_project_names
        self.assertIn("allowed_project_names", kpi)
        self.assertEqual(kpi["allowed_project_names"], ["PC & LAPTOP", "CCTV & JARINGAN"])

        # Verifikasi monthly_category_breakdown
        self.assertIn("monthly_category_breakdown", kpi)
        m_break = kpi["monthly_category_breakdown"]
        self.assertIn("Juni", m_break)
        self.assertIn("Juli", m_break)

        # Bulan Juni
        juni_pc = m_break["Juni"]["PC & LAPTOP"]
        self.assertEqual(juni_pc["count"], 1)
        self.assertEqual(juni_pc["total_nilai_project"], 5000000)
        self.assertEqual(juni_pc["omset_jasa"], 2000000)
        self.assertEqual(juni_pc["rasio_jasa"], 40.0)

        juni_cctv = m_break["Juni"]["CCTV & JARINGAN"]
        self.assertEqual(juni_cctv["count"], 1)
        self.assertEqual(juni_cctv["total_nilai_project"], 10000000)
        self.assertEqual(juni_cctv["omset_jasa"], 3000000)
        self.assertEqual(juni_cctv["rasio_jasa"], 30.0)

        # Bulan Juli
        juli_pc = m_break["Juli"]["PC & LAPTOP"]
        self.assertEqual(juli_pc["count"], 1)
        self.assertEqual(juli_pc["total_nilai_project"], 8000000)
        self.assertEqual(juli_pc["omset_jasa"], 2500000)

        juli_cctv = m_break["Juli"]["CCTV & JARINGAN"]
        self.assertEqual(juli_cctv["count"], 1)
        self.assertEqual(juli_cctv["total_nilai_project"], 20000000)
        self.assertEqual(juli_cctv["omset_jasa"], 6000000)

        # Category Totals
        self.assertIn("category_totals", kpi)
        c_totals = kpi["category_totals"]
        self.assertEqual(c_totals["PC & LAPTOP"]["total_nilai_project"], 13000000)
        self.assertEqual(c_totals["PC & LAPTOP"]["omset_jasa"], 4500000)
        self.assertEqual(c_totals["CCTV & JARINGAN"]["total_nilai_project"], 30000000)
        self.assertEqual(c_totals["CCTV & JARINGAN"]["omset_jasa"], 9000000)

    def test_03_excel_export_has_data_validation_and_comparison_table(self):
        """Uji bahwa file Excel yang diexport memiliki DataValidation 2 pilihan dan tabel perbandingan per bulan."""
        from openpyxl import load_workbook

        enriched = data_manager.enrich_data_calculations(self.sample_data)
        bio = io.BytesIO()
        excel_handler.export_to_excel(enriched, bio)
        bio.seek(0)

        wb = load_workbook(bio)
        self.assertIn("Divisi_CCTV", wb.sheetnames)
        ws = wb["Divisi_CCTV"]

        # Verifikasi Data Validation
        self.assertGreaterEqual(len(ws.data_validations.dataValidation), 1)
        dv = ws.data_validations.dataValidation[0]
        self.assertIn("PC & LAPTOP", dv.formula1)
        self.assertIn("CCTV & JARINGAN", dv.formula1)

        # Verifikasi Tabel Perbandingan Nilai Project vs Omset Jasa per Bulan
        found_comparison_title = False
        found_comparison_headers = False
        for row in ws.iter_rows(values_only=True):
            if any(cell and "PERBANDINGAN NILAI PROJECT VS OMSET JASA" in str(cell) for cell in row):
                found_comparison_title = True
            if row and row[1] == "Bulan" and row[2] == "Kategori Project":
                found_comparison_headers = True

        self.assertTrue(found_comparison_title, "Judul tabel perbandingan tidak ditemukan di Excel")
        self.assertTrue(found_comparison_headers, "Header tabel perbandingan tidak ditemukan di Excel")

    def test_04_excel_template_two_categories_and_validation(self):
        """Uji bahwa template Excel memiliki validasi 2 pilihan dan contoh sesuai 2 kategori."""
        from openpyxl import load_workbook

        bio = io.BytesIO()
        excel_handler.create_template_excel(bio)
        bio.seek(0)

        wb = load_workbook(bio)
        self.assertIn("Divisi_CCTV", wb.sheetnames)
        ws_p = wb["Divisi_CCTV"]

        # Cek Data Validation
        self.assertGreaterEqual(len(ws_p.data_validations.dataValidation), 1)
        dv = ws_p.data_validations.dataValidation[0]
        self.assertIn("PC & LAPTOP", dv.formula1)
        self.assertIn("CCTV & JARINGAN", dv.formula1)

        # Cek sample data
        sample_names = []
        for row in ws_p.iter_rows(min_row=2, values_only=True):
            if not row or not any(row):
                continue
            if row[0] in ["TOTAL", "SUBTOTAL"] or "PERBANDINGAN" in str(row[0]):
                break
            for val in [row[3] if len(row) > 3 else None, row[1] if len(row) > 1 else None]:
                if val in ["PC & LAPTOP", "CCTV & JARINGAN"]:
                    sample_names.append(val)
                    break
        self.assertGreater(len(sample_names), 0)
        for name in sample_names:
            self.assertIn(name, ["PC & LAPTOP", "CCTV & JARINGAN"])

    def test_05_excel_import_maps_to_two_categories(self):
        """Uji bahwa import data Excel memetakan nama project ke salah satu dari 2 pilihan."""
        enriched = data_manager.enrich_data_calculations(self.sample_data)
        bio = io.BytesIO()
        excel_handler.create_template_excel(bio)
        bio.seek(0)

        imported_data, msg = excel_handler.import_from_excel(bio, enriched)
        self.assertIsNotNone(imported_data)
        for p in imported_data["cctv_division"]["projects"]:
            self.assertIn(p["nama_project"], ["PC & LAPTOP", "CCTV & JARINGAN"])

    def test_06_current_report_data_json_integrity(self):
        """Verifikasi bahwa file data aktual data/report_data.json hanya memiliki 2 kategori untuk Divisi CCTV."""
        data = data_manager.get_data()
        projects = data.get("cctv_division", {}).get("projects", [])
        self.assertGreater(len(projects), 0)

        for p in projects:
            self.assertIn(p["nama_project"], ["PC & LAPTOP", "CCTV & JARINGAN"])


    def test_07_parse_cctv_rows_ignores_totals_and_comparison_table(self):
        """Uji bahwa parse_cctv_rows mengabaikan baris TOTAL dan tabel perbandingan bulanan sehingga tidak terjadi double count."""
        headers = ['No', 'Tanggal', 'Bulan', 'Nama Project', 'Total Nilai Project (Rp)', 'Omset Jasa yang Didapatkan (Rp)']
        sample_rows = [
            ['No', 'Tanggal', 'Bulan', 'Nama Project', 'Total Nilai Project (Rp)', 'Omset Jasa yang Didapatkan (Rp)'],
            ['1', '2026-06-04', 'Juni', 'CCTV & JARINGAN', '10000000', '3000000'],
            ['2', '2026-06-06', 'Juni', 'PC & LAPTOP', '5000000', '2000000'],
            ['TOTAL', '', '', '', '15000000', '5000000'],
            [''],
            ['PERBANDINGAN NILAI PROJECT VS OMSET JASA (PER BULAN & KATEGORI)'],
            ['No', 'Bulan', 'Kategori Project', 'Jumlah Project', 'Total Nilai Project (Rp)', 'Omset Jasa yang Didapatkan (Rp)', 'Rasio Jasa (%)'],
            ['1', 'Januari', 'PC & LAPTOP', '0', '0', '0', '0.0%'],
            ['2', 'Juni', 'PC & LAPTOP', '1', '5000000', '2000000', '40.0%'],
            ['SUBTOTAL', 'Semua Bulan', 'PC & LAPTOP', '1', '5000000', '2000000', '40.0%'],
            ['TOTAL SEMUA KATEGORI', '', '', '2', '15000000', '5000000', '33.3%']
        ]

        prjs = spreadsheet_sync.parse_cctv_rows(sample_rows, 0, headers)
        self.assertEqual(len(prjs), 2, f'Harus hanya mem-parse 2 project nyata, tapi mendapatkan {len(prjs)}')
        self.assertEqual(prjs[0]['nama_project'], 'CCTV & JARINGAN')
        self.assertEqual(prjs[1]['nama_project'], 'PC & LAPTOP')
        total_val = sum(p['total_nilai_project'] for p in prjs)
        total_omset = sum(p['omset_jasa'] for p in prjs)
        self.assertEqual(total_val, 15000000)
        self.assertEqual(total_omset, 5000000)

    def test_08_no_double_counting_in_enrichment(self):
        """Uji bahwa enrich_data_calculations membersihkan artefak totalan sehingga tidak menduplikasi nilai project."""
        raw_dirty = [
            {'id': 'CCTV-01', 'tanggal': '4', 'bulan': 'Juni', 'nama_project': 'CCTV & JARINGAN', 'total_nilai_project': 10000000, 'omset_jasa': 3000000},
            {'id': 'CCTV-02', 'tanggal': 'Bulan', 'bulan': 'Kategori Project', 'nama_project': 'Jumlah Project', 'total_nilai_project': 0, 'omset_jasa': 0},
            {'id': 'CCTV-03', 'tanggal': 'Juni', 'bulan': 'CCTV & JARINGAN', 'nama_project': '1', 'total_nilai_project': 10000000, 'omset_jasa': 3000000},
            {'id': 'CCTV-04', 'tanggal': 'Semua Bulan', 'bulan': 'PC & LAPTOP', 'nama_project': 'TOTAL', 'total_nilai_project': 10000000, 'omset_jasa': 3000000}
        ]
        test_payload = {
            'cctv_division': {'projects': raw_dirty}
        }
        enriched = data_manager.enrich_data_calculations(test_payload)
        cleaned = enriched['cctv_division']['projects']
        self.assertEqual(len(cleaned), 1, f'Hanya 1 project riil yang harus bertahan, ditemukan {len(cleaned)}')
        self.assertEqual(cleaned[0]['total_nilai_project'], 10000000)
        self.assertEqual(cleaned[0]['omset_jasa'], 3000000)


if __name__ == "__main__":
    unittest.main()
