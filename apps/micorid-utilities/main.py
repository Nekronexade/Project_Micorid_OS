#!/usr/bin/python3
"""Micorid Control, system monitor and desktop preferences."""
import os
from pathlib import Path
import shutil
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from micorid_ui import ACCENTS, Jobs, message, source_path, style
from PyQt6.QtCore import QSettings, QTimer
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QComboBox, QCheckBox, QSpinBox, QMessageBox)


def heading(text):
    w = QLabel(text)
    w.setObjectName("heading")
    return w


def button(text, fn):
    b = QPushButton(text)
    b.clicked.connect(fn)
    return b


class Control(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("micorid Control")
        self.resize(660, 560)
        self.jobs = Jobs(self)
        self.settings = QSettings("micorid", "desktop")
        self.busy = False
        root = QWidget()
        self.setCentralWidget(root)
        box = QVBoxLayout(root)
        box.setContentsMargins(22, 18, 22, 18)
        box.addWidget(heading("micorid Control"))
        self.tabs = QTabWidget()
        box.addWidget(self.tabs)
        self.welcome = self.page("Welcome")
        self.monitor = self.page("Monitor & Cleaner")
        self.tweaks = self.page("Desktop")
        self.status = QLabel("Ready")
        box.addWidget(self.status)
        self.welcome.addWidget(heading("Make it yours"))
        self.accent = QComboBox()
        self.accent.addItems(list(ACCENTS))
        current = self.settings.value("accent", ACCENTS["Ocean"])
        self.accent.setCurrentText(next((k for k, v in ACCENTS.items() if v == current), "Ocean"))
        self.welcome.addWidget(QLabel("Accent color"))
        self.welcome.addWidget(self.accent)
        self.dark = QCheckBox("Dark appearance")
        self.dark.setChecked(self.settings.value("dark", False, type=bool))
        self.welcome.addWidget(self.dark)
        self.flathub = QCheckBox("Enable Flathub for this user")
        self.flathub.setChecked(True)
        self.welcome.addWidget(self.flathub)
        self.popular = QCheckBox("Install VLC from Flathub")
        self.welcome.addWidget(self.popular)
        self.welcome.addWidget(button("Apply setup", self.setup))
        self.welcome.addStretch()
        self.stats = QLabel()
        self.monitor.addWidget(heading("System overview"))
        self.monitor.addWidget(self.stats)
        for title, argv in [
            ("Clean APT cache", ["pkexec", "apt-get", "clean"]),
            ("Remove unused Flatpak runtimes", ["flatpak", "uninstall", "--user", "--unused", "-y"]),
            ("Purge micorid temporary files", ["/usr/bin/python3", source_path("desktop.py"), "temp"])]:
            self.monitor.addWidget(button(title, lambda checked=False, t=title, a=argv: self.confirm(t, a)))
        self.monitor.addStretch()
        self.tweaks.addWidget(heading("Desktop preferences"))
        self.position = QComboBox()
        self.position.addItems(["bottom", "left", "right"])
        self.tweaks.addWidget(QLabel("Dock position"))
        self.tweaks.addWidget(self.position)
        self.low = QCheckBox("Low-RAM Performance Mode (disable blur and animations)")
        self.tweaks.addWidget(self.low)
        self.scale = QSpinBox()
        self.scale.setRange(80, 150)
        self.scale.setSuffix("%")
        self.scale.setValue(100)
        self.tweaks.addWidget(QLabel("Font scale"))
        self.tweaks.addWidget(self.scale)
        self.tweaks.addWidget(button("Apply preferences", self.apply_tweaks))
        self.tweaks.addStretch()
        self.previous = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.refresh()

    def page(self, name):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self.tabs.addTab(widget, name)
        return layout

    def sequence(self, commands, success):
        if self.busy:
            return
        self.busy = True
        self.status.setText("Working…")
        def step():
            if not commands:
                self.busy = False
                self.status.setText("Completed.")
                success()
                return
            def finish(code, out, err):
                if code:
                    self.busy = False
                    self.status.setText("Failed or cancelled.")
                    message(self, "Operation failed", err or out)
                else:
                    step()
            self.jobs.run(commands.pop(0), finish)
        step()

    def setup(self):
        name = self.accent.currentText()
        dark = self.dark.isChecked()
        commands = [["/usr/bin/python3", source_path("desktop.py"), "appearance", name, str(int(dark))]]
        if self.flathub.isChecked() or self.popular.isChecked():
            commands.append(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                             "https://dl.flathub.org/repo/flathub.flatpakrepo"])
        if not self.flathub.isChecked() and not self.popular.isChecked():
            def remove_if_present(code, out, err):
                if code:
                    message(self, "Flathub", err)
                elif "flathub" in out.splitlines():
                    commands.append(["flatpak", "remote-delete", "--user", "flathub"])
                self.sequence(commands, done)
            def done():
                self.settings.setValue("accent", ACCENTS[name])
                self.settings.setValue("dark", dark)
                self.settings.setValue("setupComplete", True)
                style(QApplication.instance())
            self.jobs.run(["flatpak", "remotes", "--user", "--columns=name"], remove_if_present)
            return
        if self.popular.isChecked():
            commands.append(["flatpak", "install", "--user", "-y", "flathub", "org.videolan.VLC"])
        def done():
            self.settings.setValue("accent", ACCENTS[name])
            self.settings.setValue("dark", dark)
            self.settings.setValue("setupComplete", True)
            style(QApplication.instance())
        self.sequence(commands, done)

    def apply_tweaks(self):
        self.sequence([["/usr/bin/python3", source_path("desktop.py"), "tweak",
                        self.position.currentText(), str(int(self.low.isChecked())),
                        str(self.scale.value())]], lambda: None)

    def confirm(self, title, argv):
        if QMessageBox.question(self, title, "Continue with this cleanup?") == QMessageBox.StandardButton.Yes:
            self.sequence([argv], lambda: None)

    def refresh(self):
        try:
            cpu = Path("/proc/stat").read_text().splitlines()[0].split()[1:9]
            vals = list(map(int, cpu))
            total, idle = sum(vals), vals[3] + vals[4]
            usage = 0 if not self.previous or total == self.previous[0] else 100 * (1 - (idle-self.previous[1])/(total-self.previous[0]))
            self.previous = total, idle
            mem = {line.split(":")[0]: int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines() if ":" in line}
            used = (mem["MemTotal"] - mem["MemAvailable"]) / 1048576
            disk = shutil.disk_usage("/")
            self.stats.setText(f"CPU  {usage:.0f}%\nRAM  {used:.1f} / {mem['MemTotal']/1048576:.1f} GiB\nDisk  {disk.used/2**30:.1f} / {disk.total/2**30:.1f} GiB")
        except (OSError, ValueError, KeyError, IndexError):
            self.stats.setText("System information unavailable.")


if __name__ == "__main__":
    if "--first-boot" in sys.argv and QSettings("micorid", "desktop").value("setupComplete", False, type=bool):
        sys.exit(0)
    app = QApplication(sys.argv)
    style(app)
    window = Control()
    window.show()
    if "--first-boot" in sys.argv:
        def enable_default():
            def checked(code, out, err):
                if code == 0 and "flathub" not in out.splitlines():
                    window.sequence([["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                                      "https://dl.flathub.org/repo/flathub.flatpakrepo"]], lambda: None)
            window.jobs.run(["flatpak", "remotes", "--user", "--columns=name"], checked)
        QTimer.singleShot(0, enable_default)
    sys.exit(app.exec())
