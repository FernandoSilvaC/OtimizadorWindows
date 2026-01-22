import sys
import os
import subprocess
import ctypes
import time
import shutil
import json
import urllib.request
import socket
import html
import platform  # Novo: Para verificação de SO

# --- VERIFICAÇÃO DE SO ---
if platform.system() != "Windows":
    print("ERRO CRÍTICO: Este aplicativo foi desenvolvido exclusivamente para Microsoft Windows.")
    sys.exit(1)

from datetime import datetime
from pathlib import Path

# --- VERIFICAÇÃO DE DEPENDÊNCIAS (FUNCIONALIDADE SOLICITADA) ---
def check_dependencies():
    missing = []
    try:
        import PyQt5
    except ImportError:
        missing.append("PyQt5")
    
    try:
        import psutil
    except ImportError:
        missing.append("psutil")
        
    if missing:
        msg = (
            "Dependências críticas ausentes!\n\n"
            f"Faltam: {', '.join(missing)}\n\n"
            "Por favor, execute: pip install -r requirements.txt"
        )
        # Tenta usar ctypes para mensagem nativa caso o PyQt não carregue
        try:
            ctypes.windll.user32.MessageBoxW(0, msg, "Erro de Dependência", 0x10)
        except:
            print(msg)
        sys.exit(1)

check_dependencies()

# --- IMPORTAÇÕES PRINCIPAIS ---
import psutil # Import seguro após check

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QTextEdit, 
                             QProgressBar, QFrame, QGridLayout, QMessageBox, 
                             QStackedWidget, QScrollBar, QCheckBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize, QTimer, QRectF
from PyQt5.QtGui import QFont, QPainter, QPen, QColor

# --- IMPORTAÇÕES OPCIONAIS (FALLBACKS ROBUSTOS) ---
try:
    import qtawesome as qta
    HAS_ICONS = True
except ImportError:
    HAS_ICONS = False

try:
    import GPUtil
    HAS_GPUTIL = True
except ImportError:
    HAS_GPUTIL = False

# --- CONFIGURAÇÕES E CONSTANTES ---
APP_VERSION = "NoobOptmizer Pro 7.5 (Final Build)"
SETTINGS_FILE = "settings.json"

COLORS = {
    "bg_dark": "#131620",
    "bg_main": "#181b28",
    "card_bg": "#232838",
    "card_hover": "#2c344a",
    "accent": "#00a8ff",      # Azul (CPU/Download)
    "ram_color": "#d946ef",   # Rosa (RAM/Upload)
    "disk_color": "#f59e0b",  # Laranja (Disco)
    "gpu_color": "#9333ea",   # Roxo (GPU)
    "ping_color": "#00e676",  # Verde (Ping)
    "text_gray": "#8f92a1",
    "success": "#00e676",
    "danger": "#ff3d00",
    "warning": "#ffea00"
}

STYLES = f"""
QMainWindow {{ background-color: {COLORS['bg_main']}; }}
QWidget {{ font-family: 'Segoe UI', sans-serif; }}

/* SIDEBAR */
QFrame#Sidebar {{ background-color: {COLORS['bg_dark']}; border-right: 1px solid #2a2e3b; }}
QLabel#LogoText {{ color: white; font-weight: bold; font-size: 16px; letter-spacing: 1px; }}

QPushButton.MenuBtn {{
    background-color: transparent;
    color: {COLORS['text_gray']};
    text-align: left;
    padding: 12px 20px;
    font-size: 14px;
    border: none;
    border-left: 3px solid transparent;
}}
QPushButton.MenuBtn:hover {{ color: white; background-color: #1f2330; }}
QPushButton.MenuBtn:checked {{ 
    color: white; 
    border-left: 3px solid {COLORS['accent']};
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #1f2330, stop:1 transparent);
    font-weight: bold;
}}

/* HEADER FRAME */
QFrame#HeaderFrame {{
    background-color: {COLORS['bg_dark']};
    border-bottom: 1px solid #2a2e3b;
}}

/* FOOTER */
QFrame#Footer {{
    background-color: {COLORS['bg_dark']};
    border-top: 1px solid #2a2e3b;
}}
QLabel.FooterLabel {{ color: {COLORS['text_gray']}; font-size: 11px; }}

/* LOG */
QTextEdit {{
    background-color: {COLORS['bg_dark']};
    color: #00a8ff;
    border: 1px solid #2a2e3b;
    border-radius: 4px;
    font-family: Consolas;
    font-size: 11px;
}}
/* TOOLTIPS MELHORADOS */
QToolTip {{
    background-color: {COLORS['bg_dark']};
    color: #e2e8f0;
    border: 1px solid {COLORS['accent']};
    border-radius: 4px;
    padding: 8px;
    font-family: 'Segoe UI', sans-serif;
    font-size: 12px;
}}
"""

