# 1401 for Linux

[English version](README.md)

Порт [nullmoth/1401](https://github.com/nullmoth/1401) (на базе **v3.1**) для Linux с нативным графическим интерфейсом на **PyQt6** (русский и английский языки).

1401 сканирует оборудование ПК, собирает конфигурацию OpenCore EFI на базе OpCore-Simplify и правил 1401, проверяет её через `ocvalidate`, формирует персональную инструкцию по настройке BIOS и записывает загрузочную USB-флешку с macOS Recovery напрямую с серверов Apple.

## Возможности

- **Двуязычный интерфейс (Русский / English)** с мгновенным переключением и тёмной/светлой темой через кнопку **⚙ Настройки**.
- **Шаг 1 — Проверка ПК:** сканирование железа через `sysfs` / `Hardware-Sniffer` и дамп таблиц `/sys/firmware/acpi/tables` с однократным запросом прав (`pkexec`).
- **Шаг 2 — Сборка OpenCore EFI:** запуск `p1401.engine` в изолированном процессе, применение правил 1401 и валидация через `ocvalidate.linux`.
- **Шаг 3 — Настройка BIOS:** генерация персональной HTML-инструкции по BIOS и открытие в браузере.
- **Шаг 4 — Запись USB-флешки:** отображение только USB-дисков (`lsblk`), защита системных дисков и разделов ОС, разметка GPT + FAT32 (`parted`, `mkfs.vfat`), загрузка и проверка подписи macOS Recovery (`BaseSystem.dmg` + chunklist) и копирование `EFI/`.
- **Настройки (⚙):** язык (`Русский` / `English`), тема (`Тёмная` / `Светлая`), разрешение больших USB-дисков (`> 256 GiB`), экспериментальные драйверы (`AMD RDNA 4`, `MediaTek Wi-Fi`), автооткрытие папки EFI после сборки и очистка кэша сканирования/сборки.

## Требования

- **Python 3.12+** с пакетами `PyQt6` и `certifi`
- Системные утилиты: `lsblk`, `parted`, `mkfs.vfat` (`dosfstools`), `pkexec` (или `sudo`)
- Опционально: `gcc` (только для пересборки `bin/nm_cpuinfo`)

## Установка

Склонируйте репозиторий (или скачайте [ZIP](https://github.com/Maryannyy/1401-linux-port/archive/refs/heads/main.zip) / [TAR.GZ](https://github.com/Maryannyy/1401-linux-port/archive/refs/heads/main.tar.gz)):

```bash
git clone https://github.com/Maryannyy/1401-linux-port.git ~/1401-linux
cd ~/1401-linux
./install.sh
```

Скрипт проверит зависимости, добавит ярлык **1401 for Linux** в меню приложений и создаст команду `1401-linux` в `~/.local/bin`.

Запуск без установки:

```bash
./run.sh
```

## Удаление

```bash
cd ~/1401-linux
./uninstall.sh          # с вопросом об удалении данных пользователя
./uninstall.sh --purge  # также удалит ~/.local/share/nullmoth-linux
```

## Лицензия

Основано на `nullmoth/1401`, распространяется под лицензией **PolyForm Noncommercial License 1.0.0** ([LICENSE](LICENSE)). Сторонние компоненты сохраняют свои лицензии ([NOTICE.md](NOTICE.md)).
