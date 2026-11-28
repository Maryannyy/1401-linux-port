"""1401 for Linux — PyQt6 desktop GUI for scanning hardware, building OpenCore EFI,
viewing BIOS steps, and creating a bootable macOS USB installer stick."""
import io
import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

from PyQt6.QtCore import Qt, QThread, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from linux_app.i18n import STRINGS, detect_default_language  # noqa: E402

DATA_DIR = Path.home() / ".local" / "share" / "nullmoth-linux" / "1401"
SCAN_DIR = DATA_DIR / "scan"
EFI_DIR = DATA_DIR / "efi"
GUIDE_PATH = DATA_DIR / "guide.html"
SETTINGS_PATH = DATA_DIR / "settings.json"


def load_settings() -> dict:
    defaults = {
        "language": detect_default_language(),
        "theme": "dark",
        "allow_large_usb": False,
        "experimental_drivers": False,
        "auto_open_efi": False,
    }
    if SETTINGS_PATH.is_file():
        try:
            saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(saved, dict):
                defaults.update(saved)
        except Exception:  # noqa: BLE001
            pass
    if defaults["language"] not in STRINGS:
        defaults["language"] = "en"
    if defaults["theme"] not in ("dark", "light"):
        defaults["theme"] = "dark"
    return defaults


