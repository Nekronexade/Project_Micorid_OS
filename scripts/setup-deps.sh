#!/usr/bin/env bash
set -euo pipefail
if (( EUID != 0 )); then
    echo "Run with sudo on a Debian trixie amd64 build host." >&2
    exit 1
fi
apt-get update
apt-get install -y live-build debootstrap xorriso squashfs-tools     grub-pc-bin grub-efi-amd64-bin syslinux-common isolinux     dosfstools mtools dpkg-dev python3 ca-certificates
