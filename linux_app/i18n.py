"""Bilingual (Russian / English) UI strings for 1401 for Linux."""

STRINGS = {
    "ru": {
        "window_title": "1401 for Linux — Подготовка macOS OpenCore",
        "header_title": "1401 for Linux",
        "header_subtitle": "Пошаговая подготовка OpenCore EFI и загрузочной USB-флешки macOS под ваше железо",
        "btn_settings": "⚙ Настройки",
        "log_box": "Журнал выполнения",
        "status_ready": "Готов к работе",
        "tab_scan": "1. Проверка ПК",
        "tab_build": "2. Сборка OpenCore",
        "tab_guide": "3. Настройка BIOS",
        "tab_usb": "4. Запись USB",
        "scan_desc": (
            "Шаг 1. Сканирование оборудования через sysfs, Hardware-Sniffer и дамп таблиц ACPI.\n"
            "Для чтения таблиц ACPI (/sys/firmware/acpi/tables) один раз потребуется пароль администратора (pkexec)."
        ),
        "btn_scan": "Проверить этот ПК",
        "scan_group": "Обнаруженное оборудование",
        "scan_not_run": "ПК ещё не проверен.",
        "scan_read_err": "Ошибка чтения отчёта: {err}",
        "scan_cpu": "Процессор",
        "scan_mb": "Материнская плата",
        "scan_gpu": "Видеокарта",
        "scan_drives": "Накопители",
        "scan_acpi": "ACPI",
        "scan_unknown_cpu": "Неизвестный CPU",
        "scan_unknown_mb": "Неизвестная плата",
        "scan_none": "Не определена",
        "scan_no_drives": "Не определены",
        "scan_dsdt_ok": "DSDT.aml готов",
        "scan_dsdt_missing": "DSDT.aml отсутствует",
        "scan_running": "Сканирование оборудования...",
        "scan_done": "Сканирование завершено",
        "scan_failed": "Сканирование завершилось с ошибкой (см. журнал).",
        "build_desc": "Шаг 2. Генерация конфигурации OpenCore (OpCore-Simplify + правила 1401) и проверка через ocvalidate.",
        "label_macos": "Версия macOS:",
        "macos_auto": "Авто (рекомендуемая для вашего железа)",
        "chk_external": "Установка на внешний USB/Thunderbolt-диск (--external-target)",
        "chk_new_id": "Сгенерировать новый серийный номер SMBIOS (--new-identity)",
        "chk_legacy": "Разрешить устаревшие видеокарты (--legacy)",
        "btn_build": "Собрать OpenCore EFI",
        "btn_open_efi": "Открыть папку EFI",
        "build_not_run": "Сборка ещё не выполнялась.",
        "build_running": "Сборка OpenCore EFI и проверка ocvalidate...",
        "build_done_status": "OpenCore собран для macOS {ver} ({smbios})",
        "build_summary_ok": (
            "<b>Статус:</b> Успешно<br>"
            "<b>macOS:</b> {ver}<br>"
            "<b>SMBIOS:</b> {smbios}<br>"
            "<b>OCLP:</b> {oclp}"
        ),
        "yes": "Да",
        "no": "Нет",
        "build_failed": "Сборка OpenCore не удалась (см. журнал).",
        "need_scan_title": "Нет данных сканирования",
        "need_scan_msg": "Сначала выполните шаг 1 (Проверка ПК).",
        "guide_desc": (
            "Шаг 3. Персональная инструкция по настройке BIOS именно для вашей материнской платы и собранного OpenCore.\n"
            "Откроется в браузере в виде локальной HTML-страницы."
        ),
        "btn_guide": "Сгенерировать и открыть инструкцию BIOS",
        "guide_saved": "Инструкция сохранена и открыта: {path}",
        "guide_status_ok": "Инструкция BIOS открыта",
        "need_scan_build_title": "Недостаточно данных",
        "need_scan_build_msg": "Сначала выполните шаги 1 (Проверка ПК) и 2 (Сборка OpenCore).",
        "guide_err_title": "Ошибка генерации инструкции",
        "usb_desc": (
            "Шаг 4. Выберите USB-флешку (минимум 4 ГБ). Все данные на выбранной флешке будут удалены.\n"
            "Системные и внутренние диски автоматически скрыты и защищены от перезаписи."
        ),
        "usb_avail": "Доступные USB-накопители:",
        "btn_usb_refresh": "Обновить список",
        "btn_write_usb": "Создать загрузочную флешку 1401",
        "usb_none": "USB-флешки не найдены. Подключите флешку и нажмите «Обновить список».",
        "usb_ready": "Готов",
        "usb_blocked": "Заблокирован: {reason}",
        "usb_err_log": "Ошибка списка USB: {err}",
        "need_efi_title": "Нет собранного EFI",
        "need_efi_msg": "Сначала соберите OpenCore на шаге 2.",
        "no_usb_title": "Флешка не выбрана",
        "no_usb_msg": "Выберите безопасный USB-накопитель из списка.",
        "confirm_erase_title": "Подтверждение стирания",
        "confirm_erase_msg": (
            "Все данные на диске:\n\n"
            "  Устройство: {path}\n"
            "  Модель: {model}\n"
            "  Размер: {size} GiB\n\n"
            "будут ПОЛНОСТЬЮ УНИЧТОЖЕНЫ. Продолжить?"
        ),
        "usb_writing": "Запись флешки {path}...",
        "usb_done_title": "Готово",
        "usb_done_msg": "Загрузочная флешка {path} успешно создана!",
        "usb_done_status": "Флешка {path} готова",
        "status_done": "Готово",
        "status_err": "Ошибка: {err}",
        "err_title": "Ошибка",
        "settings_title": "Настройки — 1401 for Linux",
        "settings_lang": "Язык интерфейса:",
        "settings_theme": "Тема оформления:",
        "theme_dark": "Тёмная",
        "theme_light": "Светлая",
        "settings_large_usb": "Разрешить большие USB-диски (> 256 GiB)",
        "settings_exp_drivers": "Экспериментальные драйверы (AMD RDNA 4, MediaTek Wi-Fi)",
        "settings_auto_open_efi": "Автоматически открывать папку EFI после сборки",
        "settings_clear_cache": "Очистить данные сканирования и сборки",
        "settings_clear_confirm_title": "Очистка данных",
        "settings_clear_confirm_msg": "Удалить сохранённые результаты сканирования, собранный EFI и инструкцию BIOS?",
        "settings_cleared": "Данные сканирования и сборки очищены.",
        "btn_save": "Сохранить",
        "btn_cancel": "Отмена",
    },
    "en": {
        "window_title": "1401 for Linux — macOS OpenCore Builder",
        "header_title": "1401 for Linux",
        "header_subtitle": "Step-by-step OpenCore EFI builder and bootable macOS USB stick creator for your hardware",
        "btn_settings": "⚙ Settings",
        "log_box": "Execution Log",
        "status_ready": "Ready",
        "tab_scan": "1. Check PC",
        "tab_build": "2. Build OpenCore",
        "tab_guide": "3. BIOS Guide",
        "tab_usb": "4. Create USB",
        "scan_desc": (
            "Step 1. Scan hardware via sysfs, Hardware-Sniffer, and dump ACPI tables.\n"
            "Reading ACPI tables (/sys/firmware/acpi/tables) requires administrator privileges once (pkexec)."
        ),
        "btn_scan": "Check this PC",
        "scan_group": "Detected Hardware",
        "scan_not_run": "This PC has not been scanned yet.",
        "scan_read_err": "Failed to read report: {err}",
        "scan_cpu": "Processor",
        "scan_mb": "Motherboard",
        "scan_gpu": "Graphics",
        "scan_drives": "Storage Drives",
        "scan_acpi": "ACPI",
        "scan_unknown_cpu": "Unknown CPU",
        "scan_unknown_mb": "Unknown Motherboard",
        "scan_none": "Not detected",
        "scan_no_drives": "Not detected",
        "scan_dsdt_ok": "DSDT.aml ready",
        "scan_dsdt_missing": "DSDT.aml missing",
        "scan_running": "Scanning hardware...",
        "scan_done": "Hardware scan complete",
        "scan_failed": "Hardware scan failed (see execution log).",
        "build_desc": "Step 2. Generate OpenCore EFI (OpCore-Simplify + 1401 rules) and validate with ocvalidate.",
        "label_macos": "macOS version:",
        "macos_auto": "Auto (recommended for your hardware)",
        "chk_external": "Install to external USB/Thunderbolt drive (--external-target)",
        "chk_new_id": "Generate new SMBIOS serial number (--new-identity)",
        "chk_legacy": "Allow legacy GPUs (--legacy)",
        "btn_build": "Build OpenCore EFI",
        "btn_open_efi": "Open EFI Folder",
        "build_not_run": "No build has been run yet.",
        "build_running": "Building OpenCore EFI and running ocvalidate...",
        "build_done_status": "OpenCore built for macOS {ver} ({smbios})",
        "build_summary_ok": (
            "<b>Status:</b> Success<br>"
            "<b>macOS:</b> {ver}<br>"
            "<b>SMBIOS:</b> {smbios}<br>"
            "<b>OCLP:</b> {oclp}"
        ),
        "yes": "Yes",
        "no": "No",
        "build_failed": "OpenCore build failed (see execution log).",
        "need_scan_title": "Missing scan data",
        "need_scan_msg": "Please complete Step 1 (Check PC) first.",
        "guide_desc": (
            "Step 3. Personalized BIOS setup guide tailored to your motherboard and OpenCore config.\n"
            "Opens in your default web browser as a local HTML page."
        ),
        "btn_guide": "Generate & Open BIOS Guide",
        "guide_saved": "Guide saved and opened: {path}",
        "guide_status_ok": "BIOS guide opened",
        "need_scan_build_title": "Missing data",
        "need_scan_build_msg": "Please complete Step 1 (Check PC) and Step 2 (Build OpenCore) first.",
        "guide_err_title": "Failed to generate guide",
        "usb_desc": (
            "Step 4. Select a USB flash drive (4 GB minimum). All data on the selected drive will be erased.\n"
            "System and internal drives are automatically hidden and protected."
        ),
        "usb_avail": "Available USB drives:",
        "btn_usb_refresh": "Refresh List",
        "btn_write_usb": "Create 1401 Bootable USB",
        "usb_none": "No USB drives found. Plug in a flash drive and click Refresh List.",
        "usb_ready": "Ready",
        "usb_blocked": "Blocked: {reason}",
        "usb_err_log": "USB list error: {err}",
        "need_efi_title": "No built EFI",
        "need_efi_msg": "Please build OpenCore EFI in Step 2 first.",
        "no_usb_title": "No drive selected",
        "no_usb_msg": "Select a safe USB drive from the list.",
        "confirm_erase_title": "Confirm Erase",
        "confirm_erase_msg": (
            "All data on:\n\n"
            "  Device: {path}\n"
            "  Model: {model}\n"
            "  Size: {size} GiB\n\n"
            "will be PERMANENTLY DESTROYED. Continue?"
        ),
        "usb_writing": "Writing USB drive {path}...",
        "usb_done_title": "Done",
        "usb_done_msg": "Bootable USB stick {path} created successfully!",
        "usb_done_status": "USB drive {path} ready",
        "status_done": "Done",
        "status_err": "Error: {err}",
        "err_title": "Error",
        "settings_title": "Settings — 1401 for Linux",
        "settings_lang": "Interface language:",
        "settings_theme": "Theme:",
        "theme_dark": "Dark",
        "theme_light": "Light",
        "settings_large_usb": "Allow large USB drives (> 256 GiB)",
        "settings_exp_drivers": "Experimental drivers (AMD RDNA 4, MediaTek Wi-Fi)",
        "settings_auto_open_efi": "Automatically open EFI folder after build",
        "settings_clear_cache": "Clear scan & build data",
        "settings_clear_confirm_title": "Clear Data",
        "settings_clear_confirm_msg": "Delete saved scan results, built EFI, and BIOS guide?",
        "settings_cleared": "Scan and build data cleared.",
        "btn_save": "Save",
        "btn_cancel": "Cancel",
    },
}


def detect_default_language() -> str:
    import os
    lang = (os.environ.get("LC_ALL") or os.environ.get("LANG") or "").lower()
    return "ru" if lang.startswith("ru") else "en"
