#!/usr/bin/python3
"""Generate build-time PNGs and KDE color schemes from original palette."""
import math
from pathlib import Path
import struct
import sys
import zlib

PALETTES = {"Ocean": (66,102,168), "Iris": (121,85,184),
            "Jade": (20,125,105), "Amber": (166,91,19)}

def png(path, width=1280, height=720):
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            u, v = x / width, y / height
            ridge = .58 + .13 * math.sin(u * 7.0 + .6)
            front = .79 + .08 * math.sin(u * 8.0 + 2)
            if v > front:
                rgb = (39 + int(12*u), 54 + int(15*u), 94 + int(16*u))
            elif v > ridge:
                rgb = (65 + int(20*u), 112 + int(30*u), 161 + int(19*u))
            else:
                rgb = (26 + int(36*v), 39 + int(51*v), 70 + int(65*v))
            if (u-.77)**2 * 3.16 + (v-.23)**2 < .026:
                rgb = (142, 207, 205)
            raw.extend(rgb)
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind+data)&0xffffffff)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB",width,height,8,2,0,0,0))
                     + chunk(b"IDAT",zlib.compress(bytes(raw), 6)) + chunk(b"IEND",b""))

def schemes(root):
    root.mkdir(parents=True, exist_ok=True)
    for name, accent in PALETTES.items():
        for dark in (False, True):
            title = "Micorid" + name + ("Dark" if dark else "Light")
            bg = (35,39,49) if dark else (243,245,251)
            base = (44,49,61) if dark else (255,255,255)
            fg = (235,238,248) if dark else (32,40,56)
            def rgb(t):
                return ",".join(map(str,t))
            groups = ["Colors:Window", "Colors:View", "Colors:Button", "Colors:Selection",
                      "Colors:Tooltip", "Colors:Header", "Colors:Complementary"]
            lines = ["[General]", "Name=" + title, "ColorScheme=" + title, "shadeSortColumn=true",
                     "[KDE]", "contrast=4"]
            for group in groups:
                selection = group == "Colors:Selection"
                back = accent if selection else (base if group in ("Colors:View", "Colors:Button") else bg)
                fore = (255,255,255) if selection else fg
                lines += ["["+group+"]", "BackgroundNormal="+rgb(back), "BackgroundAlternate="+rgb(bg),
                          "ForegroundNormal="+rgb(fore), "ForegroundInactive="+rgb(accent),
                          "ForegroundActive="+rgb(accent), "DecorationFocus="+rgb(accent),
                          "DecorationHover="+rgb(accent)]
            (root / (title+".colors")).write_text("\n".join(lines)+"\n")

if __name__ == "__main__":
    if sys.argv[1] == "png":
        png(Path(sys.argv[2]))
    elif sys.argv[1] == "schemes":
        schemes(Path(sys.argv[2]))
    else:
        sys.exit("Expected png or schemes")
