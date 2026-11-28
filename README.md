# 1401 for Linux

[Русская версия](README.ru.md)

A Linux port of [nullmoth/1401](https://github.com/nullmoth/1401) (based on **v3.1**) with a native **PyQt6** graphical interface (English & Russian).

1401 inspects your PC's hardware, builds a tailored OpenCore EFI using OpCore-Simplify + 1401's rules, validates it with `ocvalidate`, generates a board-specific BIOS setup guide, and creates a bootable macOS Recovery USB stick directly from Apple's servers.

## Features

- **Bilingual UI (English / Russian)** with live switching and Dark / Light themes via the **⚙ Settings** button.
- **Step 1 — Check PC:** Scans hardware via `sysfs` / `Hardware-Sniffer` and dumps `/sys/firmware/acpi/tables` with a single `pkexec` prompt.
- **Step 2 — Build OpenCore EFI:** Runs `p1401.engine` in an isolated subprocess, applies 1401 rules, and verifies the result with `ocvalidate.linux`.
- **Step 3 — BIOS Guide:** Generates a personalized HTML BIOS setup guide and opens it in your default browser.
- **Step 4 — Create USB Stick:** Lists USB drives only (`lsblk`), blocks system/OS/read-only drives, partitions GPT + FAT32 (`parted`, `mkfs.vfat`), downloads & verifies macOS Recovery (`BaseSystem.dmg` + chunklist), and copies `EFI/`.
- **Settings (⚙):** Language (`English` / `Русский`), Theme (`Dark` / `Light`), Allow large USB drives (`> 256 GiB`), Experimental drivers (`AMD RDNA 4`, `MediaTek Wi-Fi`), Auto-open EFI folder after build, and Clear scan/build cache.

## Requirements

- **Python 3.12+** with `PyQt6` and `certifi`
- System tools: `lsblk`, `parted`, `mkfs.vfat` (`dosfstools`), `pkexec` (or `sudo`)
- Optional: `gcc` (only needed to rebuild `bin/nm_cpuinfo`)

## Installation

Clone the repository (or download [ZIP](https://github.com/Maryannyy/1401-linux-port/archive/refs/heads/main.zip) / [TAR.GZ](https://github.com/Maryannyy/1401-linux-port/archive/refs/heads/main.tar.gz)):

```bash
git clone https://github.com/Maryannyy/1401-linux-port.git ~/1401-linux
cd ~/1401-linux
./install.sh
```

This checks dependencies, installs the desktop entry (**1401 for Linux**) into your application menu, and links `1401-linux` in `~/.local/bin`.

To run directly without installing:

```bash
./run.sh
```

## Uninstall

```bash
cd ~/1401-linux
./uninstall.sh          # interactive prompt for user data
./uninstall.sh --purge  # also removes ~/.local/share/nullmoth-linux
```

## License

Based on `nullmoth/1401` under the **PolyForm Noncommercial License 1.0.0** ([LICENSE](LICENSE)). Third-party components retain their respective licenses ([NOTICE.md](NOTICE.md)).
