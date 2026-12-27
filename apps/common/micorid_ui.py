"""Shared Qt styling and asynchronous process helpers."""
import json
import sys
from pathlib import Path
from PyQt6.QtCore import QObject, QProcess, pyqtSignal, QSettings
from PyQt6.QtWidgets import QApplication, QMessageBox

ACCENTS = {"Ocean": "#4266a8", "Iris": "#7955b8", "Jade": "#147d69", "Amber": "#a65b13"}


def style(app):
    settings = QSettings("micorid", "desktop")
    accent = settings.value("accent", ACCENTS["Ocean"])
    if accent not in ACCENTS.values():
        accent = ACCENTS["Ocean"]
    dark = settings.value("dark", False, type=bool)
    bg, card, text, line = ("#20232c", "#2b303c", "#edf0fa", "#414858") if dark else (
        "#f3f5fb", "#ffffff", "#202838", "#d9dfeb")
    app.setStyle("Fusion")
    app.setStyleSheet(f"""
    QWidget {{ color: {text}; font-family: 'Noto Sans', 'DejaVu Sans'; font-size: 10pt; }}
    QMainWindow, QDialog, QScrollArea {{ background: {bg}; }}
    QFrame#card {{ background: {card}; border: 1px solid {line}; border-radius: 18px; }}
    QPushButton, QLineEdit, QComboBox {{ background: {card}; border: 1px solid {line};
      border-radius: 12px; padding: 8px 14px; }}
    QPushButton:hover {{ border-color: {accent}; }}
    QPushButton#primary, QPushButton:checked {{ background: {accent}; color: white; border: none; }}
    QLabel#heading {{ font-size: 21pt; font-weight: 700; }}
    QLabel#muted {{ color: {accent}; }}
    QTabWidget::pane {{ border: none; }}
    QTabBar::tab {{ padding: 10px 16px; }}
    QTabBar::tab:selected {{ color: {accent}; border-bottom: 2px solid {accent}; }}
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
        proc.errorOccurred.connect(lambda error: finish(-1, proc.errorString())
                                   if error == QProcess.ProcessError.FailedToStart else None)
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