def save_settings(settings: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")


class _StreamRedirect(io.TextIOBase):
    def __init__(self, emit_fn):
        super().__init__()
        self._emit = emit_fn
        self._buf = ""

    def write(self, s):
        if not s:
            return 0
        self._buf += s
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self._emit(line)
        return len(s)

    def flush(self):
        if self._buf:
            self._emit(self._buf)
            self._buf = ""


class WorkerThread(QThread):
    log_line = pyqtSignal(str)
    finished_ok = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        old_out, old_err = sys.stdout, sys.stderr
        redir = _StreamRedirect(self.log_line.emit)
        sys.stdout = redir
        sys.stderr = redir
        try:
            res = self._fn(self.log_line.emit)
            redir.flush()
            self.finished_ok.emit(res)
        except Exception as exc:  # noqa: BLE001
            redir.flush()
            self.log_line.emit(traceback.format_exc())
            self.failed.emit(str(exc) or type(exc).__name__)
        finally:
            sys.stdout = old_out
            sys.stderr = old_err


class SettingsDialog(QDialog):
    cache_cleared = pyqtSignal()

    def __init__(self, settings: dict, tr, parent=None):
        super().__init__(parent)
        self._settings = dict(settings)
        self._tr = tr
        self.setWindowTitle(tr("settings_title"))
        self.setMinimumWidth(440)
        self._build_ui()

    def _build_ui(self):
        tr = self._tr
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        lang_row = QHBoxLayout()
        lang_row.addWidget(QLabel(tr("settings_lang")))
        self.combo_lang = QComboBox()
        self.combo_lang.addItem("Русский", "ru")
        self.combo_lang.addItem("English", "en")
        idx = self.combo_lang.findData(self._settings["language"])
        if idx >= 0:
            self.combo_lang.setCurrentIndex(idx)
        lang_row.addWidget(self.combo_lang, stretch=1)
        layout.addLayout(lang_row)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel(tr("settings_theme")))
        self.combo_theme = QComboBox()
        self.combo_theme.addItem(tr("theme_dark"), "dark")
        self.combo_theme.addItem(tr("theme_light"), "light")
        idx_t = self.combo_theme.findData(self._settings["theme"])
        if idx_t >= 0:
            self.combo_theme.setCurrentIndex(idx_t)
        theme_row.addWidget(self.combo_theme, stretch=1)
        layout.addLayout(theme_row)

        self.chk_large_usb = QCheckBox(tr("settings_large_usb"))
        self.chk_large_usb.setChecked(bool(self._settings.get("allow_large_usb")))
        layout.addWidget(self.chk_large_usb)

        self.chk_exp_drivers = QCheckBox(tr("settings_exp_drivers"))
        self.chk_exp_drivers.setChecked(bool(self._settings.get("experimental_drivers")))
        layout.addWidget(self.chk_exp_drivers)

        self.chk_auto_open = QCheckBox(tr("settings_auto_open_efi"))
        self.chk_auto_open.setChecked(bool(self._settings.get("auto_open_efi")))
        layout.addWidget(self.chk_auto_open)

        btn_clear = QPushButton(tr("settings_clear_cache"))
        btn_clear.setObjectName("dangerBtn")
        btn_clear.clicked.connect(self._on_clear_cache)
        layout.addWidget(btn_clear)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        btn_cancel = QPushButton(tr("btn_cancel"))
        btn_cancel.setObjectName("secondaryBtn")
        btn_cancel.clicked.connect(self.reject)
        btn_save = QPushButton(tr("btn_save"))
        btn_save.clicked.connect(self._on_save)
        btn_row.addWidget(btn_cancel)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

    def _on_clear_cache(self):
        tr = self._tr
        ans = QMessageBox.question(
            self,
            tr("settings_clear_confirm_title"),
            tr("settings_clear_confirm_msg"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans == QMessageBox.StandardButton.Yes:
            for p in (SCAN_DIR, EFI_DIR):
                if p.exists():
                    shutil.rmtree(p, ignore_errors=True)
            for f in (GUIDE_PATH, DATA_DIR / "build-result.json"):
                if f.exists():
                    f.unlink(missing_ok=True)
            self.cache_cleared.emit()
            QMessageBox.information(self, tr("settings_clear_confirm_title"), tr("settings_cleared"))

    def _on_save(self):
        self._settings["language"] = self.combo_lang.currentData()
        self._settings["theme"] = self.combo_theme.currentData()
        self._settings["allow_large_usb"] = self.chk_large_usb.isChecked()
        self._settings["experimental_drivers"] = self.chk_exp_drivers.isChecked()
        self._settings["auto_open_efi"] = self.chk_auto_open.isChecked()
        self.accept()

    def result_settings(self) -> dict:
        return self._settings


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._settings = load_settings()
        self._worker = None
        self._last_build_result = None
        self._usb_disks = []

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.resize(940, 700)
        self._build_ui()
        self._retranslate_ui()
        self._apply_theme()
        self._refresh_scan_summary()
        self._refresh_usb_list()

    def _tr(self, key: str, **kwargs) -> str:
        lang = self._settings.get("language", "en")
        text = STRINGS.get(lang, STRINGS["en"]).get(key, key)
        return text.format(**kwargs) if kwargs else text

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 12)
        root.setSpacing(10)

        top_bar = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.header_lbl = QLabel()
        self.header_lbl.setFont(QFont("Sans Serif", 18, QFont.Weight.Bold))
        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setObjectName("subtitleLabel")
        title_col.addWidget(self.header_lbl)
        title_col.addWidget(self.subtitle_lbl)
        top_bar.addLayout(title_col, stretch=1)

        self.btn_settings = QPushButton()
        self.btn_settings.setObjectName("secondaryBtn")
        self.btn_settings.setMinimumHeight(34)
        self.btn_settings.clicked.connect(self._on_settings)
        top_bar.addWidget(self.btn_settings, alignment=Qt.AlignmentFlag.AlignTop)
        root.addLayout(top_bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        root.addWidget(splitter, stretch=1)

        self.tabs = QTabWidget()
        splitter.addWidget(self.tabs)

        self._build_tab_scan()
        self._build_tab_build()
        self._build_tab_guide()
        self._build_tab_usb()

        self.log_box = QGroupBox()
        log_layout = QVBoxLayout(self.log_box)
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setFont(QFont("Monospace", 9))
        log_layout.addWidget(self.log_view)
        splitter.addWidget(self.log_box)
        splitter.setSizes([420, 200])

        bottom = QHBoxLayout()
        self.status_label = QLabel()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedWidth(220)
        self.progress.setVisible(False)
        bottom.addWidget(self.status_label, stretch=1)
        bottom.addWidget(self.progress)
        root.addLayout(bottom)

    def _build_tab_scan(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        self.scan_desc = QLabel()
        self.scan_desc.setWordWrap(True)
        layout.addWidget(self.scan_desc)

        self.btn_scan = QPushButton()
        self.btn_scan.setMinimumHeight(40)
        self.btn_scan.clicked.connect(self._on_scan)
        layout.addWidget(self.btn_scan)

        self.scan_box = QGroupBox()
        box_layout = QVBoxLayout(self.scan_box)
        self.scan_summary = QLabel()
        self.scan_summary.setWordWrap(True)
        self.scan_summary.setTextFormat(Qt.TextFormat.RichText)
        box_layout.addWidget(self.scan_summary)
        layout.addWidget(self.scan_box)
        layout.addStretch(1)

        self.tabs.addTab(tab, "")

    def _build_tab_build(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        self.build_desc = QLabel()
        self.build_desc.setWordWrap(True)
        layout.addWidget(self.build_desc)

        row = QHBoxLayout()
        self.lbl_macos = QLabel()
        row.addWidget(self.lbl_macos)
        self.combo_macos = QComboBox()
        self.combo_macos.addItem("", "")
        self.combo_macos.addItem("macOS 15 Sequoia", "24")
        self.combo_macos.addItem("macOS 26 Tahoe", "25")
        self.combo_macos.addItem("macOS 14 Sonoma", "23")
        self.combo_macos.addItem("macOS 13 Ventura", "22")
        row.addWidget(self.combo_macos, stretch=1)
        layout.addLayout(row)

        self.chk_external = QCheckBox()
        self.chk_new_id = QCheckBox()
        self.chk_legacy = QCheckBox()
        layout.addWidget(self.chk_external)
        layout.addWidget(self.chk_new_id)
        layout.addWidget(self.chk_legacy)

        btns = QHBoxLayout()
        self.btn_build = QPushButton()
        self.btn_build.setMinimumHeight(40)
        self.btn_build.clicked.connect(self._on_build)
        self.btn_open_efi = QPushButton()
        self.btn_open_efi.setMinimumHeight(40)
        self.btn_open_efi.setEnabled((EFI_DIR / "EFI").is_dir())
        self.btn_open_efi.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(EFI_DIR)))
        )
        btns.addWidget(self.btn_build, stretch=2)
        btns.addWidget(self.btn_open_efi, stretch=1)
        layout.addLayout(btns)

        self.build_summary = QLabel()
        self.build_summary.setWordWrap(True)
        self.build_summary.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(self.build_summary)
        layout.addStretch(1)

        self.tabs.addTab(tab, "")

    def _build_tab_guide(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)

        self.guide_desc = QLabel()
        self.guide_desc.setWordWrap(True)
        layout.addWidget(self.guide_desc)

        self.btn_guide = QPushButton()
        self.btn_guide.setMinimumHeight(40)
        self.btn_guide.clicked.connect(self._on_guide)
        layout.addWidget(self.btn_guide)

        self.guide_status = QLabel("")
        self.guide_status.setWordWrap(True)
        layout.addWidget(self.guide_status)
        layout.addStretch(1)

        self.tabs.addTab(tab, "")

    def _build_tab_usb(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        self.usb_warn = QLabel()
        self.usb_warn.setWordWrap(True)
        layout.addWidget(self.usb_warn)

        top_row = QHBoxLayout()
        self.lbl_usb_avail = QLabel()
        top_row.addWidget(self.lbl_usb_avail)
        self.btn_usb_refresh = QPushButton()
        self.btn_usb_refresh.clicked.connect(self._refresh_usb_list)
        top_row.addStretch(1)
        top_row.addWidget(self.btn_usb_refresh)
        layout.addLayout(top_row)

        self.usb_list = QListWidget()
        layout.addWidget(self.usb_list, stretch=1)

        self.btn_write_usb = QPushButton()
        self.btn_write_usb.setMinimumHeight(42)
        self.btn_write_usb.clicked.connect(self._on_write_usb)
        layout.addWidget(self.btn_write_usb)

        self.tabs.addTab(tab, "")

    def _retranslate_ui(self):
        tr = self._tr
        self.setWindowTitle(tr("window_title"))
        self.header_lbl.setText(tr("header_title"))
        self.subtitle_lbl.setText(tr("header_subtitle"))
        self.btn_settings.setText(tr("btn_settings"))
        self.log_box.setTitle(tr("log_box"))
        self.status_label.setText(tr("status_ready"))

        self.tabs.setTabText(0, tr("tab_scan"))
        self.tabs.setTabText(1, tr("tab_build"))
        self.tabs.setTabText(2, tr("tab_guide"))
        self.tabs.setTabText(3, tr("tab_usb"))

        self.scan_desc.setText(tr("scan_desc"))
        self.btn_scan.setText(tr("btn_scan"))
        self.scan_box.setTitle(tr("scan_group"))

        self.build_desc.setText(tr("build_desc"))
        self.lbl_macos.setText(tr("label_macos"))
        self.combo_macos.setItemText(0, tr("macos_auto"))
        self.chk_external.setText(tr("chk_external"))
        self.chk_new_id.setText(tr("chk_new_id"))
        self.chk_legacy.setText(tr("chk_legacy"))
        self.btn_build.setText(tr("btn_build"))
        self.btn_open_efi.setText(tr("btn_open_efi"))
        if not self._last_build_result:
            self.build_summary.setText(tr("build_not_run"))
        else:
            r = self._last_build_result
            self.build_summary.setText(
                tr(
                    "build_summary_ok",
                    ver=r.get("macos_version", ""),
                    smbios=r.get("smbios", ""),
                    oclp=tr("yes") if r.get("needs_oclp") else tr("no"),
                )
            )

        self.guide_desc.setText(tr("guide_desc"))
        self.btn_guide.setText(tr("btn_guide"))

        self.usb_warn.setText(tr("usb_desc"))
        self.lbl_usb_avail.setText(tr("usb_avail"))
        self.btn_usb_refresh.setText(tr("btn_usb_refresh"))
        self.btn_write_usb.setText(tr("btn_write_usb"))

        self._refresh_scan_summary()
        self._refresh_usb_list()

    def _apply_theme(self):
        if self._settings.get("theme") == "light":
            self.setStyleSheet("""
                QMainWindow, QWidget, QDialog { background-color: #f4f6f9; color: #1b222c; font-size: 13px; }
                QLabel#subtitleLabel { color: #526071; }
                QTabWidget::pane { border: 1px solid #d0d7de; border-radius: 6px; padding: 10px; background: #ffffff; }
                QTabBar::tab { background: #e6ebf1; color: #424e5e; padding: 8px 16px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 4px; }
                QTabBar::tab:selected { background: #ffffff; color: #1b222c; font-weight: bold; }
                QGroupBox { border: 1px solid #d0d7de; border-radius: 6px; margin-top: 10px; padding-top: 14px; font-weight: bold; }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #1f5fd0; }
                QPushButton { background-color: #2563eb; color: #ffffff; border: none; border-radius: 6px; padding: 8px 14px; font-weight: bold; }
                QPushButton:hover { background-color: #1d4ed8; }
                QPushButton:disabled { background-color: #cbd5e1; color: #64748b; }
                QPushButton#secondaryBtn { background-color: #e2e8f0; color: #1e293b; }
                QPushButton#secondaryBtn:hover { background-color: #cbd5e1; }
                QPushButton#dangerBtn { background-color: #dc2626; color: #ffffff; }
                QPushButton#dangerBtn:hover { background-color: #b91c1c; }
                QComboBox, QListWidget, QPlainTextEdit { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 6px; padding: 6px; color: #1b222c; }
                QProgressBar { border: 1px solid #cbd5e1; border-radius: 5px; background: #e2e8f0; text-align: center; }
                QProgressBar::chunk { background-color: #2563eb; border-radius: 4px; }
            """)
        else:
            self.setStyleSheet("""
                QMainWindow, QWidget, QDialog { background-color: #161922; color: #e6edf3; font-size: 13px; }
                QLabel#subtitleLabel { color: #9aa5b1; }
                QTabWidget::pane { border: 1px solid #2b3245; border-radius: 6px; padding: 10px; }
                QTabBar::tab { background: #1f2430; color: #9aa5b1; padding: 8px 16px; border-top-left-radius: 6px; border-top-right-radius: 6px; margin-right: 4px; }
                QTabBar::tab:selected { background: #2b3245; color: #ffffff; font-weight: bold; }
                QGroupBox { border: 1px solid #2b3245; border-radius: 6px; margin-top: 10px; padding-top: 14px; font-weight: bold; }
                QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #9cc4ff; }
                QPushButton { background-color: #3b6ef6; color: #ffffff; border: none; border-radius: 6px; padding: 8px 14px; font-weight: bold; }
                QPushButton:hover { background-color: #5080ff; }
                QPushButton:disabled { background-color: #2b3245; color: #6b7688; }
                QPushButton#secondaryBtn { background-color: #252b3b; color: #e6edf3; }
                QPushButton#secondaryBtn:hover { background-color: #323a4f; }
                QPushButton#dangerBtn { background-color: #b91c1c; color: #ffffff; }
                QPushButton#dangerBtn:hover { background-color: #dc2626; }
                QComboBox, QListWidget, QPlainTextEdit { background-color: #10131a; border: 1px solid #2b3245; border-radius: 6px; padding: 6px; color: #e6edf3; }
                QProgressBar { border: 1px solid #2b3245; border-radius: 5px; background: #10131a; text-align: center; }
                QProgressBar::chunk { background-color: #3b6ef6; border-radius: 4px; }
            """)

    def _on_settings(self):
        dlg = SettingsDialog(self._settings, self._tr, self)
        dlg.cache_cleared.connect(self._on_cache_cleared)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._settings = dlg.result_settings()
            save_settings(self._settings)
            self._apply_theme()
            self._retranslate_ui()

    def _on_cache_cleared(self):
        self._last_build_result = None
        self.btn_open_efi.setEnabled(False)
        self.guide_status.setText("")
        self._refresh_scan_summary()
        self.build_summary.setText(self._tr("build_not_run"))

    def _summarize_report(self, report_path: Path) -> str:
        tr = self._tr
        if not report_path.is_file():
            return tr("scan_not_run")
        try:
            r = json.loads(report_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            return tr("scan_read_err", err=exc)

        cpu = r.get("CPU") or {}
        cpu_name = cpu.get("Processor Name") or next(iter(cpu.keys()), tr("scan_unknown_cpu"))
        mb = r.get("Motherboard") or {}
        mb_name = mb.get("Name") or mb.get("Product") or tr("scan_unknown_mb")
        gpus = r.get("GPU") or {}
        gpu_names = ", ".join(gpus.keys()) if isinstance(gpus, dict) and gpus else tr("scan_none")
        drives = r.get("Storage Drives") or {}
        drive_str = ", ".join(
            f"{v.get('Model', k)} ({v.get('Bus Type', '?')})"
            for k, v in drives.items()
            if isinstance(v, dict)
        ) or tr("scan_no_drives")
        dsdt_ok = (SCAN_DIR / "ACPI" / "DSDT.aml").is_file()
        acpi_text = tr("scan_dsdt_ok") if dsdt_ok else tr("scan_dsdt_missing")
        return (
            f"<b>{tr('scan_cpu')}:</b> {cpu_name}<br>"
            f"<b>{tr('scan_mb')}:</b> {mb_name}<br>"
            f"<b>{tr('scan_gpu')}:</b> {gpu_names}<br>"
            f"<b>{tr('scan_drives')}:</b> {drive_str}<br>"
            f"<b>{tr('scan_acpi')}:</b> {acpi_text}"
        )

    def _set_busy(self, busy: bool, status: str = ""):
        for btn in (self.btn_scan, self.btn_build, self.btn_guide, self.btn_usb_refresh, self.btn_write_usb, self.btn_settings):
            btn.setEnabled(not busy)
        self.progress.setVisible(busy)
        if busy:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 100)
            self.progress.setValue(0)
        if status:
            self.status_label.setText(status)

    def _append_log(self, line: str):
        self.log_view.appendPlainText(line)

    def _refresh_scan_summary(self):
        self.scan_summary.setText(self._summarize_report(SCAN_DIR / "Report.json"))

    def _run_task(self, status_text, fn, on_done):
        if self._worker and self._worker.isRunning():
            return
        self._set_busy(True, status_text)
        self._worker = WorkerThread(fn, self)
        self._worker.log_line.connect(self._append_log)
        self._worker.finished_ok.connect(lambda res: self._handle_done(res, on_done))
        self._worker.failed.connect(self._handle_fail)
        self._worker.start()

    def _handle_done(self, res, on_done):
        self._set_busy(False, self._tr("status_done"))
        on_done(res)

    def _handle_fail(self, err):
        self._set_busy(False, self._tr("status_err", err=err))
        QMessageBox.critical(self, self._tr("err_title"), err)

    def _on_scan(self):
        tr = self._tr

        def task(log):
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            tmp_scan = DATA_DIR / "scan.tmp"
            if tmp_scan.exists():
                shutil.rmtree(tmp_scan)
            proc = subprocess.Popen(
                [sys.executable, "-u", "-m", "p1401.scan", str(tmp_scan)],
                cwd=str(REPO_ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                log(line.rstrip("\r\n"))
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(tr("scan_failed"))
            old_scan = DATA_DIR / "scan.old"
            if old_scan.exists():
                shutil.rmtree(old_scan)
            if SCAN_DIR.exists():
                SCAN_DIR.replace(old_scan)
            tmp_scan.replace(SCAN_DIR)
            if old_scan.exists():
                shutil.rmtree(old_scan, ignore_errors=True)
            return True

        def done(_):
            self._refresh_scan_summary()
            self.status_label.setText(tr("scan_done"))
            self.tabs.setCurrentIndex(1)

        self._run_task(tr("scan_running"), task, done)

    def _on_build(self):
        tr = self._tr
        report_path = SCAN_DIR / "Report.json"
        acpi_dir = SCAN_DIR / "ACPI"
        if not report_path.is_file() or not acpi_dir.is_dir():
            QMessageBox.warning(self, tr("need_scan_title"), tr("need_scan_msg"))
            self.tabs.setCurrentIndex(0)
            return

        macos_ver = self.combo_macos.currentData()
        ext_target = self.chk_external.isChecked()
        new_id = self.chk_new_id.isChecked()
        legacy = self.chk_legacy.isChecked()
        exp_drivers = bool(self._settings.get("experimental_drivers"))

        def task(log):
            result_file = DATA_DIR / "build-result.json"
            if result_file.exists():
                result_file.unlink()
            helper = (
                "import json, sys; from p1401 import engine; "
                "pol = engine.Policy(macos=sys.argv[4], new_identity=(sys.argv[5]=='1'), "
                "legacy=(sys.argv[6]=='1'), external_target=(sys.argv[7]=='1'), "
                "experimental_drivers=(sys.argv[8]=='1')); "
                "res = engine.build(sys.argv[1], sys.argv[2], sys.argv[3], pol, echo=True, download=True); "
                "out = {'ok': res.ok, 'macos_version': res.macos_version, 'smbios': res.smbios, "
                "'needs_oclp': res.needs_oclp, 'error': res.error}; "
                "open(sys.argv[9], 'w', encoding='utf-8').write(json.dumps(out)); "
                "sys.exit(0 if res.ok else 1)"
            )
            proc = subprocess.Popen(
                [
                    sys.executable, "-u", "-c", helper,
                    str(report_path), str(acpi_dir), str(EFI_DIR),
                    macos_ver, "1" if new_id else "0", "1" if legacy else "0",
                    "1" if ext_target else "0", "1" if exp_drivers else "0", str(result_file),
                ],
                cwd=str(REPO_ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                log(line.rstrip("\r\n"))
            rc = proc.wait()
            data = json.loads(result_file.read_text(encoding="utf-8")) if result_file.is_file() else {}
            if rc != 0 or not data.get("ok"):
                raise RuntimeError(data.get("error") or tr("build_failed"))
            return data

        def done(res):
            self._last_build_result = res
            self.btn_open_efi.setEnabled((EFI_DIR / "EFI").is_dir())
            self.build_summary.setText(
                tr(
                    "build_summary_ok",
                    ver=res.get("macos_version", ""),
                    smbios=res.get("smbios", ""),
                    oclp=tr("yes") if res.get("needs_oclp") else tr("no"),
                )
            )
            self.status_label.setText(
                tr("build_done_status", ver=res.get("macos_version", ""), smbios=res.get("smbios", ""))
            )
            if self._settings.get("auto_open_efi") and (EFI_DIR / "EFI").is_dir():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(EFI_DIR)))

        self._run_task(tr("build_running"), task, done)

    def _on_guide(self):
        tr = self._tr
        report_path = SCAN_DIR / "Report.json"
        config_path = EFI_DIR / "EFI" / "OC" / "config.plist"
        if not report_path.is_file() or not config_path.is_file():
            QMessageBox.warning(self, tr("need_scan_build_title"), tr("need_scan_build_msg"))
            return
        try:
            from p1401 import guide  # noqa: PLC0415
            report, config = guide.load(str(report_path), str(config_path))
            macos_ver = self._last_build_result.get("macos_version", "") if self._last_build_result else ""
            steps = guide.build_guide(report, config, macos=macos_ver)
            html = guide.render_html(report, steps, macos=macos_ver, mark=b"")
            GUIDE_PATH.write_text(html, encoding="utf-8")
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(GUIDE_PATH)))
            self.guide_status.setText(tr("guide_saved", path=GUIDE_PATH))
            self.status_label.setText(tr("guide_status_ok"))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, tr("guide_err_title"), str(exc))

    def _refresh_usb_list(self):
        tr = self._tr
        self.usb_list.clear()
        allow_large = bool(self._settings.get("allow_large_usb"))
        try:
            from p1401 import usbwriter_linux  # noqa: PLC0415
            self._usb_disks = usbwriter_linux.list_usb_disks(allow_large=allow_large)
        except Exception as exc:  # noqa: BLE001
            self._append_log(tr("usb_err_log", err=exc))
            self._usb_disks = []

        if not self._usb_disks:
            item = QListWidgetItem(tr("usb_none"))
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.usb_list.addItem(item)
            return

        for idx, d in enumerate(self._usb_disks):
            status = tr("usb_ready") if d["safe"] else tr("usb_blocked", reason=d["reason"])
            text = f"{d['path']} — {d['model']} ({d['size_gib']} GiB) [{status}]"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, idx)
            if not d["safe"]:
                item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.usb_list.addItem(item)

    def _on_write_usb(self):
        tr = self._tr
        if not (EFI_DIR / "EFI").is_dir():
            QMessageBox.warning(self, tr("need_efi_title"), tr("need_efi_msg"))
            self.tabs.setCurrentIndex(1)
            return
        cur = self.usb_list.currentItem()
        if not cur or cur.data(Qt.ItemDataRole.UserRole) is None:
            QMessageBox.warning(self, tr("no_usb_title"), tr("no_usb_msg"))
            return
        disk = self._usb_disks[cur.data(Qt.ItemDataRole.UserRole)]

        ans = QMessageBox.warning(
            self,
            tr("confirm_erase_title"),
            tr("confirm_erase_msg", path=disk["path"], model=disk["model"], size=disk["size_gib"]),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if ans != QMessageBox.StandardButton.Yes:
            return

        macos_ver = self._last_build_result.get("macos_version", "") if self._last_build_result else self.combo_macos.currentData()
        allow_large = bool(self._settings.get("allow_large_usb"))

        def task(log):
            from p1401 import usbwriter_linux  # noqa: PLC0415
            usbwriter_linux.write_stick(
                disk["path"],
                str(EFI_DIR),
                macos_version=macos_ver,
                allow_large=allow_large,
                expected_serial=disk["serial"],
                expected_size=disk["size"],
                log=log,
            )
            return disk["path"]

        def done(path):
            QMessageBox.information(self, tr("usb_done_title"), tr("usb_done_msg", path=path))
            self.status_label.setText(tr("usb_done_status", path=path))
            self._refresh_usb_list()

        self._run_task(tr("usb_writing", path=disk["path"]), task, done)


def main():
    app = QApplication(sys.argv)
    icon_path = REPO_ROOT / "linux_app" / "icon.svg"
    if icon_path.is_file():
        app.setWindowIcon(QIcon(str(icon_path)))
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
