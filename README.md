# micorid os 2

A Debian trixie amd64 live desktop with KDE Plasma, an original Aurora identity, and lightweight Qt applications.

## Repository

| Path | Purpose |
| --- | --- |
| `apps/micorid-store/` | Discover, search, details, package actions and updates |
| `apps/micorid-utilities/` | Welcome, monitoring, cleanup and desktop preferences |
| `apps/common/` | Shared Qt styling and asynchronous process handling |
| `themes/` | Original SVG artwork and generated PNG/KDE color schemes |
| `build/config/` | live-build package lists, hooks, skeleton, SDDM and Plymouth assets |
| `scripts/` | Dependency setup, Debian package creation, ISO assembly and validation |
| `tests/` | Offline backend tests |
| `.github/workflows/` | Source/package validation and an on-demand ISO build |

The original repository contained only a README. No v1 files, ISO artifacts or workflows were available for reuse.

## Build the ISO

Use an amd64 Debian trixie host or disposable VM with internet access and enough disk space for the chroot and ISO. The build requires root and mount support. A container needs the corresponding mount privileges.

```bash
sudo bash scripts/setup-deps.sh
bash scripts/build-iso.sh --check
sudo bash scripts/build-iso.sh
```

The ISO and SHA-256 checksum are written to `build/artifacts/`. Each build uses a new `work/live.*` directory. Keep it for diagnostics or remove it after the build has finished. The build targets BIOS via ISOLINUX and UEFI via GRUB, using live-build's hybrid image generation and xorriso. Secure Boot support is not validated.

The recipe fixes the Debian release, architecture, package selection and compression settings. Debian mirrors change over time, so repeated builds can contain newer package versions. The image records its installed package versions in `/usr/share/micorid/package-versions.tsv`. For release reproduction, retain the build environment and a matching frozen Debian package mirror. This project does not yet guarantee byte-identical ISOs.

GitHub Actions runs source and package checks on pushes and pull requests. Push to `micorid-v2` or run **Validate and build** manually using `workflow_dispatch` to build the ISO and boot it with QEMU in BIOS and UEFI modes. The workflow uploads the ISO, checksum, QEMU logs and captured screens as artifacts.

The QEMU smoke test detects the Aurora wallpaper by color and captures screens after launching the store and control through KRunner. Review the screenshots to confirm the intended windows appeared. Software emulation can take 20 minutes per firmware. To run locally, install `qemu-system-x86` and `ovmf`, then run `python3 scripts/qemu-smoke.py build/artifacts/micorid-os-2-amd64.iso --firmware bios` and repeat with `--firmware uefi`.

## Build and run the applications

```bash
bash scripts/build-apps.sh
sudo apt install ./work/packages/micorid-common_2.0.0_all.deb \
  ./work/packages/micorid-store_2.0.0_all.deb \
  ./work/packages/micorid-utilities_2.0.0_all.deb
micorid-store
micorid-control
```

For standalone development on Debian with `python3-pyqt6`, `python3-apt`, Flatpak and the Plasma tools installed:

```bash
/usr/bin/python3 apps/micorid-store/main.py
/usr/bin/python3 apps/micorid-utilities/main.py
```

APT changes use the system's native `pkexec` authorization prompt. Flatpak operations use the current user's installation. The first-login welcome app enables the user Flathub remote if it is absent. Its setup page can remove the remote when Flatpak permits removal. Network access is needed for Flathub metadata and downloads. Package search uses the local APT index; use **Updates → Refresh repositories** to refresh it.

The cleaner removes the APT download cache, unused user Flatpak runtimes, or files under the user's micorid temporary cache. Each cleanup asks for confirmation. Desktop preferences require an active Plasma session.

## Validate

```bash
bash scripts/build-iso.sh --check
/usr/bin/python3 -m unittest discover -s tests
bash scripts/build-apps.sh /tmp/micorid-packages
```

After building, boot the ISO in a VM with both legacy BIOS and UEFI firmware. Check the login theme, Plasma panels, welcome flow, store actions and update handling. The live image is intended for a live session and does not include a disk installer.
