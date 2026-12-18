import unittest
import os
import json
from unittest.mock import patch, MagicMock
import spreadsheet_sync
import data_manager


class TestGoogleSheetsSync(unittest.TestCase):

    def setUp(self):
        self.default_data = data_manager.get_default_data()

    def test_extract_sheet_info(self):
        # 1. Standard URL
        url1 = "https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit?usp=sharing"
        sid, gid, is_pub = spreadsheet_sync.extract_sheet_info(url1)
        self.assertEqual(sid, "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
        self.assertIsNone(gid)
        self.assertFalse(is_pub)

        # 2. Standard URL with GID
        url2 = "https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit#gid=123456"
        sid, gid, is_pub = spreadsheet_sync.extract_sheet_info(url2)
        self.assertEqual(sid, "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
        self.assertEqual(gid, "123456")
        self.assertFalse(is_pub)

        # 3. Multi-account URL (/u/0/)
        url3 = "https://docs.google.com/spreadsheets/u/0/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit"
        sid, gid, is_pub = spreadsheet_sync.extract_sheet_info(url3)
        self.assertEqual(sid, "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
        self.assertFalse(is_pub)

        # 4. Published to Web link
        url4 = "https://docs.google.com/spreadsheets/d/e/2PACX-1vR8abc_xyz-123456789/pubhtml?gid=987"
        sid, gid, is_pub = spreadsheet_sync.extract_sheet_info(url4)
        self.assertEqual(sid, "2PACX-1vR8abc_xyz-123456789")
        self.assertEqual(gid, "987")
        self.assertTrue(is_pub)

        # 5. Raw ID string
        url5 = "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms"
        sid, gid, is_pub = spreadsheet_sync.extract_sheet_info(url5)
        self.assertEqual(sid, "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms")
        self.assertFalse(is_pub)

        # 6. Invalid input
        self.assertEqual(spreadsheet_sync.extract_sheet_info(""), (None, None, False))
        self.assertEqual(spreadsheet_sync.extract_sheet_info(None), (None, None, False))

    def test_find_header_row_with_title_offset(self):
        # Format exported from Excel: Row 0 is Title, Row 1 is Blank, Row 2 is Headers
        rows_cctv = [
            ['DIVISI CCTV: LAPORAN PROJECT, TOTAL NILAI PROJECT & OMSET JASA', '', '', '', '', ''],
            ['', '', '', '', '', ''],
            ['No', 'Tanggal', 'Bulan', 'Nama Project', 'Total Nilai Project (Rp)', 'Omset Jasa yang Didapatkan (Rp)'],
            ['1', '2026-01-15', 'Januari', 'CCTV RSUD', '45000000', '18000000']
        ]
        idx, headers = spreadsheet_sync.find_header_row(rows_cctv, 'cctv')
        self.assertEqual(idx, 2)
        self.assertIn('nama project', headers)
        self.assertIn('total nilai project (rp)', headers)

        rows_monthly = [
            ['KOMPARASI OMSET DAN NOTA BULANAN MULTI-TAHUN (2021 - 2026)', '', ''],
            ['', '', ''],
            ['Bulan', 'Omset 2026 (Rp)', 'Omset 2025 (Rp)', 'Masuk 2026', 'Keluar 2026', 'Cancel 2026'],
            ['Januari', '84778000', '85570000', '426', '397', '45']
        ]
        idx_m, headers_m = spreadsheet_sync.find_header_row(rows_monthly, 'monthly')
        self.assertEqual(idx_m, 2)
        self.assertIn('bulan', headers_m)

    def test_find_header_row_rejects_unrelated_sheet(self):
        # A student list sheet or random sheet
        rows_random = [
            ['Student Name', 'Gender', 'Class Level', 'Home State', 'Major', 'Activity'],
            ['Alexandra', 'Female', 'Senior', 'CA', 'English', 'Drama Club'],
            ['Andrew', 'Male', 'Junior', 'WA', 'History', 'Soccer']
        ]
        idx_c, _ = spreadsheet_sync.find_header_row(rows_random, 'cctv')
        self.assertIsNone(idx_c, "Unrelated sheet must NOT be detected as CCTV")

        idx_m, _ = spreadsheet_sync.find_header_row(rows_random, 'monthly')
        self.assertIsNone(idx_m, "Unrelated sheet must NOT be detected as Monthly")

    def test_parse_cctv_rows(self):
        rows = [
            ['DIVISI CCTV', '', '', '', '', ''],
            ['', '', '', '', '', ''],
            ['No', 'Tanggal', 'Bulan', 'Nama Project', 'Total Nilai Project (Rp)', 'Omset Jasa yang Didapatkan (Rp)'],
            ['1', '2026-01-15', 'Januari', 'Pengadaan CCTV RSUD Rajawali', '45.000.000', '18.000.000'],
            ['2', '2026-02-10', 'Februari', 'Instalasi CCTV Gudang', '32.000.000', '12.500.000'],
            ['Total', '', '', 'Total', '77.000.000', '30.500.000']  # Summary row should be ignored
        ]
        idx, headers = spreadsheet_sync.find_header_row(rows, 'cctv')
        prjs = spreadsheet_sync.parse_cctv_rows(rows, idx, headers)

        self.assertEqual(len(prjs), 2)
        self.assertEqual(prjs[0]['id'], 'CCTV-01')
        self.assertEqual(prjs[0]['nama_project'], 'Pengadaan CCTV RSUD Rajawali')
        self.assertEqual(prjs[0]['tanggal'], '2026-01-15')
        self.assertEqual(prjs[0]['bulan'], 'Januari')
        self.assertEqual(prjs[0]['total_nilai_project'], 45000000)
        self.assertEqual(prjs[0]['omset_jasa'], 18000000)

        self.assertEqual(prjs[1]['id'], 'CCTV-02')
        self.assertEqual(prjs[1]['nama_project'], 'Instalasi CCTV Gudang')
        self.assertEqual(prjs[1]['total_nilai_project'], 32000000)
        self.assertEqual(prjs[1]['omset_jasa'], 12500000)

    def test_parse_monthly_rows(self):
        rows = [
            ['KOMPARASI OMSET', '', '', '', '', ''],
            ['', '', '', '', '', ''],
            ['Bulan', 'Omset 2026 (Rp)', 'Omset 2025 (Rp)', 'Masuk 2026', 'Keluar 2026', 'Cancel 2026'],
            ['Januari', '84.778.000', '85.570.000', '426', '397', '45'],
            ['Februari', '80.931.000', '68.010.000', '360', '394', '54']
        ]
        idx, headers = spreadsheet_sync.find_header_row(rows, 'monthly')
        parsed = spreadsheet_sync.parse_monthly_rows(rows, idx, headers)

        self.assertIn('2026', parsed)
        self.assertIn('2025', parsed)
        self.assertEqual(len(parsed['2026']), 2)
        self.assertEqual(parsed['2026'][0]['month'], 'Januari')
        self.assertEqual(parsed['2026'][0]['omset'], 84778000)
        self.assertEqual(parsed['2026'][0]['nota_masuk'], 426)
        self.assertEqual(parsed['2026'][0]['nota_keluar'], 397)
        self.assertEqual(parsed['2026'][0]['nota_cancel'], 45)

    @patch('spreadsheet_sync.fetch_sheet_csv')
    @patch('spreadsheet_sync.get_sheet_tabs')
    def test_sync_from_google_sheets_success(self, mock_tabs, mock_fetch):
        # Mock tabs discovery
        mock_tabs.return_value = [
            {'name': 'Omset_dan_Nota_Multi_Tahun', 'gid': '100'},
            {'name': 'Divisi_CCTV', 'gid': '200'}
        ]

        def fetch_side_effect(sheet_id, sheet_name=None, gid=None, is_published=False, timeout=8):
            if gid == '100' or sheet_name == 'Omset_dan_Nota_Multi_Tahun':
                return [
                    ['TITLE', '', '', '', '', ''],
                    ['', '', '', '', '', ''],
                    ['Bulan', 'Omset 2026 (Rp)', 'Masuk 2026', 'Keluar 2026', 'Cancel 2026'],
                    ['Januari', '84778000', '426', '397', '45'],
                    ['Februari', '80931000', '360', '394', '54']
                ]
            elif gid == '200' or sheet_name == 'Divisi_CCTV':
                return [
                    ['TITLE', '', '', '', '', ''],
                    ['', '', '', '', '', ''],
                    ['No', 'Tanggal', 'Bulan', 'Nama Project', 'Total Nilai Project', 'Omset Jasa'],
                    ['1', '2026-03-01', 'Maret', 'Proyek Mock CCTV', '20000000', '8000000']
                ]
            return []

        mock_fetch.side_effect = fetch_side_effect

        updated, msg = spreadsheet_sync.sync_from_google_sheets(
            "https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit",
            self.default_data
        )

        self.assertIsNotNone(updated)
        self.assertIn("Berhasil menyinkronkan", msg)
        self.assertIn("Project Divisi CCTV", msg)
        self.assertEqual(len(updated['cctv_division']['projects']), 1)
        self.assertEqual(updated['cctv_division']['projects'][0]['nama_project'], 'Proyek Mock CCTV')
        self.assertEqual(updated['cctv_division']['projects'][0]['total_nilai_project'], 20000000)
        self.assertEqual(updated['cctv_division']['projects'][0]['omset_jasa'], 8000000)

    @patch('spreadsheet_sync.fetch_sheet_csv')
    @patch('spreadsheet_sync.get_sheet_tabs')
    def test_sync_from_google_sheets_permission_denied(self, mock_tabs, mock_fetch):
        mock_tabs.return_value = []
        mock_fetch.side_effect = PermissionError("Google Sheet memerlukan izin akses.")

        updated, msg = spreadsheet_sync.sync_from_google_sheets(
            "https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit",
            self.default_data
        )

        self.assertIsNone(updated)
        self.assertIn("izin akses", msg)


if __name__ == '__main__':
    unittest.main()
