#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$HOME/.local/share/applications"
BIN_DIR="$HOME/.local/bin"

echo "==> Checking system dependencies..."
for cmd in python3 lsblk parted mkfs.vfat; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: '$cmd' is not installed. Please install it first." >&2
        exit 1
    fi
done

if ! python3 -c "import PyQt6, certifi" 2>/dev/null; then
    echo "ERROR: Python packages 'PyQt6' and 'certifi' are required." >&2
    echo "Install via your package manager (e.g. python-pyqt6 python-certifi) or pip." >&2
    exit 1
fi

if [[ "${1:-}" == "--rebuild" ]] || [[ ! -x "$DIR/bin/nm_cpuinfo" ]]; then
    if command -v gcc >/dev/null 2>&1; then
        echo "==> Building native CPUID helper (bin/nm_cpuinfo)..."
        mkdir -p "$DIR/bin"
        gcc -O2 -Wall -Wextra -Werror \
            "$DIR/native/cpu/nm_cpuinfo_core.c" \
            "$DIR/native/cpu/nm_cpuinfo_linux.c" \
            -lpthread \
            -o "$DIR/bin/nm_cpuinfo"
        python3 -c "
import hashlib, json, pathlib
exe = pathlib.Path('$DIR/bin/nm_cpuinfo')
sha = hashlib.sha256(exe.read_bytes()).hexdigest()
pathlib.Path('$DIR/bin/cpu-helper.json').write_text(json.dumps({'schema': 'nullmoth-cpu-helper/1', 'sha256': sha}, indent=2) + '\n')
"
    else
        echo "WARNING: gcc not found; keeping existing bin/nm_cpuinfo."
    fi
fi

chmod +x "$DIR/run.sh" "$DIR/uninstall.sh"

echo "==> Installing desktop entry..."
mkdir -p "$APP_DIR"
sed "s|__APP_DIR__|$DIR|g" "$DIR/1401-linux.desktop" > "$APP_DIR/1401-linux.desktop"
chmod +x "$APP_DIR/1401-linux.desktop"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APP_DIR" >/dev/null 2>&1 || true
command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 --noincremental >/dev/null 2>&1 || true

echo "==> Installing CLI launcher ($BIN_DIR/1401-linux)..."
mkdir -p "$BIN_DIR"
ln -sf "$DIR/run.sh" "$BIN_DIR/1401-linux"

echo ""
echo "Installation complete!"
echo "  - Application menu: 1401 for Linux"
echo "  - Terminal command: 1401-linux (ensure ~/.local/bin is in PATH)"
echo "  - Direct launch:    $DIR/run.sh"
