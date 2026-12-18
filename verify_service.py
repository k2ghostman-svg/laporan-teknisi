#!/usr/bin/env python3
"""
Automated Verification & Regression Safeguard Script
STARCOMP INDONESIA (Cabang Rajawali) - Laporan Performa Teknisi

Tests:
1. Service Persistence & Resiliency (systemd daemon active, linger enabled)
2. Server Availability & Root Route (HTTP 200, valid HTML)
3. Health Endpoint (HTTP 200, status == 'healthy')
4. Network Info Endpoint (HTTP 200, local_ip, port == 5000)
5. Report Data Endpoint & Data Integrity (HTTP 200, intact dataset, no data corruption)
6. Structured Logging (log file exists, valid timestamps, requests recorded)
7. Process Recovery Upon Kill (auto-restart triggered, recovers within 5 seconds)
"""

import os
import sys
import time
import json
import re
import signal
import subprocess
import unittest
import getpass
import urllib.request
import urllib.error
import urllib.parse

BASE_URL = os.environ.get("SERVER_URL", "http://127.0.0.1:5000")
SERVICE_NAME = "laporan-teknisi.service"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "report_data.json")
LOG_FILE = os.path.join(BASE_DIR, "logs", "server.log")


def http_get(path, timeout=5):
    """Helper to perform HTTP GET request returning status code and decoded body (or bytes if binary)."""
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "AutomatedVerifier/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            try:
                return response.status, raw.decode("utf-8")
            except UnicodeDecodeError:
                return response.status, raw
    except urllib.error.HTTPError as e:
        try:
            raw = e.read()
            try:
                return e.code, raw.decode("utf-8")
            except UnicodeDecodeError:
                return e.code, raw
        finally:
            e.close()
    except Exception as e:
        return None, str(e)


