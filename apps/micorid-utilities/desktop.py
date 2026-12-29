#!/usr/bin/python3
"""Desktop preferences and bounded cleanup operations."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

def run(*args):
    return subprocess.run(args, text=True, capture_output=True, check=True).stdout.strip()


def write(file, group, key, value):
    run("kwriteconfig6", "--file", file, "--group", group, "--key", key, str(value))


def bus(script):
    tool = shutil.which("qdbus6") or "/usr/lib/qt6/bin/qdbus"
    run(tool, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script)


def main(args):
    op = args[0]
    if op == "appearance":
        accent, dark = args[1:3]
        if accent not in ("Lavender", "Coral", "Teal", "Violet") or dark not in ("0", "1"):
            raise ValueError("Invalid appearance")
        # Accent is stored by the app; KDE receives the matching complete palette.
        scheme = "MicoridHorizonDark" if dark == "1" else "MicoridHorizonLight"
        run("plasma-apply-colorscheme", scheme)
    elif op == "tweak":
        position, low, scale = args[1:4]
        if position not in ("bottom", "left", "right") or low not in ("0", "1") or not 80 <= int(scale) <= 150:
            raise ValueError("Invalid preferences")
        bus("var ps=panels(); for (var i=0;i<ps.length;i++) { if (ps[i].widgets().some(function(w){return w.type === 'org.kde.plasma.icontasks'})) ps[i].location='" + position + "'; }")
        write("kdeglobals", "KDE", "AnimationDurationFactor", "0" if low == "1" else "1")
        write("kwinrc", "Plugins", "blurEnabled", "false" if low == "1" else "true")
        font = run("kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "font") or "Noto Sans,10,-1,5,50,0,0,0,0,0"
        parts = font.split(",")
        if len(parts) < 2:
            parts = ["Noto Sans", "10"]
        parts[1] = str(round(10 * int(scale) / 100, 1))
        write("kdeglobals", "General", "font", ",".join(parts))
        tool = shutil.which("qdbus6") or "/usr/lib/qt6/bin/qdbus"
        run(tool, "org.kde.KWin", "/KWin", "reconfigure")
    elif op == "temp":
        root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "micorid" / "tmp"
        if root.is_symlink():
            raise ValueError("Temporary directory is a symlink")
        if root.exists():
            for entry in root.iterdir():
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
    else:
        raise ValueError("Unknown operation")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
