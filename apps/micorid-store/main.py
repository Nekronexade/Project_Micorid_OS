#!/usr/bin/python3
"""Micorid Store. All external work runs asynchronously."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from micorid_ui import Jobs, style, message, source_path
from PyQt6.QtCore import QTimer, QProcess
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTabWidget, QScrollArea, QFrame, QDialog, QStyle)


FEATURES = {
    "Featured": ["Firefox", "VLC", "LibreOffice"],
    "Productivity": ["LibreOffice", "Krita", "Okular"],
    "Dev Tools": ["Git", "Python", "Kate"],
    "Media": ["VLC", "Audacity", "GIMP"],
    "Gaming": ["KChess", "SuperTuxKart", "Chess"],
    "Utilities": ["KCalc", "GParted", "Kate"],
}


def label(text, name=""):
    w = QLabel(text)
    w.setWordWrap(True)
    if name:
        w.setObjectName(name)
    return w


def button(text, fn, primary=False):
    b = QPushButton(text)
    if primary:
        b.setObjectName("primary")
    b.clicked.connect(fn)
    return b


class Store(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("micorid Store")
        self.resize(900, 680)
        self.jobs = Jobs(self)
        self.generation = 0
        self.busy = False
        self.pending = []
        root = QWidget()
        self.setCentralWidget(root)
        box = QVBoxLayout(root)
        box.setContentsMargins(24, 18, 24, 18)
        box.addWidget(label("micorid Store", "heading"))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search apps and packages")
        box.addWidget(self.search)
        filters = QHBoxLayout()
        self.filter = "All"
        self.filter_buttons = {}
        for name in ("All", "APT", "Flatpak", "Installed"):
            b = button(name, lambda checked=False, n=name: self.set_filter(n))
            b.setCheckable(True)
            b.setChecked(name == "All")
            self.filter_buttons[name] = b
            filters.addWidget(b)
        filters.addStretch()
        box.addLayout(filters)
        self.tabs = QTabWidget()
        box.addWidget(self.tabs)
        self.discover = self.page("Discover")
        self.results = self.page("Search")
        self.updates = self.page("Updates")
        self.tabs.currentChanged.connect(self.tab_changed)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.search_now)
        self.search.textChanged.connect(lambda _: self.timer.start(350))
        self.status = label("Ready", "muted")
        box.addWidget(self.status)
        for category, names in FEATURES.items():
            self.discover.addWidget(label(category, "heading"))
            row = QHBoxLayout()
            for name in names:
                tile = QFrame()
                tile.setObjectName("card")
                tile_box = QVBoxLayout(tile)
                tile_box.addWidget(label(name))
                tile_box.addWidget(label("APT / Flatpak", "muted"))
                tile_box.addWidget(button("Explore", lambda checked=False, n=name: self.feature(n)))
                row.addWidget(tile)
            self.discover.addLayout(row)
        self.discover.addWidget(button("Enable Flathub", self.enable_flathub))
        self.discover.addStretch()
        self.jobs.run(["flatpak", "remotes", "--user", "--columns=name"], self.remote_status)

    def remote_status(self, code, out, err):
        self.flathub_enabled = code == 0 and "flathub" in out.splitlines()
        if self.flathub_enabled:
            self.status.setText("Flathub is available.")

    def enable_flathub(self):
        self.execute([["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
                       "https://dl.flathub.org/repo/flathub.flatpakrepo"]])

    def page(self, title):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(12, 12, 12, 12)
        scroll.setWidget(body)
        self.tabs.addTab(scroll, title)
        return layout

    @staticmethod
    def clear(layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                Store.clear(item.layout())

    def set_filter(self, name):
        self.filter = name
        for n, b in self.filter_buttons.items():
            b.setChecked(n == name)
        self.search_now()

    def feature(self, name):
        self.search.setText(name)
        self.search_now()

    def tab_changed(self, index):
        if index == 2:
            self.load_updates()

    def search_now(self):
        self.timer.stop()
        self.generation += 1
        gen = self.generation
        query = self.search.text().strip()
        if not query and self.filter != "Installed":
            self.tabs.setCurrentIndex(0)
            return
        self.tabs.setCurrentIndex(1)
        self.clear(self.results)
        self.results.addWidget(label("Searching…"))
        sources = [self.filter] if self.filter in ("APT", "Flatpak") else ["APT", "Flatpak"]
        rows, errors = [], []
        mode = "installed" if self.filter == "Installed" else "search"
        def received(data, err, source):
            if gen != self.generation:
                return
            if data is None:
                errors.append(source + ": " + err)
            else:
                rows.extend(data)
            sources.remove(source)
            if sources:
                return
            filtered = [row for row in rows if mode != "installed" or
                        query.lower() in (row["name"] + " " + row["description"]).lower()]
            self.render_results(filtered, errors)
        for source in sources.copy():
            self.jobs.json(["/usr/bin/python3", source_path("backend.py"), source, mode, query],
                           lambda data, err, s=source: received(data, err, s))

    def render_results(self, rows, errors, offset=0):
        self.clear(self.results)
        end = min(offset + 60, len(rows))
        for row in rows[offset:end]:
            self.card(self.results, row)
        if not rows:
            self.results.addWidget(label("No matching apps."))
        if errors:
            self.results.addWidget(label("Some sources are unavailable. " + " | ".join(errors)))
        if end < len(rows):
            self.results.addWidget(button("Next results", lambda: self.render_results(rows, errors, end)))
        if offset:
            self.results.addWidget(button("Previous results", lambda: self.render_results(rows, errors, max(0, offset-60))))
        self.results.addStretch()

    def card(self, layout, row):
        frame = QFrame()
        frame.setObjectName("card")
        line = QHBoxLayout(frame)
        icon = QLabel()
        themed = QIcon.fromTheme(row["id"])
        if themed.isNull():
            themed = QIcon.fromTheme("application-x-executable", self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))
        icon.setPixmap(themed.pixmap(36, 36))
        line.addWidget(icon)
        content = QVBoxLayout()
        content.addWidget(label(row["name"] + "  ·  " + row["source"], "muted"))
        content.addWidget(label(row["description"][:180]))
        line.addLayout(content, 1)
        line.addWidget(button("Details", lambda: self.detail(row)))
        layout.addWidget(frame)

    def detail(self, row):
        dlg = QDialog(self)
        dlg.setWindowTitle(row["name"])
        dlg.resize(460, 320)
        layout = QVBoxLayout(dlg)
        title = QHBoxLayout()
        icon = QLabel()
        themed = QIcon.fromTheme(row["id"], self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))
        icon.setPixmap(themed.pixmap(48, 48))
        title.addWidget(icon)
        title.addWidget(label(row["name"], "heading"))
        layout.addLayout(title)
        layout.addWidget(label(row["source"], "muted"))
        desc = label(row["description"])
        layout.addWidget(desc)
        size = label("Download size: " + (f'{row["size"] / 1048576:.1f} MiB' if row["size"] else "Unknown"))
        layout.addWidget(size)
        actions = QHBoxLayout()
        layout.addLayout(actions)
        def populate():
            self.clear(actions)
            if row["installed"]:
                actions.addWidget(button("Remove", lambda: self.action(row, "remove", dlg)))
                if row["update"]:
                    actions.addWidget(button("Update", lambda: self.action(row, "update", dlg), True))
                if row["source"] == "Flatpak" or row.get("desktop"):
                    actions.addWidget(button("Open", lambda: self.action(row, "open", dlg)))
            else:
                actions.addWidget(button("Install", lambda: self.action(row, "install", dlg), True))
        populate()
        def detail_loaded(data, err):
            if not dlg.isVisible() or not data:
                return
            fresh = data[0]
            row.update(fresh)
            populate()
            desc.setText(fresh["description"])
            if fresh["size"]:
                size.setText(f'Download size: {fresh["size"] / 1048576:.1f} MiB')
        self.jobs.json(["/usr/bin/python3", source_path("backend.py"), row["source"], "detail", row["id"]], detail_loaded)
        dlg.exec()

    def action(self, row, op, dlg):
        if self.busy:
            return
        dlg.accept()
        ident = row["id"]
        if op == "open":
            dlg.accept()
            argv = ["flatpak", "run", ident] if row["source"] == "Flatpak" else ["gio", "launch", row["desktop"]]
            if not QProcess.startDetached(argv[0], argv[1:])[0]:
                message(self, "Launch failed", "The application could not be started.")
            return
        if row["source"] == "APT":
            args = ["pkexec", "apt-get", "-y"]
            args += {"install": ["install"], "remove": ["remove"], "update": ["install", "--only-upgrade"]}[op]
            args += ["--", ident]
        else:
            args = ["flatpak"] + {"install": ["install", "--user", "-y", "flathub"],
                "remove": ["uninstall", "--user", "-y"], "update": ["update", "--user", "-y"],
                "open": ["run"]}[op] + [ident]
        self.execute([args])

    def execute(self, commands):
        if self.busy:
            return
        self.busy = True
        self.pending = list(commands)
        self.status.setText("Working… Complete any authorization prompt to continue.")
        def next_command():
            if not self.pending:
                self.busy = False
                self.status.setText("Operation completed.")
                if self.tabs.currentIndex() == 2:
                    self.load_updates()
                else:
                    self.search_now()
                return
            def finished(code, out, err):
                if code:
                    self.busy = False
                    self.pending.clear()
                    self.status.setText("Operation failed or was cancelled.")
                    message(self, "Operation failed", err or out)
                else:
                    next_command()
            self.jobs.run(self.pending.pop(0), finished)
        next_command()

    def load_updates(self):
        self.clear(self.updates)
        self.updates.addWidget(label("Available updates", "heading"))
        self.updates.addWidget(button("Refresh list", self.load_updates))
        self.updates.addWidget(button("Refresh repositories", lambda: self.execute([
            ["pkexec", "apt-get", "update"], ["flatpak", "update", "--user", "--appstream", "-y"]])))
        self.updates.addWidget(button("Update All", lambda: self.execute([
            ["pkexec", "apt-get", "upgrade", "-y"], ["flatpak", "update", "--user", "-y"]]), True))
        marker = QWidget()
        self.updates.addWidget(marker)
        token = object()
        self.update_token = token
        def received(data, err, source):
            if self.update_token is not token:
                return
            if data is None:
                self.updates.addWidget(label(source + ": " + err))
            for row in data or []:
                self.card(self.updates, row)
        for source in ("APT", "Flatpak"):
            self.jobs.json(["/usr/bin/python3", source_path("backend.py"), source, "updates"],
                           lambda data, err, s=source: received(data, err, s))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    style(app)
    window = Store()
    window.show()
    sys.exit(app.exec())
