# Micorid OS 2 — Horizon desktop

Micorid OS is a Debian 13 (Trixie), amd64 live desktop built around KDE Plasma. The Horizon visual direction combines macOS-inspired desktop ergonomics with expressive rounded controls and a distinct lavender, plum and coral identity. The project remains Debian-based and uses APT/dpkg and Flatpak.

> **Development status:** source validation and ISO assembly have succeeded in earlier CI runs, but the current QEMU desktop smoke test failed. This branch is a design and integration pass, not a release-ready ISO. BIOS/UEFI boot, application interaction and target-hardware checks still need to pass.

## Design goals

- Compact top panel for global application menus, system status and clock.
- Centered floating bottom task dock with common launchers.
- Dolphin remains the file manager; the target is a clean, Finder-inspired browsing experience, not a replacement file manager.
- One Horizon token palette defines dark and light surfaces, text, outlines, lavender accents and coral highlights.
- Micorid Qt applications share a Material-inspired rounded-control stylesheet.
- GTK 3 and GTK 4 receive a compatibility CSS layer and matching dark-mode settings.
- SDDM login styling follows the Horizon dark palette.
- Blur is disabled by default; keep compositor effects and shadows conservative for integrated graphics and low-memory systems.

## Desktop configuration

The default Plasma layout is seeded from the system skeleton configuration under build/config/includes.chroot/etc/skel/.config/. It configures a top panel with Plasma's global-menu applet, system tray and clock, plus a centered floating icon-task panel at the bottom.

Global-menu visibility depends on Plasma applet availability and application support. Apps that do not export a global menu keep their own menu. The panel layout is a starting configuration and must be checked in the built ISO.

Traffic-light window buttons, Finder-specific behavior, quarter-screen tiling overlays, and a complete custom icon pack are not implemented by this branch. Dolphin uses its normal Plasma integration.

## Horizon design tokens

The canonical palette is themes/horizon-tokens.json. The installed copy is /usr/share/micorid/horizon-tokens.json. apps/common/micorid_ui.py reads this file and has an embedded fallback. KDE color schemes are installed under /usr/share/color-schemes/.

| Token | Dark | Light |
| --- | --- | --- |
| Background | #0D0912 | #F7F1FA |
| Surface | #1B1224 | #FFFBFF |
| Raised surface | #261A33 | #F0E6F7 |
| Accent | #C8A8FF | #7442A8 |
| Coral | #FF9E94 | #C65359 |

The shared Qt stylesheet covers buttons, tabs, cards, progress bars, sliders, focus states and selected states. GTK 3/4 compatibility CSS applies matching surfaces, rounded controls, selection and sliders to applications that honor user CSS. The login screen uses the same dark palette. These are Material 3 Expressive-inspired design choices, not Google's official Material 3 implementation.

**Important boundary:** Plasma's own QML widgets are not styled by the Qt application stylesheet, and some libadwaita applications intentionally ignore user GTK CSS. A dedicated version-matched Plasma Style, KWin/Aurorae traffic-light decoration, native notification styling, custom icon family, and expressive motion components still require separate implementation and testing. See `build/config/includes.chroot/usr/share/micorid/HORIZON-DESIGN.md` for the layer map and compatibility notes.

## Repository map

| Path | Purpose |
| --- | --- |
| apps/micorid-store/ | Discover, search, details, package actions and updates |
| apps/micorid-utilities/ | Welcome, monitoring, cleanup and desktop preferences |
| apps/common/ | Shared Qt styling and asynchronous process handling |
| themes/ | Original artwork and Horizon design tokens |
| build/config/ | live-build package lists, hooks, skeleton, SDDM and Plymouth assets |
| scripts/ | Dependency setup, Debian package creation, ISO assembly and validation |
| tests/ | Offline backend tests |
| .github/workflows/ | Source/package validation and on-demand ISO build |

## Build the ISO

Use an amd64 Debian Trixie host or disposable VM with internet access, root privileges and enough free disk space for the live-build chroot and ISO.

```bash
sudo bash scripts/setup-deps.sh
bash scripts/build-iso.sh --check
sudo bash scripts/build-iso.sh
```

The ISO and SHA-256 checksum are written to build/artifacts/. The build targets legacy BIOS via ISOLINUX and UEFI via GRUB, using live-build hybrid image generation and xorriso. Secure Boot is not validated.

Debian mirrors change over time, so repeated builds can contain newer package versions. The image records installed package versions in /usr/share/micorid/package-versions.tsv. The project does not yet guarantee byte-identical ISO builds.

## Build and run the applications

```bash
bash scripts/build-apps.sh
sudo apt install ./work/packages/micorid-common_2.0.0_all.deb \
  ./work/packages/micorid-store_2.0.0_all.deb \
  ./work/packages/micorid-utilities_2.0.0_all.deb
micorid-store
micorid-control
```

APT changes use the system's native authorization prompt. Flatpak operations use the current user's installation. Network access is needed for Flathub metadata and downloads.

## Validation

```bash
bash scripts/build-iso.sh --check
/usr/bin/python3 -m unittest discover -s tests
bash scripts/build-apps.sh /tmp/micorid-packages
```

CI runs source/package validation on pushes and pull requests. An ISO build runs for pushes to micorid-v2 or manual workflow dispatch, then attempts QEMU boots with BIOS and UEFI firmware. Review uploaded screenshots and serial/QEMU logs; a successful ISO build alone does not prove that the desktop works.

Local QEMU examples:

```bash
python3 scripts/qemu-smoke.py build/artifacts/micorid-os-2-amd64.iso --firmware bios
python3 scripts/qemu-smoke.py build/artifacts/micorid-os-2-amd64.iso --firmware uefi
```

## Recovery images

The December 2026 recovery release contains a Horizon test ISO and split MicoridOS 1.0 ISO assets. See the [recovery release](https://github.com/Nekronexade/Project_Micorid_OS/releases/tag/micorid-recovery-2026-12-27) for the asset names and checksum instructions. These are recovery artifacts; they do not prove that the current micorid-v2 source produces identical images.

## Known limitations and next validation

- This is a live session; there is no disk installer.
- Secure Boot and real-hardware compatibility have not been validated.
- Previous CI QEMU smoke tests failed to detect the desktop wallpaper; inspect the artifacts before concluding whether the failure is a detector false negative or a desktop startup failure.
- Global menu behavior varies by application.
- GTK compatibility styling is not guaranteed to override libadwaita application styling.
- Plasma-native QML widgets are not yet fully themed; a dedicated Plasma Style remains future work.
- Traffic-light window controls, quarter-screen tiling UI, full icon pack and custom Dolphin presentation remain future work.
- The desktop has not yet been validated on the target low-memory laptop.