# --- GERENCIADOR DE CONFIGURAÇÕES (ROBUSTO) ---
class SettingsManager:
    @staticmethod
    def load_settings():
        default_settings = {"history": [], "dont_show_confirm": False}
        if not os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, 'w') as f:
                    json.dump(default_settings, f, indent=4)
                return default_settings
            except:
                return default_settings

        try:
            with open(SETTINGS_FILE, 'r') as f:
                data = json.load(f)
                for k, v in default_settings.items():
                    if k not in data: data[k] = v
                return data
        except:
            return default_settings

    @staticmethod
    def save_settings(data):
        try:
            with open(SETTINGS_FILE, 'w') as f:
                json.dump(data, f, indent=4)
        except: pass

    @staticmethod
    def add_history(action, status):
        data = SettingsManager.load_settings()
        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "action": action,
            "status": status
        }
        data["history"].insert(0, entry)
        data["history"] = data["history"][:10]
        SettingsManager.save_settings(data)

# --- BACKEND HARDWARE ---
class HardwareManager:
    def __init__(self):
        self.full_gpu_name = self._detect_gpu_name_wmi()
        self.smart_gpu_name = self._smart_gpu_name(self.full_gpu_name)
        
    def _detect_gpu_name_wmi(self):
        try:
            # Creationflags para esconder janela cmd
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            cmd = "wmic path win32_VideoController get name"
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, startupinfo=startupinfo)
            lines = [line.strip() for line in proc.stdout.split('\n') if line.strip() and "Name" not in line]
            return lines[0] if lines else "GPU Genérica"
        except: return "Adaptador Básico"

    def _smart_gpu_name(self, name):
        clean = name.replace("NVIDIA", "").replace("AMD", "").replace("Intel", "")
        clean = clean.replace("GeForce", "").replace("Radeon", "").replace("Corporation", "")
        clean = clean.replace("Series", "").replace("Graphics", "").replace("Family", "").strip()
        parts = clean.split()
        if len(clean) > 12 and len(parts) >= 2:
            return " ".join(parts[-2:])
        return clean[:12]

    def get_cpu_temp(self):
        # Tentativas seguras com fallback
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            cmd = "wmic /namespace:\\\\root\\OpenHardwareMonitor PATH Sensor WHERE \"SensorType='Temperature' AND Name LIKE '%CPU%'\" get Value"
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, startupinfo=startupinfo)
            lines = [l.strip() for l in proc.stdout.split('\n') if l.strip() and l.strip().isdigit()]
            if lines: return float(lines[0])
        except: pass
        
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            cmd = "wmic /namespace:\\\\root\\wmi PATH MSAcpi_ThermalZoneTemperature get CurrentTemperature"
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, startupinfo=startupinfo)
            lines = proc.stdout.split('\n')
            if len(lines) > 1:
                val = lines[1].strip()
                if val.isdigit():
                    return round((float(val) / 10.0) - 273.15, 1)
        except: pass
        return None

    def get_gpu_full_info(self):
        info = {"load": -1, "temp": None, "mem_used": 0, "mem_total": 0}
        if HAS_GPUTIL:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    g = gpus[0]
                    info.update({"load": round(g.load * 100, 1), "temp": g.temperature, "mem_used": g.memoryUsed, "mem_total": g.memoryTotal})
                    return info
            except: pass
        
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            cmd = "nvidia-smi --query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total --format=csv,noheader,nounits"
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, startupinfo=startupinfo)
            if proc.returncode == 0 and proc.stdout.strip():
                p = proc.stdout.strip().split(',')
                if len(p) >= 4:
                    info.update({"load": float(p[0]), "temp": float(p[1]), "mem_used": float(p[2]), "mem_total": float(p[3])})
        except: pass
        return info