def http_post_json(path, data_dict, timeout=5):
    """Helper to perform HTTP POST request with JSON body."""
    url = f"{BASE_URL}{path}"
    body_bytes = json.dumps(data_dict).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body_bytes,
        headers={"Content-Type": "application/json", "User-Agent": "AutomatedVerifier/1.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        try:
            return e.code, e.read().decode("utf-8")
        finally:
            e.close()
    except Exception as e:
        return None, str(e)


def get_systemd_main_pid():
    """Get MainPID of the systemd user service."""
    cmd = ["systemctl", "--user", "show", "-p", "MainPID", "--value", SERVICE_NAME]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode == 0 and res.stdout.strip().isdigit():
        pid = int(res.stdout.strip())
        return pid if pid > 0 else None
    return None


class TestServiceSuite(unittest.TestCase):

    def test_01_service_background_persistence(self):
        """R1: Test that systemd user service is installed, enabled, and actively running."""
        # Check active status
        res_active = subprocess.run(
            ["systemctl", "--user", "is-active", SERVICE_NAME],
            capture_output=True, text=True, check=False
        )
        self.assertEqual(
            res_active.stdout.strip(), "active",
            f"Service {SERVICE_NAME} should be active, got: {res_active.stdout.strip()}"
        )

        # Check enabled status (boots on system start)
        res_enabled = subprocess.run(
            ["systemctl", "--user", "is-enabled", SERVICE_NAME],
            capture_output=True, text=True, check=False
        )
        self.assertEqual(
            res_enabled.stdout.strip(), "enabled",
            f"Service {SERVICE_NAME} should be enabled, got: {res_enabled.stdout.strip()}"
        )

        # Check user lingering (keeps service running when user sessions close)
        current_user = os.environ.get("USER") or getpass.getuser()
        res_linger = subprocess.run(
            ["loginctl", "show-user", current_user, "-p", "Linger", "--value"],
            capture_output=True, text=True, check=False
        )
        self.assertEqual(
            res_linger.stdout.strip().lower(), "yes",
            f"User lingering should be enabled for background persistence"
        )

    def test_02_server_availability_and_health(self):
        """R1 & R3: HTTP endpoint /api/health returns HTTP 200 with status 'healthy'."""
        status_code, body = http_get("/api/health")
        self.assertEqual(status_code, 200, f"/api/health returned HTTP {status_code}: {body}")
        
        data = json.loads(body)
        self.assertEqual(data.get("status"), "healthy", f"Expected status 'healthy', got: {data}")
        self.assertIn("STARCOMP", data.get("service", ""))
        self.assertIn("version", data)

    def test_03_root_route(self):
        """R3: Root route / returns HTTP 200 with valid application dashboard HTML."""
        status_code, body = http_get("/")
        self.assertEqual(status_code, 200, f"Root / returned HTTP {status_code}")
        self.assertIn("<!DOCTYPE html>", body)
        self.assertIn("STARCOMP", body)
        self.assertIn("Rajawali", body)

    def test_04_network_info_route(self):
        """R3: Route /api/network-info returns HTTP 200 with valid network details."""
        status_code, body = http_get("/api/network-info")
        self.assertEqual(status_code, 200, f"/api/network-info returned HTTP {status_code}: {body}")
        
        data = json.loads(body)
        self.assertEqual(data.get("status"), "success")
        self.assertIn("local_ip", data)
        parsed_url = urllib.parse.urlparse(BASE_URL)
        expected_port = parsed_url.port if parsed_url.port else 5000
        self.assertEqual(data.get("port"), expected_port)
        self.assertIn("network_url", data)

    def test_05_report_data_and_dataset_integrity(self):
        """R3: Data endpoint /api/report-data returns HTTP 200 with intact dataset."""
        # 1. Ensure underlying JSON file exists and is readable
        self.assertTrue(os.path.exists(DATA_FILE), f"Dataset file {DATA_FILE} does not exist")
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            disk_data = json.load(f)

        # 2. Query /api/report-data
        status_code, body = http_get("/api/report-data")
        self.assertEqual(status_code, 200, f"/api/report-data returned HTTP {status_code}: {body}")
        payload = json.loads(body)
        self.assertEqual(payload.get("status"), "success")
        
        report_data = payload.get("data", {})
        self.assertIn("available_years", report_data)
        self.assertIn("technicians", report_data)
        self.assertIn("monthly_data", report_data)
        self.assertGreaterEqual(len(report_data.get("technicians", [])), 5)
        self.assertIn(2026, report_data.get("available_years", []))

        # 3. Query /api/data (legacy alias)
        status_code_legacy, body_legacy = http_get("/api/data")
        self.assertEqual(status_code_legacy, 200)
        payload_legacy = json.loads(body_legacy)
        self.assertEqual(payload_legacy.get("status"), "success")

        # 4. Verify disk data file was not altered or corrupted
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            disk_data_after = json.load(f)
        self.assertEqual(
            len(disk_data.get("technicians", [])),
            len(disk_data_after.get("technicians", [])),
            "Dataset integrity compromised: technician count changed after querying"
        )

    def test_06_structured_logging(self):
        """R2: Server log file exists, contains timestamps, and records server events and errors."""
        self.assertTrue(os.path.exists(LOG_FILE), f"Log file {LOG_FILE} must exist")
        self.assertGreater(os.path.getsize(LOG_FILE), 0, "Log file should not be empty")

        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            lines = [line.strip() for line in f if line.strip()]

        self.assertGreater(len(lines), 0, "Log file contains no lines")

        # Check timestamp format: YYYY-MM-DD HH:MM:SS
        timestamp_pattern = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")
        timestamped_lines = [l for l in lines if timestamp_pattern.match(l)]
        self.assertGreater(
            len(timestamped_lines), 0,
            f"Expected timestamped entries in {LOG_FILE}, found: {lines[-5:]}"
        )

        # Check that server requests and events are recorded
        log_content = "\n".join(lines)
        has_health_or_report = ("/api/health" in log_content) or ("Starting" in log_content) or ("/api/report-data" in log_content)
        self.assertTrue(has_health_or_report, "Log file must record server activity")

        # Test diagnostic error logging visibility: trigger error payload and verify log output
        req = urllib.request.Request(
            f"{BASE_URL}/api/data",
            data=b"invalid json payload",
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=3):
                pass
        except urllib.error.HTTPError as e:
            e.close()
        except Exception:
            pass

        time.sleep(0.3)
        with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            latest_log = f.read()
        self.assertIn("/api/data", latest_log, "Log file must capture error request")

    def test_07_process_recovery_upon_kill(self):
        """R1: Terminating server process triggers auto-restart within 5 seconds."""
        old_pid = get_systemd_main_pid()
        self.assertIsNotNone(old_pid, "Could not determine systemd MainPID before kill")
        self.assertGreater(old_pid, 0, f"Invalid PID: {old_pid}")

        # Intentionally terminate the process with SIGKILL
        kill_start_time = time.time()
        try:
            os.kill(old_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

        # Poll for auto-restart within 5 seconds
        recovered = False
        new_pid = None
        elapsed = 0.0

        for _ in range(50):  # 50 * 0.1s = 5.0 seconds
            time.sleep(0.1)
            current_pid = get_systemd_main_pid()
            if current_pid and current_pid != old_pid:
                # Check HTTP health
                code, body = http_get("/api/health", timeout=1)
                if code == 200 and "healthy" in body:
                    elapsed = time.time() - kill_start_time
                    recovered = True
                    new_pid = current_pid
                    break

        self.assertTrue(
            recovered,
            f"Service failed to recover within 5.0s (elapsed: {elapsed:.2f}s, old_pid: {old_pid}, new_pid: {new_pid})"
        )
        self.assertLessEqual(
            elapsed, 5.0,
            f"Recovery took {elapsed:.2f}s, exceeding 5.0s requirement"
        )
        self.assertNotEqual(old_pid, new_pid, "Process PID did not change after kill")

        # Post-recovery route check
        code, body = http_get("/api/report-data", timeout=2)
        self.assertEqual(code, 200, f"Post-recovery /api/report-data failed with HTTP {code}")
        data = json.loads(body)
        self.assertEqual(data.get("status"), "success")

    def test_08_restart_rate_limit_resilience(self):
        """R1: Test StartLimitIntervalSec=0 prevents restart burst limit from stopping service."""
        # 1. Verify systemd configuration property StartLimitIntervalUSec=0
        res = subprocess.run(
            ["systemctl", "--user", "show", "-p", "StartLimitIntervalUSec", "--value", SERVICE_NAME],
            capture_output=True, text=True, check=False
        )
        self.assertEqual(
            res.stdout.strip(), "0",
            f"StartLimitIntervalUSec should be 0 to allow infinite restart attempts, got: {res.stdout.strip()}"
        )

        # 2. Test second rapid termination
        active_pid = None
        for _ in range(30):
            pid = get_systemd_main_pid()
            if pid and pid > 0:
                active_pid = pid
                break
            time.sleep(0.1)
        self.assertIsNotNone(active_pid, "Could not acquire running PID for rapid kill test")
        self.assertGreater(active_pid, 0)
        try:
            os.kill(active_pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

        recovered = False
        start_t = time.time()
        for _ in range(50):
            time.sleep(0.1)
            cur_pid = get_systemd_main_pid()
            if cur_pid and cur_pid != active_pid:
                code, body = http_get("/api/health", timeout=1)
                if code == 200 and "healthy" in body:
                    recovered = True
                    break
        self.assertTrue(recovered, "Service failed second rapid recovery test")

    def test_09_corrupted_dataset_auto_recovery(self):
        """R1 & R3: Verify server auto-recovers gracefully if report_data.json is corrupted on disk."""
        # 1. Back up current data in memory
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            valid_content = f.read()

        try:
            # 2. Write corrupted content to DATA_FILE (simulating disk fault / power failure)
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                f.write('{"corrupted_json": [ incomplete')

            # 3. Query /api/report-data -> should trigger data_manager auto-recovery and return 200
            status_code, body = http_get("/api/report-data", timeout=3)
            self.assertEqual(
                status_code, 200,
                f"Expected auto-recovery HTTP 200, got {status_code}: {body}"
            )
            data = json.loads(body)
            self.assertEqual(data.get("status"), "success")
            self.assertIn("technicians", data.get("data", {}))
            self.assertGreaterEqual(len(data["data"]["technicians"]), 5)

            # 4. Verify DATA_FILE on disk was healed and is now valid JSON
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                healed_data = json.load(f)
            self.assertIn("technicians", healed_data)
        finally:
            # Restore original data atomically
            tmp_restore = f"{DATA_FILE}.restore.{os.getpid()}"
            try:
                with open(tmp_restore, "w", encoding="utf-8") as f:
                    f.write(valid_content)
                os.replace(tmp_restore, DATA_FILE)
            except Exception:
                if os.path.exists(tmp_restore):
                    try:
                        os.remove(tmp_restore)
                    except OSError:
                        pass

    def test_10_google_sheets_sync_column_resilience(self):
        """R2 & R3: Verify spreadsheet synchronization resilience against missing optional columns."""
        import spreadsheet_sync

        # Test real module find_col with None default_idx does not throw TypeError
        header = ["no", "nama klien", "kategori", "lingkup pekerjaan", "nilai kontrak"]
        res = spreadsheet_sync.find_col(header, ["omset teknisi", "jasa teknisi"], None)
        self.assertIsNone(res, "find_col should safely return None without raising TypeError")

        # Test sync endpoint validation: empty sheet_url returns HTTP 400 Bad Request
        status_code, body = http_post_json("/api/sync-google-sheets", {"sheet_url": ""})
        self.assertEqual(status_code, 400, f"Expected 400 Bad Request on empty sheet_url, got {status_code}: {body}")
        self.assertIn("tidak boleh kosong", body)

        # Test method not allowed on GET
        status_code_get, _ = http_get("/api/sync-google-sheets")
        self.assertEqual(status_code_get, 405, f"Expected 405 on GET /api/sync-google-sheets, got {status_code_get}")

    def test_11_concurrent_write_safety(self):
        """R1 & R3: Verify thread-safe concurrent saves without race conditions or data loss."""
        import threading
        import data_manager

        original_data = data_manager.get_data()
        errors = []

        def worker(idx):
            d = dict(original_data)
            success, msg = data_manager.save_data(d)
            if not success:
                errors.append((idx, msg))

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(len(errors), 0, f"Concurrent saves produced {len(errors)} errors: {errors}")

        # Verify dataset is intact after concurrency stress
        code, body = http_get("/api/report-data", timeout=3)
        self.assertEqual(code, 200)
        data = json.loads(body)
        self.assertEqual(data.get("status"), "success")
        self.assertGreaterEqual(len(data.get("data", {}).get("technicians", [])), 5)

    def test_12_excel_export_and_template_endpoints(self):
        """R3: Verify Excel export and template download routes return HTTP 200 with valid content."""
        # 1. Export Excel
        code_exp, body_exp = http_get("/api/export-excel")
        self.assertEqual(code_exp, 200, f"Expected 200 on /api/export-excel, got {code_exp}")
        self.assertGreater(len(body_exp), 1000, "Exported Excel file should not be empty")
        raw_exp = body_exp if isinstance(body_exp, bytes) else body_exp.encode("latin-1")
        self.assertTrue(raw_exp.startswith(b"PK"), "Exported Excel must be valid zip/xlsx archive")

        # 2. Template Excel
        code_tpl, body_tpl = http_get("/api/template-excel")
        self.assertEqual(code_tpl, 200, f"Expected 200 on /api/template-excel, got {code_tpl}")
        self.assertGreater(len(body_tpl), 1000, "Template Excel file should not be empty")
        raw_tpl = body_tpl if isinstance(body_tpl, bytes) else body_tpl.encode("latin-1")
        self.assertTrue(raw_tpl.startswith(b"PK"), "Template Excel must be valid zip/xlsx archive")

    def test_13_api_client_input_validation_and_error_handling(self):
        """R2 & R3: Verify robust client input validation on POST endpoints returning HTTP 400."""
        # 1. POST /api/sync-google-sheets with None value in sheet_url
        code_none, body_none = http_post_json("/api/sync-google-sheets", {"sheet_url": None})
        self.assertEqual(code_none, 400, f"Expected 400 for sheet_url=None, got {code_none}: {body_none}")
        self.assertIn("tidak boleh kosong", body_none)

        # 2. POST /api/sync-google-sheets with non-dict array payload
        url = f"{BASE_URL}/api/sync-google-sheets"
        req = urllib.request.Request(
            url,
            data=b"[1, 2, 3]",
            headers={"Content-Type": "application/json", "User-Agent": "AutomatedVerifier/1.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                code_arr = resp.status
        except urllib.error.HTTPError as e:
            code_arr = e.code
            e.close()
        self.assertEqual(code_arr, 400, f"Expected 400 for array payload, got {code_arr}")

        # 3. POST /api/import-excel with empty payload
        req_import = urllib.request.Request(
            f"{BASE_URL}/api/import-excel",
            data=b"",
            headers={"Content-Type": "multipart/form-data; boundary=----WebKitFormBoundaryX", "User-Agent": "AutomatedVerifier/1.0"}
        )
        try:
            with urllib.request.urlopen(req_import, timeout=5) as resp:
                code_imp = resp.status
        except urllib.error.HTTPError as e:
            code_imp = e.code
            e.close()
        self.assertEqual(code_imp, 400, f"Expected 400 on empty import-excel, got {code_imp}")


def main():
    print("=" * 70)
    print("STARCOMP Rajawali Web Service - Automated Verification Suite")
    print("=" * 70)
    
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestServiceSuite)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 70)
    if result.wasSuccessful():
        print(">>> ALL VERIFICATION TESTS PASSED SUCCESSFULLY (Exit Code 0) <<<")
        print("=" * 70)
        sys.exit(0)
    else:
        print(">>> SOME VERIFICATION TESTS FAILED <<<")
        print("=" * 70)
        sys.exit(1)


if __name__ == "__main__":
    main()
