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


class TestCctvDivisionFormat(unittest.TestCase):
    def setUp(self):
        self.raw_test_data = {
            "available_years": [2026, 2025, 2024],
            "current_year": 2026,
            "monthly_data": {
                "2026": [
                    {"month": "Januari", "omset": 500000000, "nota_masuk": 100, "nota_keluar": 95, "nota_cancel": 5}
                ]
            },
            "technicians": [
                {"id": "T01", "name": "Budi", "omset_jasa": 50000000},
                {"id": "T02", "name": "Doni", "omset_jasa": 50000000}
            ],
            "cctv_division": {
                "division_name": "Divisi CCTV",
                "projects": [
                    {
                        "id": "CCTV-01",
                        "nama_project": "Pengadaan & Pemasangan CCTV RSUD",
                        "total_nilai_project": 40000000,
                        "omset_jasa": 16000000,
                        "extra_unwanted_field": "ShouldBeRemoved",
                        "scope": "Not needed",
                        "pic_technician": "Ignore",
                        "status": "Selesai"
                    },
                    {
                        "id": "CCTV-02",
                        "nama_project": "Instalasi CCTV Gudang Logistik",
                        "total_nilai_project": 25000000,
                        "omset_jasa": 10000000
                    }
                ]
            }
        }

    def test_01_normalization_strictly_preserves_only_required_fields(self):
        """Verifikasi bahwa data normalisasi mencantumkan id, tanggal, bulan, nama_project, total_nilai_project, dan omset_jasa."""
        enriched = data_manager.enrich_data_calculations(self.raw_test_data)
        self.assertIn("cctv_division", enriched)
        cctv = enriched["cctv_division"]
        projects = cctv.get("projects", [])
        self.assertEqual(len(projects), 2)

        for p in projects:
            self.assertEqual(
                set(p.keys()),
                {"id", "tanggal", "bulan", "nama_project", "total_nilai_project", "omset_jasa"},
                f"Project {p} contains unexpected keys"
            )

        p1 = projects[0]
        self.assertEqual(p1["nama_project"], "Pengadaan & Pemasangan CCTV RSUD")
        self.assertEqual(p1["total_nilai_project"], 40000000)
        self.assertEqual(p1["omset_jasa"], 16000000)
        self.assertIn("tanggal", p1)
        self.assertIn("bulan", p1)

    def test_02_kpi_calculations_for_cctv_division(self):
        """Verifikasi kalkulasi KPI Divisi CCTV (jumlah project, total nilai, omset jasa, % kontribusi, monthly breakdown)."""
        enriched = data_manager.enrich_data_calculations(self.raw_test_data)
        kpi = enriched["cctv_division"]["kpi"]

        self.assertEqual(kpi["total_projects"], 2)
        self.assertEqual(kpi["total_nilai_project"], 65000000)
        self.assertEqual(kpi["total_omset_jasa"], 26000000)

        # Total teknisi omset = 100,000,000 -> 26,000,000 is 26.0%
        self.assertEqual(kpi["pct_tech_omset_contribution"], 26.0)
        # Store omset = 500,000,000 -> 26,000,000 is 5.2%
        self.assertEqual(kpi["pct_store_omset_contribution"], 5.2)
        self.assertIn("monthly_breakdown", kpi)

    def test_03_excel_export_and_template(self):
        """Verifikasi Excel Export dan Template menghasilkan sheet Divisi_CCTV dengan kolom tanggal dan bulan."""
        enriched = data_manager.enrich_data_calculations(self.raw_test_data)

        # 1. Export Excel
        bio_export = io.BytesIO()
        excel_handler.export_to_excel(enriched, bio_export)
        self.assertGreater(len(bio_export.getvalue()), 1000)

        # 2. Template Excel
        bio_tpl = io.BytesIO()
        excel_handler.create_template_excel(bio_tpl)
        self.assertGreater(len(bio_tpl.getvalue()), 1000)

        # 3. Import from Template
        bio_tpl.seek(0)
        imported_data, msg = excel_handler.import_from_excel(bio_tpl, enriched)
        self.assertIsNotNone(imported_data)
        imported_cctv = imported_data["cctv_division"]["projects"]
        self.assertGreaterEqual(len(imported_cctv), 1)

        for p in imported_cctv:
            self.assertEqual(
                set(p.keys()),
                {"id", "tanggal", "bulan", "nama_project", "total_nilai_project", "omset_jasa"}
            )
            self.assertGreater(len(p["nama_project"]), 0)
            self.assertGreater(p["total_nilai_project"], 0)
            self.assertGreater(p["omset_jasa"], 0)
            self.assertGreater(len(p["tanggal"]), 0)
            self.assertGreater(len(p["bulan"]), 0)

    def test_04_backward_compatibility_aliases(self):
        """Verifikasi backward compatibility alias project_division menunjuk ke cctv_division."""
        enriched = data_manager.enrich_data_calculations(self.raw_test_data)
        self.assertIn("project_division", enriched)
        self.assertEqual(
            enriched["project_division"]["projects"],
            enriched["cctv_division"]["projects"]
        )


if __name__ == "__main__":
    unittest.main()
