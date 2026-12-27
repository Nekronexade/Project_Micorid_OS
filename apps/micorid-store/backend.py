#!/usr/bin/python3
"""Read-only package metadata helper. Runs outside the GUI process."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ENV = dict(os.environ, LC_ALL="C")


def command(*args):
    return subprocess.run(args, text=True, capture_output=True, env=ENV, check=True).stdout


def apt_data(mode, query):
    import apt
    cache = apt.Cache()
    if mode == "detail":
        p = cache[query]
        v = p.candidate or p.installed
        if not v:
            return []
        files = command("dpkg-query", "-L", p.name).splitlines() if p.is_installed else []
        desktop = next((f for f in files if f.startswith("/usr/share/applications/") and f.endswith(".desktop")
                        and Path(f).is_file() and "NoDisplay=true" not in Path(f).read_text(errors="replace")), "")
        return [dict(id=p.name, name=p.name, description=v.description or v.summary, desktop=desktop,
                     size=v.size, installed=p.is_installed, update=p.is_upgradable, source="APT")]
    result = []
    q = query.lower()
    for p in cache:
        v = p.candidate or p.installed
        if not v or (mode == "installed" and not p.is_installed):
            continue
        if mode == "updates" and not p.is_upgradable:
            continue
        if mode == "search" and (not q or q not in (p.name + " " + (v.summary or "")).lower()):
            continue
        result.append(dict(id=p.name, name=p.name, description=v.summary or "",
                           size=v.size, installed=p.is_installed, update=p.is_upgradable, source="APT"))
        if mode == "search" and len(result) >= 80:
            break
    return result


def flat_rows(args, installed, updates):
    out = command("flatpak", *args)
    rows = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        ident, name = parts[:2]
        if not ident:
            continue
        rows.append(dict(id=ident, name=name or ident, description=parts[2] if len(parts)>2 else "",
                         size=0, installed=ident in installed, update=ident in updates, source="Flatpak"))
    return rows


def flat_data(mode, query):
    installed = set(command("flatpak", "list", "--user", "--app", "--columns=application").splitlines())
    if mode == "installed":
        return flat_rows(["list", "--user", "--app", "--columns=application,name,description"], installed, set())
    if mode == "updates":
        rows = flat_rows(["remote-ls", "--user", "--updates", "--app", "--columns=application,name,description"], installed, set())
        for row in rows:
            row["update"] = True
        return rows
    if mode == "detail":
        updates = set(command("flatpak", "remote-ls", "--user", "--updates", "--app",
                              "--columns=application").splitlines())
        rows = flat_rows(["search", "--user", "--columns=application,name,description", "--", query], installed, updates)
        if query in installed:
            local = flat_rows(["list", "--user", "--app", "--columns=application,name,description"], installed, updates)
            rows = [r for r in local if r["id"] == query] or rows
        rows = [r for r in rows if r["id"] == query]
        if rows:
            try:
                info = command("flatpak", "remote-info", "--user", "flathub", query)
                match = re.search(r"Download:\s*([\d.,]+)\s*([KMGT]?i?B)", info)
                if match:
                    amount = float(match[1].replace(",", ""))
                    unit = match[2]
                    power = {"B": 0, "kB": 1, "KB": 1, "MB": 2, "GB": 3, "TB": 4,
                             "KiB": 1, "MiB": 2, "GiB": 3, "TiB": 4}.get(unit, 0)
                    rows[0]["size"] = int(amount * (1024 if "i" in unit else 1000) ** power)
            except subprocess.CalledProcessError:
                pass
        return rows
    if not query:
        return []
    return flat_rows(["search", "--user", "--columns=application,name,description", "--", query], installed, set())[:80]


if __name__ == "__main__":
    try:
        source, mode = sys.argv[1:3]
        query = sys.argv[3] if len(sys.argv) > 3 else ""
        print(json.dumps(apt_data(mode, query) if source == "APT" else flat_data(mode, query)))
    except (Exception, KeyboardInterrupt) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