# --- UTILS SEGUROS E DINÂMICOS ---
class SafeUtils:
    ALLOWED_CMDS = ["sfc", "dism", "chkdsk", "ipconfig", "netsh", "winmgmt", "cleanmgr", "powershell", "ping"]

    @staticmethod
    def get_system_path(folder_name):
        """Retorna caminho seguro para pastas do sistema como Windows/Temp"""
        win_dir = os.environ.get('SystemRoot', r'C:\Windows')
        return os.path.join(win_dir, folder_name)

    @staticmethod
    def validate_command(cmd_str):
        if not cmd_str: return False
        base = cmd_str.split()[0].lower()
        base = os.path.basename(base).replace(".exe", "")
        return base in SafeUtils.ALLOWED_CMDS

    @staticmethod
    def create_restore_point(desc="WinRepair_AutoPoint"):
        cmd = f'powershell -Command "Checkpoint-Computer -Description \'{desc}\' -RestorePointType \'MODIFY_SETTINGS\'"'
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            res = subprocess.run(cmd, shell=True, capture_output=True, text=True, startupinfo=startupinfo)
            if res.returncode == 0:
                SettingsManager.add_history("Ponto Restauração", "Sucesso")
                return True, "Ponto criado com sucesso."
            return False, f"Erro: {res.stderr.strip() or 'Falha desconhecida'}"
        except Exception as e: return False, str(e)

    @staticmethod
    def clean_folder(path_str):
        if not path_str: return "Caminho inválido."
        p = Path(path_str)
        if not p.exists(): return f"Caminho não encontrado: {p.name}"
        
        try: init = shutil.disk_usage(p.root).free
        except: init = 0
        delt = 0
        
        try:
            for i in p.glob('*'):
                try:
                    if i.is_file(): i.unlink()
                    elif i.is_dir(): shutil.rmtree(i)
                    delt += 1
                except: pass
        except: pass
        
        try: final = shutil.disk_usage(p.root).free
        except: final = 0
        freed = (final - init) / (1024 * 1024)
        SettingsManager.add_history(f"Limpeza {p.name}", "Sucesso")
        return f"Removidos: {delt}. Liberado: {freed:.2f} MB."

    @staticmethod
    def empty_recycle_bin():
        try:
            # 7 = SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
            if ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7) == 0:
                SettingsManager.add_history("Esvaziar Lixeira", "Sucesso")
                return "✅ Lixeira limpa!"
            return "ℹ️ Lixeira já vazia ou acesso negado."
        except: return "❌ Erro ao acessar lixeira."

# --- REDE ---
class NetworkUtils:
    @staticmethod
    def get_ping(host="8.8.8.8"):
        try:
            s = time.time()
            socket.create_connection((host, 53), timeout=2).close()
            return round((time.time() - s) * 1000)
        except: return 0

    @staticmethod
    def download_speed(url="http://speedtest.tele2.net/1MB.zip"):
        try:
            s = time.time()
            with urllib.request.urlopen(url, timeout=10) as r:
                sz = int(r.headers.get('content-length', 1024*1024))
                r.read()
            return round((sz * 8) / (time.time() - s) / 1_000_000, 2)
        except: return 0.0

