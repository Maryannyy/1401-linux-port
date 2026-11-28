#!/usr/bin/env bash
set -euo pipefail

DESKTOP_FILE="$HOME/.local/share/applications/1401-linux.desktop"
BIN_LINK="$HOME/.local/bin/1401-linux"
DATA_DIR="$HOME/.local/share/nullmoth-linux"

echo "==> Removing desktop entry and launcher..."
rm -f "$DESKTOP_FILE" "$BIN_LINK"

PURGE=false
if [[ "${1:-}" == "--purge" ]]; then
    PURGE=true
elif [[ -t 0 ]] && [[ -d "$DATA_DIR" ]]; then
    read -r -p "Also remove saved scans, built EFI, and settings ($DATA_DIR)? [y/N] " ans
    if [[ "$ans" =~ ^[YyДд]$ ]]; then
        PURGE=true
    fi
fi

if [[ "$PURGE" == true ]] && [[ -d "$DATA_DIR" ]]; then
    echo "==> Removing $DATA_DIR..."
    rm -rf "$DATA_DIR"
fi

echo "Uninstall complete."
