#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
if [[ ${1:-} == --check ]]; then
    for script in "$root"/scripts/*.sh; do bash -n "$script"; done
    python3 "$root/scripts/validate.py"
    exit
fi
if (( EUID != 0 )); then
    echo "Run with sudo on Debian trixie amd64." >&2
    exit 1
fi
[[ $(dpkg --print-architecture) == amd64 ]] || { echo "amd64 required" >&2; exit 1; }
command -v lb >/dev/null
mkdir -p "$root/work" "$root/build/artifacts"
stage=$(mktemp -d "$root/work/live.XXXXXXXX")
echo "Build directory: $stage"
cp -a "$root/build/config" "$stage/config"
mkdir -p "$stage/config/packages.chroot"
"$root/scripts/build-apps.sh" "$stage/config/packages.chroot"
python3 "$root/themes/generate.py" png "$stage/config/includes.chroot/usr/share/plymouth/themes/micorid/background.png"
mkdir -p "$stage/config/includes.binary/boot/grub"
cp "$stage/config/includes.chroot/usr/share/plymouth/themes/micorid/background.png"     "$stage/config/includes.binary/boot/grub/micorid.png"
cd "$stage"
lb config --ignore-system-defaults --mode debian --distribution trixie --architecture amd64 \
    --binary-image iso-hybrid --bootloaders "syslinux grub-efi" \
    --archive-areas "main contrib non-free-firmware" \
    --debian-installer none --apt-recommends false \
    --chroot-squashfs-compression-type zstd --chroot-squashfs-compression-level 6 \
    --bootappend-live "boot=live components quiet splash console=ttyS0,115200 console=tty0" \
    --iso-application "micorid os" --iso-volume "MICORID_OS_2" --image-name micorid
lb build
shopt -s nullglob
images=(*.iso)
(( ${#images[@]} == 1 )) || { echo "Expected one ISO" >&2; exit 1; }
cp "${images[0]}" "$root/build/artifacts/micorid-os-2-amd64.iso"
cd "$root/build/artifacts"
sha256sum micorid-os-2-amd64.iso > micorid-os-2-amd64.iso.sha256
echo "ISO and checksum saved in $root/build/artifacts"
