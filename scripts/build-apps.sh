#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
out=${1:-"$root/work/packages"}
mkdir -p "$out"
out=$(cd "$out" && pwd)
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
mkdir -p "$stage/common/DEBIAN" "$stage/common/usr/lib/micorid/common"
cp "$root/apps/common/"*.py "$stage/common/usr/lib/micorid/common/"
cat > "$stage/common/DEBIAN/control" <<'EOF'
Package: micorid-common
Version: 2.0.0
Architecture: all
Maintainer: micorid os contributors <maintainers@example.invalid>
Depends: python3, python3-pyqt6
Description: Shared micorid desktop components
EOF
dpkg-deb --root-owner-group --build "$stage/common" "$out/micorid-common_2.0.0_all.deb"
for app in store utilities; do
    dir="$stage/$app"
    mkdir -p "$dir/DEBIAN" "$dir/usr/bin" "$dir/usr/share/applications"
    mkdir -p "$dir/usr/lib/micorid/micorid-$app"
    cp "$root/apps/micorid-$app/"*.py "$dir/usr/lib/micorid/micorid-$app/"
    if [[ $app == store ]]; then
        names=(store)
        deps='micorid-common (= 2.0.0), python3-apt, flatpak, pkexec, libglib2.0-bin'
    else
        names=(control)
        deps='micorid-common (= 2.0.0), flatpak, pkexec, libkf6config-bin, plasma-workspace, qdbus-qt6'
        mkdir -p "$dir/usr/share/color-schemes"
        python3 "$root/themes/generate.py" schemes "$dir/usr/share/color-schemes"
    fi
    for name in "${names[@]}"; do
        cat > "$dir/usr/bin/micorid-$name" <<EOF
#!/bin/sh
exec /usr/bin/python3 /usr/lib/micorid/micorid-$app/main.py "\$@"
EOF
        chmod 755 "$dir/usr/bin/micorid-$name"
        title=${name^}
        cat > "$dir/usr/share/applications/micorid-$name.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=micorid $title
Exec=micorid-$name
Icon=micorid
Categories=System;Utility;
Terminal=false
EOF
    done
    cat > "$dir/DEBIAN/control" <<EOF
Package: micorid-$app
Version: 2.0.0
Architecture: all
Maintainer: micorid os contributors <maintainers@example.invalid>
Depends: $deps
Description: Micorid $app for Plasma
EOF
    dpkg-deb --root-owner-group --build "$dir" "$out/micorid-$app"_"2.0.0"_all.deb
done
