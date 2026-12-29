#!/usr/bin/env python3
"""Boot an ISO under QEMU TCG and capture the Plasma desktop and applications."""
import argparse
import base64
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import zlib


def read_ppm(path):
    data = path.read_bytes()
    pos = 0
    def token():
        nonlocal pos
        while pos < len(data):
            if data[pos] == 35:
                pos = data.index(b"\n", pos) + 1
            elif data[pos] in b" \t\r\n":
                pos += 1
            else:
                break
        start = pos
        while pos < len(data) and data[pos] not in b" \t\r\n":
            pos += 1
        return data[start:pos]
    if token() != b"P6":
        raise ValueError("Expected a binary PPM")
    width, height, maximum = int(token()), int(token()), int(token())
    if maximum != 255:
        raise ValueError("Unsupported PPM depth")
    pos += 1
    pixels = data[pos:]
    if len(pixels) != width * height * 3:
        raise ValueError("Invalid PPM length")
    return width, height, pixels


def save_png(frame, path):
    w, h, pixels = frame
    raw = b"".join(b"\0" + pixels[y*w*3:(y+1)*w*3] for y in range(h))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind+data)&0xffffffff)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w,h,8,2,0,0,0))
                     + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def graphical_score(frame):
    """Fraction of sampled pixels with visible content; independent of wallpaper colors."""
    pixels = frame[2]
    visible = 0
    samples = 0
    for i in range(0, len(pixels)-2, 3*31):
        r, g, b = pixels[i:i+3]
        samples += 1
        if max(r, g, b) > 35 and (r + g + b) > 75:
            visible += 1
    return visible / max(samples, 1)


class Monitor:
    def __init__(self, path, process):
        self.sock = socket.socket(socket.AF_UNIX)
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError("QEMU exited before monitor startup")
            try:
                self.sock.connect(str(path))
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(0.5)
        else:
            raise TimeoutError("QEMU monitor did not start")
        self.sock.settimeout(30)
        self.read_prompt()

    def read_prompt(self):
        buf = b""
        while b"(qemu) " not in buf:
            part = self.sock.recv(65536)
            if not part:
                raise RuntimeError("QEMU monitor closed")
            buf += part
        return buf.decode(errors="replace")

    def command(self, cmd):
        self.sock.sendall((cmd + "\n").encode())
        result = self.read_prompt()
        if "Error:" in result or "unknown command" in result.lower():
            raise RuntimeError(result)
        return result

    def screenshot(self, path):
        self.command("screendump " + str(path))
        return read_ppm(path)

    def key(self, key):
        self.command("sendkey " + key)
        time.sleep(0.15)

    def launch(self, name):
        self.key("alt-f2")
        time.sleep(3)
        for ch in name:
            self.key("minus" if ch == "-" else ch)
        self.key("ret")


def run(args):
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="micorid-qemu-") as tmp:
        tmp = Path(tmp)
        command = ["qemu-system-x86_64", "-accel", "tcg,thread=multi", "-m", "3072", "-smp", "2",
                   "-vga", "std", "-display", "none", "-boot", "d",
                   "-cdrom", str(args.iso.resolve()), "-nic", "user,model=e1000",
                   "-monitor", "unix:" + str(tmp / "monitor") + ",server=on,wait=off",
                   "-serial", "file:" + str(out / (args.firmware + "-serial.log")), "-no-reboot"]
        if args.firmware == "uefi":
            code = Path("/usr/share/OVMF/OVMF_CODE_4M.fd")
            vars_file = tmp / "vars.fd"
            shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", vars_file)
            command += ["-drive", "if=pflash,format=raw,readonly=on,file=" + str(code),
                        "-drive", "if=pflash,format=raw,file=" + str(vars_file)]
        with (out / (args.firmware + "-qemu.log")).open("wb") as log:
            proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
            try:
                monitor = Monitor(tmp / "monitor", proc)
                deadline = time.monotonic() + args.timeout
                stable = 0
                while time.monotonic() < deadline:
                    if proc.poll() is not None:
                        raise RuntimeError("QEMU stopped during boot")
                    frame = monitor.screenshot(tmp / "screen.ppm")
                    save_png(frame, out / (args.firmware + "-last.png"))
                    score = graphical_score(frame)
                    print(f"{args.firmware}: visible-screen score {score:.4f}", flush=True)
                    stable = stable + 1 if score >= 0.05 else 0
                    if stable >= 3:
                        break
                    time.sleep(10)
                else:
                    # Include a compact diagnostic image in the Actions log.
                    w, h, pixels = frame
                    step = max(1, (w + 799) // 800)
                    nw, nh = (w + step - 1) // step, (h + step - 1) // step
                    thumb = bytearray()
                    for y in range(0, h, step):
                        for x in range(0, w, step):
                            i = (y*w + x)*3
                            thumb.extend(v & 0xf0 for v in pixels[i:i+3])
                    image = tmp / "diagnostic.png"
                    save_png((nw, nh, bytes(thumb)), image)
                    print("MICORID_DIAGNOSTIC_BEGIN", flush=True)
                    encoded = base64.b64encode(image.read_bytes()).decode()
                    for i in range(0, len(encoded), 100):
                        print(encoded[i:i+100], flush=True)
                    print("MICORID_DIAGNOSTIC_END", flush=True)
                    raise TimeoutError("No usable graphical screen was detected")
                save_png(frame, out / (args.firmware + "-welcome.png"))
                monitor.key("meta_l-d")
                time.sleep(8)
                desktop = monitor.screenshot(tmp / "screen.ppm")
                save_png(desktop, out / (args.firmware + "-desktop.png"))
                for app in ("store", "control"):
                    monitor.launch("micorid-" + app)
                    time.sleep(30)
                    frame = monitor.screenshot(tmp / "screen.ppm")
                    save_png(frame, out / (args.firmware + "-" + app + ".png"))
                    if frame == desktop:
                        raise RuntimeError(app + " did not change the desktop")
                print("Captured desktop and application screens for " + args.firmware)
            finally:
                proc.terminate()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("iso", type=Path)
    parser.add_argument("--firmware", choices=("bios", "uefi"), default="bios")
    parser.add_argument("--output", type=Path, default=Path("build/artifacts/qemu"))
    parser.add_argument("--timeout", type=int, default=1200)
    run(parser.parse_args())
