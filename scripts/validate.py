#!/usr/bin/python3
"""Static checks that do not require root or a network connection."""
import ast
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
for path in sorted(root.rglob("*.py")):
    if "work" in path.relative_to(root).parts or "artifacts" in path.parts:
        continue
    ast.parse(path.read_text(), filename=str(path))
for path in sorted((root / "themes").glob("*.svg")):
    ET.parse(path)
for path in sorted((root / "build/config/hooks").rglob("*.sh")):
    subprocess.run(["sh", "-n", str(path)], check=True)
for path in sorted((root / "build/config/hooks").rglob("*.hook.chroot")):
    subprocess.run(["sh", "-n", str(path)], check=True)
    if not path.stat().st_mode & 0o111:
        raise SystemExit(f"Hook is not executable: {path}")
required = ["apps/micorid-store/main.py", "apps/micorid-store/backend.py",
            "apps/micorid-utilities/main.py", "apps/common/micorid_ui.py",
            "build/config/package-lists/desktop.list.chroot"]
for name in required:
    if not (root / name).is_file():
        raise SystemExit(f"Missing {name}")
print("Python, shell hooks, SVGs and required files validated.")
