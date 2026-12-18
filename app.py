import os
import sys
import io
import uuid
import json
import traceback
import logging
from logging.handlers import RotatingFileHandler
import subprocess
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload
app.config['TEMPLATES_AUTO_RELOAD'] = True

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
UPLOAD_DIR = os.path.join(BASE_DIR, 'uploads')
LOG_DIR = os.path.join(BASE_DIR, 'logs')
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Structured Logging Setup (10MB max per file, 5 backup files)
LOG_FILE = os.path.join(LOG_DIR, 'server.log')
log_formatter = logging.Formatter(
    fmt='%(asctime)s [%(levelname)s] [%(name)s]: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)

file_handler = RotatingFileHandler(
    LOG_FILE, maxBytes=10 * 1024 * 1024, backupCount=5, encoding='utf-8'
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(log_formatter)

from flask.logging import default_handler
default_handler.setFormatter(log_formatter)

# Configure Flask app logger
app.logger.setLevel(logging.INFO)
app.logger.propagate = False
if not any(isinstance(h, RotatingFileHandler) for h in app.logger.handlers):
    app.logger.addHandler(file_handler)

# Configure werkzeug access logger
werkzeug_logger = logging.getLogger('werkzeug')
werkzeug_logger.setLevel(logging.WARNING)
werkzeug_logger.propagate = False
if not any(isinstance(h, RotatingFileHandler) for h in werkzeug_logger.handlers):
    werkzeug_logger.addHandler(file_handler)

# Configure root logger for complete diagnostic visibility
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
if not any(isinstance(h, RotatingFileHandler) for h in root_logger.handlers):
    root_logger.addHandler(file_handler)
console_handler = logging.StreamHandler(sys.stderr)
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(log_formatter)
if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, RotatingFileHandler) for h in root_logger.handlers):
    root_logger.addHandler(console_handler)

# Maintain app.log alias for backwards compatibility
APP_LOG_FILE = os.path.join(LOG_DIR, 'app.log')
if not os.path.exists(APP_LOG_FILE):
    try:
        os.symlink('server.log', APP_LOG_FILE)
    except Exception:
        pass

import socket

# Helper function to get data_manager module dynamically
def get_data_manager():
    import data_manager
    return data_manager

# Helper function to get excel_handler module dynamically
def get_excel_handler():
    import excel_handler
    return excel_handler

# Helper function to get spreadsheet_sync module dynamically
def get_spreadsheet_sync():
    import spreadsheet_sync
    return spreadsheet_sync

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = '127.0.0.1'
    finally:
        s.close()
    return ip

def get_tailscale_info():
    info = {
        'active': False,
        'ip': None,
        'magic_dns': None,
        'tailscale_url': None,
        'funnel_url': None,
        'funnel_active': False
    }
    port = int(os.environ.get('PORT', 5000))
    try:
        p = subprocess.run(['tailscale', 'status', '--json'], capture_output=True, text=True, timeout=2)
        if p.returncode == 0:
            ts_data = json.loads(p.stdout)
            self_node = ts_data.get('Self', {})
            ips = self_node.get('TailscaleIPs', [])
            ipv4 = next((ip for ip in ips if '.' in ip), None)
            dns_name = self_node.get('DNSName', '').rstrip('.')
            info['active'] = self_node.get('Online', False)
            info['ip'] = ipv4
            info['magic_dns'] = dns_name
            if ipv4:
                info['tailscale_url'] = f"http://{ipv4}:{port}"
    except Exception as e:
        app.logger.warning(f"Error checking tailscale status: {e}")

    try:
        p2 = subprocess.run(['tailscale', 'serve', 'status', '--json'], capture_output=True, text=True, timeout=2)
        if p2.returncode == 0:
            srv = json.loads(p2.stdout)
            allow_funnel = srv.get('AllowFunnel', {})
            for endpoint, enabled in allow_funnel.items():
                if enabled:
                    host = endpoint.split(':')[0]
                    info['funnel_active'] = True
                    info['funnel_url'] = f"https://{host}"
                    break
    except Exception as e:
        app.logger.warning(f"Error checking tailscale serve: {e}")

    if not info.get('funnel_url') and info.get('magic_dns'):
        info['funnel_url'] = f"https://{info['magic_dns']}"

    return info