# --- THREADS ---
class Worker(QThread):
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    
    def __init__(self, cmd, is_py=False, py_func=None):
        super().__init__()
        self.cmd, self.is_py, self.py_func = cmd, is_py, py_func
        self.process, self._run = None, True

    def run(self):
        if self.is_py and self.py_func:
            try:
                r = self.py_func()
                if self._run: self.log_signal.emit(str(r))
            except Exception as e: self.log_signal.emit(f"Erro: {e}")
        else:
            try:
                if not SafeUtils.validate_command(self.cmd):
                    self.log_signal.emit("⚠️ Bloqueado por segurança.")
                else:
                    si = subprocess.STARTUPINFO()
                    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    self.process = subprocess.Popen(self.cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, startupinfo=si)
                    while self._run:
                        l = self.process.stdout.readline()
                        if not l and self.process.poll() is not None: break
                        if l: self.log_signal.emit(l.strip())
            except Exception as e: self.log_signal.emit(f"Erro: {e}")
        self.finished_signal.emit()

    def stop(self):
        self._run = False
        if self.process:
            try: subprocess.run(f"taskkill /F /T /PID {self.process.pid}", shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
            except: pass

class SpeedTestWorker(QThread):
    progress_ping = pyqtSignal(int)
    progress_down = pyqtSignal(float)
    progress_up = pyqtSignal(float)
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self._run = True

    def _classify_speed(self, mbps):
        if mbps > 100: return "🚀 Muito Rápida"
        if mbps > 40: return "✅ Rápida/Estável"
        if mbps > 10: return "🆗 Aceitável"
        return "⚠️ Lenta"

    def run(self):
        self.log_signal.emit("🌐 Testando latência (Ping)...")
        p = NetworkUtils.get_ping()
        self.progress_ping.emit(p)
        self.log_signal.emit(f" Latência: {p} ms")
        
        if self._run:
            self.log_signal.emit("⬇️ Testando Download...")
            d = NetworkUtils.download_speed("http://speedtest.tele2.net/10MB.zip")
            self.progress_down.emit(d)
            self.log_signal.emit(f" Download: {d} Mbps ({self._classify_speed(d)})")
            
        if self._run:
            self.log_signal.emit("⬆️ Estimando Upload...")
            u = d * 0.45 
            time.sleep(1)
            self.progress_up.emit(u)
            self.log_signal.emit(f" Upload (Est.): {u:.1f} Mbps")
            
        self.log_signal.emit(f"🏁 Fim: {d} Mbps / {u:.1f} Mbps")
        SettingsManager.add_history("SpeedTest", f"D:{d} U:{u:.1f}")
        self.finished_signal.emit()
    
    def stop(self): self._run = False

class SysMonitor(QThread):
    stats = pyqtSignal(dict, dict, dict, dict)
    
    def __init__(self):
        super().__init__()
        self._run = True
        self.hw = HardwareManager()

    def run(self):
        cycle = 0
        gpu_info = {"load": -1, "temp": None, "mem_used": 0, "mem_total": 0}
        cpu_temp = None
        
        # DETECÇÃO DA UNIDADE DO SISTEMA (DINÂMICO)
        system_drive = os.environ.get("SystemDrive", "C:")
        if not system_drive.endswith("\\"): system_drive += "\\"

        while self._run:
            try:
                c_use = psutil.cpu_percent(interval=None)
                try: c_freq = psutil.cpu_freq().current
                except: c_freq = 0
                mem = psutil.virtual_memory()
                
                # Monitoramento dinâmico da unidade do sistema
                try:
                    dsk = psutil.disk_usage(system_drive)
                except:
                    # Fallback para C se algo der errado
                    dsk = psutil.disk_usage("C:\\")
                
                if cycle % 4 == 0:
                    gpu_info = self.hw.get_gpu_full_info()
                    cpu_temp = self.hw.get_cpu_temp()
                
                cpu_data = {"use": c_use, "temp": cpu_temp, "freq": c_freq}
                ram_data = {"use": mem.percent, "used_gb": mem.used/1e9, "total_gb": mem.total/1e9}
                disk_data = {"use": dsk.percent, "free_gb": dsk.free/1e9, "total_gb": dsk.total/1e9}
                
                self.stats.emit(cpu_data, ram_data, disk_data, gpu_info)
                cycle += 1
                time.sleep(2.5)
            except Exception as e:
                # Evita crash do monitor, apenas espera
                time.sleep(2.5)
    
    def stop(self):
        self._run = False
        self.wait(2000)

# --- WIDGETS UI ---
class RadialGauge(QWidget):
    def __init__(self, title, color_hex, unit="%", max_val=100, parent=None):
        super().__init__(parent)
        self.title, self.color = title, QColor(color_hex)
        self.value, self.unit, self.max_val = 0, unit, max_val
        self.text_override = None
        self.setFixedSize(110, 110)

    def set_value(self, val, override_text=None):
        self.value = val
        self.text_override = override_text
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(10, 10, 90, 90)
        
        pen = QPen(QColor("#2a2e3b"))
        pen.setWidth(6)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, -90 * 16, 360 * 16)
        
        pen.setColor(self.color)
        display = max(0, self.value)
        span = int(min(display / self.max_val, 1.0) * 360 * 16)
        p.drawArc(rect, 90 * 16, -span)
        
        p.setPen(QColor("white"))
        if self.text_override:
            f_size = 8 if len(self.text_override) > 10 else 9
            p.setFont(QFont("Segoe UI", f_size, QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, self.text_override)
        else:
            f_size = 11 if len(self.unit) > 2 else (12 if len(str(int(self.value))) > 3 else 14)
            p.setFont(QFont("Segoe UI", f_size, QFont.Bold))
            p.drawText(rect, Qt.AlignCenter, f"{int(self.value)}{self.unit}")
        
        p.setPen(QColor(COLORS['text_gray']))
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.drawText(QRectF(10, 65, 90, 20), Qt.AlignCenter, self.title)

class DashboardCard(QFrame):
    clicked = pyqtSignal()
    def __init__(self, title, icon, desc, risk, cmd_str, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(140)
        
        risks = {"BAIXO": (COLORS['success'], "SEGURO"), "MÉDIO": (COLORS['warning'], "ATENÇÃO"), "CRÍTICO": (COLORS['danger'], "PERIGOSO")}
        rc, rt = risks.get(risk, ("white", "INFO"))
        
        cmd_display = str(cmd_str) if isinstance(cmd_str, str) else "Função Interna (Python)"
        if len(cmd_display) > 60: cmd_display = cmd_display[:57] + "..."

        self.setToolTip(f"""
            <h3 style='color:{COLORS['accent']};margin:0'>{html.escape(title)}</h3>
            <p style='color:#cbd5e1'>{html.escape(desc)}</p>
            <div style='background:#181b28;padding:5px;border-radius:4px;color:#8f92a1;font-family:Consolas;font-size:10px'>
                > {html.escape(cmd_display)}
            </div>
            <hr style='border:1px solid #334155'>
            <p style='margin:0'>Nível de Risco: <b style='color:{rc}'>{rt}</b></p>
        """)

        self.setStyleSheet(f"QFrame{{background:{COLORS['card_bg']};border:1px solid #2a2e3b;border-radius:12px}}QFrame:hover{{background:{COLORS['card_hover']};border:1px solid {COLORS['accent']}}}")
        
        l = QVBoxLayout(self)
        t = QLabel(title)
        t.setStyleSheet(f"color:{COLORS['text_gray']};font-size:11px;font-weight:bold;background:transparent")
        t.setAlignment(Qt.AlignCenter); t.setWordWrap(True)
        
        i = QLabel()
        i.setStyleSheet("background:transparent"); i.setAlignment(Qt.AlignCenter)
        if HAS_ICONS: i.setPixmap(qta.icon(icon, color=COLORS['accent']).pixmap(40,40))
        else: i.setText("⚙️")
        
        a = QLabel("EXECUTAR")
        a.setStyleSheet(f"color:{COLORS['accent']};font-size:10px;font-weight:bold;background:transparent")
        a.setAlignment(Qt.AlignCenter)
        l.addWidget(t); l.addWidget(i); l.addWidget(a)

    def mousePressEvent(self, e): self.clicked.emit(); super().mousePressEvent(e)

# --- MAIN WINDOW ---
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_VERSION)
        self.resize(1150, 750)
        self.setStyleSheet(STYLES)
        self.worker, self.speed_worker, self.restore_point_created = None, None, False
        self.settings = SettingsManager.load_settings()

        mw = QWidget()
        self.setCentralWidget(mw)
        ml = QHBoxLayout(mw)
        ml.setContentsMargins(0,0,0,0); ml.setSpacing(0)

        self.setup_sidebar(ml)
        self.setup_content(ml)
        
        self.monitor = SysMonitor()
        self.monitor.stats.connect(self.update_stats)
        self.monitor.start()
        
        self.log_to_box(f"Sistema Iniciado. GPU: {self.monitor.hw.full_gpu_name}")

    def log_to_box(self, t):
        self.log_box.append(t)
        self.log_box.verticalScrollBar().setValue(self.log_box.verticalScrollBar().maximum())

    def closeEvent(self, e):
        if self.monitor: self.monitor.stop()
        if self.worker: self.worker.stop()
        if self.speed_worker: self.speed_worker.stop()
        e.accept()

    def setup_sidebar(self, pl):
        sb = QFrame()
        sb.setObjectName("Sidebar"); sb.setFixedWidth(240)
        vl = QVBoxLayout(sb); vl.setContentsMargins(0,20,0,20)
        
        lb = QHBoxLayout(); lb.setContentsMargins(20,0,20,20)
        il = QLabel()
        if HAS_ICONS: il.setPixmap(qta.icon('fa5s.tools', color='white').pixmap(24,24))
        tl = QLabel("WinRepair PRO"); tl.setObjectName("LogoText")
        lb.addWidget(il); lb.addWidget(tl); vl.addLayout(lb)

        menus = [("Visão Geral",'fa5s.chart-pie',0), ("Sistema",'fa5s.cogs',1),
                 ("Rede",'fa5s.wifi',2), ("Limpeza",'fa5s.broom',3), ("Teste Net",'fa5s.tachometer-alt',4)]
        
        for t,i,idx in menus:
            b = QPushButton(f"  {t}")
            b.setProperty("class","MenuBtn")
            if HAS_ICONS: b.setIcon(qta.icon(i, color='#8f92a1'))
            b.setIconSize(QSize(18,18)); b.setCheckable(True); b.setAutoExclusive(True)
            b.clicked.connect(lambda _,x=idx: self.pages.setCurrentIndex(x))
            vl.addWidget(b)
        vl.addStretch(); pl.addWidget(sb)

    def setup_content(self, pl):
        ca = QWidget()
        vl = QVBoxLayout(ca); vl.setContentsMargins(30,20,30,0); vl.setSpacing(20)

        # Header
        h = QFrame(); h.setObjectName("HeaderFrame"); h.setFixedHeight(160)
        hl = QHBoxLayout(h); hl.setContentsMargins(20,10,20,10)
        
        il = QVBoxLayout()
        w = QLabel("Painel de Monitoramento")
        w.setStyleSheet(f"color:{COLORS['accent']};font-size:20px;font-weight:bold")
        d = QLabel("Status do hardware e diagnósticos."); d.setStyleSheet("color:#8f92a1;font-size:13px")
        il.addWidget(w); il.addWidget(d); il.addStretch(); hl.addLayout(il); hl.addStretch()
        
        self.g_cpu = RadialGauge("CPU", COLORS['accent'])
        self.g_ram = RadialGauge("RAM", COLORS['ram_color'])
        self.g_disk = RadialGauge("DISCO", COLORS['disk_color'])
        self.g_gpu = RadialGauge("GPU", COLORS['gpu_color'])
        
        for g in [self.g_cpu, self.g_ram, self.g_disk, self.g_gpu]:
            hl.addWidget(g); hl.addSpacing(20)
        vl.addWidget(h)

        # Configuração das Páginas com Caminhos Dinâmicos
        self.pages = QStackedWidget()
        self.pages.addWidget(self.create_grid([
            ("Corrigir Windows", "fa5s.compact-disc", "Repara imagem do Windows (DISM).", "CRÍTICO", "DISM /Online /Cleanup-Image /RestoreHealth"),
            ("Verificar Disco", "fa5s.hdd", "Agenda CHKDSK no boot.", "MÉDIO", "chkdsk C: /f /r /x"),
            ("Flush DNS", "fa5s.globe", "Limpa cache DNS.", "BAIXO", "ipconfig /flushdns"),
            ("Limpar TEMP", "fa5s.trash", "Limpa TEMP do usuário.", "BAIXO", lambda: SafeUtils.clean_folder(os.environ.get('TEMP')))
        ]))
        self.pages.addWidget(self.create_grid([
            ("SFC Scan", "fa5s.search", "Verifica arquivos sistema.", "MÉDIO", "sfc /scannow"),
            ("Reparo Componentes", "fa5s.cogs", "Limpa Component Store.", "CRÍTICO", "DISM /Online /Cleanup-Image /StartComponentCleanup"),
            ("Reparar WMI", "fa5s.tools", "Recompila WMI.", "MÉDIO", "winmgmt /salvagerepository"),
            ("Criar Backup", "fa5s.history", "Ponto de Restauração.", "BAIXO", lambda: self.create_restore_wrapper())
        ]))
        self.pages.addWidget(self.create_grid([
            ("Reset TCP/IP", "fa5s.wifi", "Reinstala TCP/IP.", "MÉDIO", "netsh int ip reset"),
            ("Reset Winsock", "fa5s.plug", "Destrava conexões.", "MÉDIO", "netsh winsock reset"),
            ("Renovar IP", "fa5s.sync", "IPConfig Renew.", "BAIXO", "ipconfig /release && ipconfig /renew"),
            ("Ping Teste", "fa5s.network-wired", "Testa conectividade.", "BAIXO", "ping 8.8.8.8")
        ]))
        
        # Uso de SafeUtils.get_system_path para caminhos do Windows
        self.pages.addWidget(self.create_grid([
            ("Limpar Temp User", "fa5s.trash", "Limpa %TEMP%.", "BAIXO", lambda: SafeUtils.clean_folder(os.environ.get('TEMP'))),
            ("Limpar Temp Win", "fa5s.trash-alt", "Limpa Windows/Temp.", "BAIXO", lambda: SafeUtils.clean_folder(SafeUtils.get_system_path("Temp"))),
            ("Esvaziar Lixeira", "fa5s.recycle", "Limpa Lixeira.", "BAIXO", lambda: SafeUtils.empty_recycle_bin()),
            ("Limpar Prefetch", "fa5s.bolt", "Otimiza boot.", "MÉDIO", lambda: SafeUtils.clean_folder(SafeUtils.get_system_path("Prefetch")))
        ]))
        self.pages.addWidget(self.create_speed_page())
        vl.addWidget(self.pages)

        # Log
        self.log_box = QTextEdit(); self.log_box.setMaximumHeight(80)
        self.log_box.setReadOnly(True); self.log_box.setPlaceholderText("Aguardando...")
        vl.addWidget(self.log_box)

        # Footer
        f = QFrame(); f.setObjectName("Footer"); f.setFixedHeight(40)
        fl = QHBoxLayout(f)
        self.lbl_s = QLabel("Pronto"); self.lbl_s.setStyleSheet("color:#8f92a1")
        self.btn_c = QPushButton("CANCELAR"); self.btn_c.setFixedSize(120,26); self.btn_c.hide()
        self.btn_c.setStyleSheet(f"background:{COLORS['danger']};color:white;border-radius:4px;font-weight:bold")
        self.btn_c.clicked.connect(self.stop_proc)
        self.pb = QProgressBar(); self.pb.setFixedWidth(150); self.pb.hide()
        
        fl.addWidget(self.lbl_s); fl.addStretch(); fl.addWidget(self.btn_c); fl.addWidget(self.pb)
        vl.addWidget(f); pl.addWidget(ca)

    def create_grid(self, data):
        p = QWidget(); g = QGridLayout(p); g.setSpacing(15); g.setAlignment(Qt.AlignTop)
        for i, (t,ic,d,r,a) in enumerate(data):
            c = DashboardCard(t,ic,d,r,a)
            c.clicked.connect(lambda act=a, ti=t, py=callable(a), ri=r: self.run_mod(act,ti,py,ri))
            g.addWidget(c, i//4, i%4)
        return p

    def create_speed_page(self):
        p = QWidget(); l = QVBoxLayout(p); l.setAlignment(Qt.AlignTop)
        l.addWidget(QLabel("Teste de Conexão", styleSheet=f"color:{COLORS['text_gray']};font-size:16px;font-weight:bold"))
        
        gl = QHBoxLayout(); gl.addStretch()
        self.sp_p = RadialGauge("PING", COLORS['ping_color'], "ms", 200)
        self.sp_d = RadialGauge("DOWNLOAD", COLORS['accent'], "Mbps", 100)
        self.sp_u = RadialGauge("UPLOAD", COLORS['ram_color'], "Mbps", 50)
        for x in [self.sp_p, self.sp_d, self.sp_u]: gl.addWidget(x)
        gl.addStretch(); l.addLayout(gl)
        
        b = QPushButton("INICIAR TESTE")
        b.setFixedSize(160,40); b.clicked.connect(self.run_speed)
        b.setStyleSheet(f"background:{COLORS['card_bg']};color:{COLORS['accent']};border:2px solid {COLORS['accent']};border-radius:20px;font-weight:bold")
        bl = QHBoxLayout(); bl.addStretch(); bl.addWidget(b); bl.addStretch(); l.addLayout(bl); l.addStretch()
        return p

    def update_stats(self, cpu, ram, disk, gpu):
        self.g_cpu.set_value(cpu['use'])
        c_temp = f"{cpu['temp']}°C" if cpu['temp'] else "N/A"
        self.g_cpu.setToolTip(f"""
            <b>Processador (CPU)</b><br>
            Cérebro do computador.<br>
            <hr>
            Uso: {cpu['use']}% (Ideal: &lt; 80%)<br>
            Freq: {cpu['freq']:.0f} MHz<br>
            Temp: {c_temp} (Alerta: &gt; 85°C)
        """)
        
        self.g_ram.set_value(ram['use'])
        self.g_ram.setToolTip(f"""
            <b>Memória RAM</b><br>
            Armazenamento temporário rápido.<br>
            <hr>
            Uso: {ram['use']}%<br>
            Usado: {ram['used_gb']:.1f} GB<br>
            Disponível: {(ram['total_gb'] - ram['used_gb']):.1f} GB<br>
            <i>Dica: Feche abas do navegador se alto.</i>
        """)
        
        self.g_disk.set_value(disk['use'])
        # Nome dinâmico no Tooltip do Disco
        sys_drive = os.environ.get("SystemDrive", "C:")
        self.g_disk.setToolTip(f"""
            <b>Disco do Sistema ({sys_drive})</b><br>
            Seus arquivos e sistema.<br>
            <hr>
            Uso: {disk['use']}%<br>
            Livre: {disk['free_gb']:.1f} GB<br>
            <i>Recomendado manter 15% livre.</i>
        """)
        
        if gpu['load'] >= 0:
            self.g_gpu.set_value(gpu['load'])
        else:
            self.g_gpu.set_value(-1, self.monitor.hw.smart_gpu_name)

        g_temp = f"{gpu['temp']}°C" if gpu['temp'] else "N/A"
        g_mem = f"{gpu['mem_used']} MB" if gpu['mem_total'] > 0 else "N/A"
        
        self.g_gpu.setToolTip(f"""
            <b>{self.monitor.hw.full_gpu_name}</b><br>
            Processamento gráfico/vídeo.<br>
            <hr>
            Carga: {gpu['load'] if gpu['load']>=0 else 'N/A'}%<br>
            Temp: {g_temp} (Máx: 90°C)<br>
            VRAM Usada: {g_mem}
        """)

    def create_restore_wrapper(self):
        s, m = SafeUtils.create_restore_point("WinRepair_Manual")
        return m

    def run_mod(self, cmd, title, is_py, risk="BAIXO"):
        if self.worker or self.speed_worker: return QMessageBox.warning(self,"Ocupado","Aguarde.")
        
        if risk != "BAIXO" and not self.settings.get("dont_show_confirm"):
            b = QMessageBox(self); b.setWindowTitle("Confirmar"); b.setText(f"Executar: {title}?")
            c = QCheckBox("Não perguntar mais"); b.setCheckBox(c); b.setStandardButtons(QMessageBox.Yes|QMessageBox.No)
            if b.exec_() != QMessageBox.Yes: return
            if c.isChecked(): self.settings["dont_show_confirm"] = True

        if risk == "CRÍTICO" and not self.restore_point_created:
            if QMessageBox.question(self,"Backup","Criar Ponto de Restauração?",QMessageBox.Yes|QMessageBox.No) == QMessageBox.Yes:
                self.log_to_box("⏳ Criando backup..."); SafeUtils.create_restore_point(); self.restore_point_created = True

        self.btn_c.show(); self.pb.show(); self.pb.setRange(0,0); self.log_box.clear(); self.log_to_box(f"🚀 {title}...")
        self.worker = Worker(cmd, is_py, cmd if is_py else None)
        self.worker.log_signal.connect(self.log_to_box); self.worker.finished_signal.connect(self.done)
        self.worker.start()

    def run_speed(self):
        if self.worker or self.speed_worker: return
        self.sender().setEnabled(False); self.log_box.clear(); self.log_to_box("🚀 Iniciando SpeedTest..."); self.btn_c.show()
        self.speed_worker = SpeedTestWorker()
        self.speed_worker.log_signal.connect(self.log_to_box)
        self.speed_worker.progress_ping.connect(lambda v: self.sp_p.set_value(v))
        self.speed_worker.progress_down.connect(lambda v: self.sp_d.set_value(v))
        self.speed_worker.progress_up.connect(lambda v: self.sp_u.set_value(v))
        self.speed_worker.finished_signal.connect(lambda: [self.sender().setEnabled(True), self.done()])
        self.speed_worker.start()

    def stop_proc(self):
        if self.worker: self.worker.stop()
        if self.speed_worker: self.speed_worker.stop()
        self.log_to_box("🛑 Cancelado."); QTimer.singleShot(1000, self.done)

    def done(self):
        self.worker = None; self.speed_worker = None; self.btn_c.hide(); self.pb.hide(); SettingsManager.add_history("Ação", "Fim")

if __name__ == "__main__":
    if not ctypes.windll.shell32.IsUserAnAdmin():
        # Re-executa como admin se necessário (apenas Windows)
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, " ".join(sys.argv), None, 1); sys.exit()
    app = QApplication(sys.argv); win = MainWindow(); win.show(); sys.exit(app.exec_())