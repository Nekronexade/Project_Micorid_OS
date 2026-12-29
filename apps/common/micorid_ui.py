"""Shared Horizon Qt styling and asynchronous process helpers."""
import json
import sys
from pathlib import Path
from PyQt6.QtCore import QObject, QProcess, QSettings
from PyQt6.QtWidgets import QMessageBox

ACCENTS = {"Lavender": "#C8A8FF", "Coral": "#FF9E94", "Teal": "#79D8D0", "Violet": "#A879F4"}

TOKEN_FILE = Path("/usr/share/micorid/horizon-tokens.json")
FALLBACK = {
    "dark": {"background":"#0D0912","surface":"#1B1224","surfaceRaised":"#261A33",
             "text":"#F6F0FA","muted":"#BDAFC9","outline":"#493956",
             "accent":"#C8A8FF","coral":"#FF9E94"},
    "light": {"background":"#F7F1FA","surface":"#FFFBFF","surfaceRaised":"#F0E6F7",
              "text":"#24152F","muted":"#6F5C7A","outline":"#D8C8E2",
              "accent":"#7442A8","coral":"#C65359"}
}


def load_tokens():
    try:
        data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        for mode in ("dark", "light"):
            if not all(key in data[mode] for key in FALLBACK[mode]):
                raise ValueError("Incomplete Horizon palette")
        return data
    except (OSError, ValueError, TypeError, KeyError):
        return FALLBACK


def style(app):
    settings = QSettings("micorid", "desktop")
    mode = "dark" if settings.value("dark", True, type=bool) else "light"
    tokens = load_tokens()[mode]
    accent = settings.value("accent", tokens["accent"])
    if not isinstance(accent, str) or len(accent) != 7 or not accent.startswith("#"):
        accent = tokens["accent"]
    bg = tokens["background"]
    surface = tokens["surface"]
    raised = tokens["surfaceRaised"]
    text = tokens["text"]
    muted = tokens["muted"]
    outline = tokens["outline"]
    coral = tokens["coral"]

    app.setStyle("Fusion")
    app.setStyleSheet(f"""
    QWidget {{ color: {text}; font-family: 'Noto Sans', 'DejaVu Sans'; font-size: 10pt; }}
    QMainWindow, QDialog, QScrollArea, QMenu {{ background: {bg}; }}
    QFrame#card {{ background: {surface}; border: 1px solid {outline}; border-radius: 18px; }}
    QGroupBox {{ border: 1px solid {outline}; border-radius: 14px; margin-top: 12px; padding: 12px; }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 5px; color: {muted}; }}
    QPushButton, QToolButton, QLineEdit, QComboBox, QSpinBox {{
      background: {raised}; border: 1px solid {outline}; border-radius: 12px; padding: 8px 14px; }}
    QPushButton:hover, QToolButton:hover {{ border-color: {accent}; }}
    QPushButton:pressed, QPushButton:checked {{ background: {accent}; color: {bg}; }}
    QPushButton#primary {{ background: {accent}; color: {bg}; border: none; font-weight: 600; }}
    QPushButton#destructive {{ background: {coral}; color: {bg}; border: none; font-weight: 600; }}
    QLineEdit:focus, QComboBox:focus {{ border: 2px solid {accent}; }}
    QTabWidget::pane {{ border: 1px solid {outline}; border-radius: 12px; }}
    QTabBar::tab {{ background: {raised}; border: 0; border-radius: 10px; padding: 9px 14px; margin: 3px; }}
    QTabBar::tab:selected {{ background: {accent}; color: {bg}; }}
    QProgressBar {{ background: {raised}; border: 0; border-radius: 7px; text-align: center; }}
    QProgressBar::chunk {{ background: {accent}; border-radius: 7px; }}
    QSlider::groove:horizontal {{ height: 6px; background: {raised}; border-radius: 3px; }}
    QSlider::handle:horizontal {{ background: {accent}; width: 18px; margin: -6px 0;
      border-radius: 9px; border: 2px solid {surface}; }}
    QLabel#heading {{ font-size: 21pt; font-weight: 700; }}
    QLabel#muted {{ color: {muted}; }}
    """)


class Jobs(QObject):
    """Own each process until completion. No shell or blocking waits."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.active = set()

    def run(self, argv, callback):
        proc = QProcess(self)
        self.active.add(proc)
        done = False

        def finish(code, error=""):
            nonlocal done
            if done:
                return
            done = True
            out = bytes(proc.readAllStandardOutput()).decode(errors="replace")
            err = bytes(proc.readAllStandardError()).decode(errors="replace")
            self.active.discard(proc)
            proc.deleteLater()
            callback(code, out, err or error)

        proc.finished.connect(lambda code, status: finish(code))
        proc.errorOccurred.connect(
            lambda error: finish(-1, proc.errorString())
            if error == QProcess.ProcessError.FailedToStart else None
        )
        proc.start(argv[0], list(argv[1:]))
        return proc

    def json(self, argv, callback):
        def decode(code, out, err):
            try:
                data = json.loads(out) if code == 0 else None
            except (ValueError, TypeError):
                data, err = None, "Invalid backend response"
            callback(data, err if data is None else "")
        self.run(argv, decode)


def message(parent, title, detail):
    QMessageBox.warning(parent, title, detail[-1800:] or "The operation could not be completed.")


def source_path(name):
    return str(Path(sys.argv[0]).resolve().parent / name)