@app.after_request
def log_request_info(response):
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1')
    app.logger.info(f"{client_ip} - \"{request.method} {request.path} {request.environ.get('SERVER_PROTOCOL', 'HTTP/1.1')}\" {response.status_code}")
    return response

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'STARCOMP RAJAWALI Laporan Performa Teknisi',
        'version': '1.0.0'
    })

@app.route('/api/network-info', methods=['GET'])
def network_info():
    port = int(os.environ.get('PORT', 5000))
    local_ip = get_local_ip()
    ts_info = get_tailscale_info()
    local_url = f"http://{local_ip}:{port}"
    internet_url = ts_info.get('funnel_url') or (f"https://{ts_info.get('magic_dns')}" if ts_info.get('magic_dns') else None)
    tailscale_url = ts_info.get('tailscale_url') or (f"http://{ts_info.get('ip')}:{port}" if ts_info.get('ip') else None)

    return jsonify({
        'status': 'success',
        'local_ip': local_ip,
        'port': port,
        'local_url': local_url,
        'network_url': local_url,  # Backwards compatibility
        'tailscale': ts_info,
        'tailscale_url': tailscale_url,
        'internet_url': internet_url,
        'hostname': socket.gethostname()
    })

@app.route('/api/sync-google-sheets', methods=['POST'])
def sync_google_sheets():
    try:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({'status': 'error', 'message': 'Payload harus berupa JSON object'}), 400
        raw_sheet_url = payload.get('sheet_url')
        if not isinstance(raw_sheet_url, str) or not raw_sheet_url.strip():
            return jsonify({'status': 'error', 'message': 'URL atau ID Google Sheets tidak boleh kosong'}), 400
        sheet_url = raw_sheet_url.strip()

        app.logger.info(f"Memulai sinkronisasi Google Sheets: {sheet_url[:60]}...")

        dm = get_data_manager()
        sync_module = get_spreadsheet_sync()
        current_data = dm.get_data()

        updated_data, msg = sync_module.sync_from_google_sheets(sheet_url, current_data)
        if updated_data is None:
            app.logger.warning(f"Sinkronisasi Google Sheets gagal: {msg}")
            return jsonify({'status': 'error', 'message': msg}), 400

        dm.save_data(updated_data)
        app.logger.info(f"Sinkronisasi Google Sheets sukses: {msg}")
        return jsonify({
            'status': 'success',
            'message': msg,
            'data': updated_data
        })
    except HTTPException as e:
        app.logger.warning(f"HTTPException on /api/sync-google-sheets: {e.description}")
        return jsonify({'status': 'error', 'message': e.description}), e.code
    except Exception as e:
        app.logger.error(f"Gagal sinkronisasi Google Sheets: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': f'Gagal sinkronisasi Google Sheets: {str(e)}', 'trace': traceback.format_exc()}), 500

@app.route('/api/data', methods=['GET'])
@app.route('/api/report-data', methods=['GET'])
def get_data():
    try:
        dm = get_data_manager()
        data = dm.get_data()
        return jsonify({'status': 'success', 'data': data})
    except Exception as e:
        app.logger.error(f"Failed to fetch report data: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': str(e), 'trace': traceback.format_exc()}), 500

@app.route('/api/data', methods=['POST'])
def save_data():
    try:
        new_data = request.get_json(silent=True)
        if new_data is None:
            return jsonify({'status': 'error', 'message': 'Payload kosong atau format JSON tidak valid'}), 400
        
        dm = get_data_manager()
        success, message = dm.save_data(new_data)
        if success:
            return jsonify({'status': 'success', 'message': 'Data berhasil disimpan', 'data': dm.get_data()})
        else:
            return jsonify({'status': 'error', 'message': message}), 400
    except HTTPException as e:
        app.logger.warning(f"HTTPException on /api/data POST: {e.description}")
        return jsonify({'status': 'error', 'message': e.description}), e.code
    except Exception as e:
        app.logger.error(f"Failed to save data: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': str(e), 'trace': traceback.format_exc()}), 500

@app.route('/api/reset', methods=['POST'])
def reset_data():
    try:
        dm = get_data_manager()
        data = dm.reset_data()
        return jsonify({'status': 'success', 'message': 'Data berhasil direset ke benchmark awal', 'data': data})
    except Exception as e:
        app.logger.error(f"Failed to reset data: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/export-excel', methods=['GET'])
def export_excel():
    try:
        dm = get_data_manager()
        eh = get_excel_handler()
        data = dm.get_data()
        
        bio = io.BytesIO()
        eh.export_to_excel(data, bio)
        bio.seek(0)
        
        return send_file(
            bio,
            as_attachment=True,
            download_name='Laporan_Performa_Teknisi_STARCOMP_RAJAWALI.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        app.logger.error(f"Gagal mengekspor Excel: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': f'Gagal mengekspor Excel: {str(e)}'}), 500

@app.route('/api/template-excel', methods=['GET'])
def template_excel():
    try:
        eh = get_excel_handler()
        bio = io.BytesIO()
        eh.create_template_excel(bio)
        bio.seek(0)
        
        return send_file(
            bio,
            as_attachment=True,
            download_name='Template_Input_STARCOMP_RAJAWALI.xlsx',
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        app.logger.error(f"Gagal membuat template Excel: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': f'Gagal membuat template Excel: {str(e)}'}), 500

@app.route('/api/import-excel', methods=['POST'])
def import_excel():
    try:
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'message': 'Berkas Excel tidak ditemukan'}), 400
            
        file = request.files['file']
        if not file.filename or not file.filename.strip():
            return jsonify({'status': 'error', 'message': 'Tidak ada berkas yang dipilih'}), 400
            
        if not file.filename.lower().endswith(('.xlsx', '.xls')):
            return jsonify({'status': 'error', 'message': 'Format berkas harus .xlsx atau .xls'}), 400
            
        safe_name = secure_filename(file.filename) or "upload.xlsx"
        unique_name = f'uploaded_{uuid.uuid4().hex}_{safe_name}'
        saved_path = os.path.join(UPLOAD_DIR, unique_name)
        try:
            file.save(saved_path)
            
            dm = get_data_manager()
            eh = get_excel_handler()
            current_data = dm.get_data()
            
            updated_data, msg = eh.import_from_excel(saved_path, current_data)
            if updated_data is None:
                return jsonify({'status': 'error', 'message': msg}), 400
                
            dm.save_data(updated_data)
            return jsonify({
                'status': 'success',
                'message': f'Import berhasil: {msg}',
                'data': updated_data
            })
        finally:
            if os.path.exists(saved_path):
                try:
                    os.remove(saved_path)
                except OSError:
                    pass
    except HTTPException as e:
        app.logger.warning(f"HTTPException on /api/import-excel: {e.description}")
        return jsonify({'status': 'error', 'message': e.description}), e.code
    except Exception as e:
        app.logger.error(f"Gagal memproses import Excel: {str(e)}\n{traceback.format_exc()}")
        return jsonify({'status': 'error', 'message': f'Gagal memproses import Excel: {str(e)}', 'trace': traceback.format_exc()}), 500

@app.errorhandler(Exception)
def handle_exception(e):
    if isinstance(e, HTTPException):
        return e
    app.logger.error(f"Unhandled Exception on {request.method} {request.path}: {str(e)}\n{traceback.format_exc()}")
    return jsonify({
        'status': 'error',
        'message': f'Internal server error: {str(e)}',
        'trace': traceback.format_exc()
    }), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('DEBUG', 'False').lower() in ('true', '1')
    app.logger.info(f"Starting STARCOMP Rajawali service on port {port} (debug={debug_mode})...")
    app.run(host='0.0.0.0', port=port, debug=debug_mode, threaded=True)
