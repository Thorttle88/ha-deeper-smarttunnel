export const translations = {
  en: {
    distribution_partial:
      "Incomplete Smart categories: total shares are unknown.",
    rules_not_health: "rule distribution, not operational health",
    domain_short: "Domains",
    unknown_date: "Creation date unknown",
    csv_category: "CSV export / comparison category",
    interval_minutes: "Read interval (minutes)",
    csv_load_step: "1 · Load local CSV",
    csv_preview_step: "2 · Calculate preview",
    csv_download_step: "3 · Download / copy",
    csv_export_step:
      "Preview does not apply changes. Download or copy CSV locally; JSON diff reports are available below.",
    dpn_state: "DPN and node selection",
    dpn_mode: "Global DPN mode",
    dpn_smart: "Smart",
    dpn_full: "Full route",
    dpn_disabled: "Disabled",
    smart_backup: "Smart backup tunnel",
    full_target: "Full Route target",
    selected_tunnel: "Selected tunnel",
    node_selection: "Node selection mode",
    node_none: "Regular",
    node_random: "Random",
    node_domain: "Domain-aware",
    node_rr: "Round robin",
    active_ips: "Active IP count",
    active_ip: "Reported active IP",
    field: "Field",
    value: "Value",
    active_not_health:
      "Active IP count is not a rule count or evidence of exit availability, latency or quality.",
    operational_hint:
      "Read-only observations. Refresh reads state; it does not reinitialize nodes. Unknown values stay unknown. Global DPN mode is separate from Direct rules.",
    overview: "Overview",
    routing: "Routing",
    tunnels: "Tunnels",
    import: "Import and export",
    backups: "Backups",
    settings: "Settings and diagnostics",
    smart_domain: "Domains through DPN",
    direct_domain: "Direct domains",
    smart_ip: "IPs through DPN",
    direct_ip: "Direct IPs",
    readonly: "Read only · no changes to AtomOS",
    refresh: "Refresh",
    loading: "Loading…",
    available: "Connected",
    unavailable: "Unavailable",
    stale: "Stale data",
    ha_transport_error: "Home Assistant connection unavailable · cached data",
    atomos_error: "AtomOS error",
    cache_refresh_error: "Cached snapshot could not be refreshed",
    retention_deferred:
      "A new limit takes effect after the next verified backup. Changing it does not delete files now.",
    missing: "Missing backup file",
    history_check_on_open:
      "Backup count is indexed; integrity is checked when opening backup history.",
    unknown: "Unknown",
    last_success: "Last successful read",
    firmware: "AtomOS firmware",
    version: "Integration version",
    search: "Search",
    all: "All",
    domain: "Domain",
    region: "Region",
    country: "Country",
    tunnel: "Tunnel",
    ip: "IP address",
    direct: "Direct connection",
    route_type: "Route type",
    size: "Rows per page",
    previous: "Previous",
    next: "Next",
    found: "Found / total",
    empty: "No records",
    copy: "Copy",
    copied: "Copied",
    export_csv: "Download CSV",
    export_json: "Download JSON",
    export_filtered: "Download filtered CSV",
    distribution: "Rules by tunnel (not tunnel health)",
    total_rules: "Total routing rules",
    no_devices:
      "No loaded devices. Configure or reload the integration in Home Assistant.",
    device: "Device",
    admin: "Administrator access required",
    csv_hint:
      "Local project CSV, without a header. Native AtomOS import compatibility is not claimed.",
    upload: "Choose CSV file or drop it here",
    csv: "CSV content (paste here)",
    merge: "Merge · preserve existing rules",
    exact: "Exact · calculate replacement",
    exact_warning:
      "Exact may calculate deletions in the selected category only. This preview does not apply changes.",
    preview: "Calculate preview",
    report: "Download difference report",
    source_count: "Original records",
    target_count: "Target records",
    additions: "Additions",
    deletions: "Deletions",
    changes: "Changes",
    unchanged: "Unchanged",
    fingerprint: "Configuration fingerprint",
    created: "Created",
    before: "Before",
    after: "After",
    create_backup: "Create backup",
    complete: "Complete routing snapshot",
    partial: "Partial routing snapshot",
    corrupt: "Corrupt backup",
    format: "Format",
    bytes: "Bytes",
    view: "View content",
    download: "Download JSON",
    compare: "Compare",
    current: "Current configuration",
    delete: "Delete locally",
    confirm_delete:
      "Delete only this local history copy? Original v1/v2 files and AtomOS remain unchanged.",
    cancel: "Cancel",
    confirm: "Confirm deletion",
    not_comparable: "Cannot compare unknown or unavailable categories",
    retention: "New backups to retain (2–200)",
    save: "Save locally",
    retention_hint:
      "Default 20. Legacy copies and the last complete snapshot are protected during automatic retention.",
    ha_settings: "Home Assistant integration settings",
    diagnostics: "Download safe diagnostics",
    tls_mode: "TLS mode",
    update_interval: "Polling interval (seconds)",
    category: "Routing category",
    error: "Error",
    retry: "Retry",
    line: "Line",
    backup_scope:
      "Complete means the four routing lists, not all AtomOS settings or an atomic snapshot.",
    operation_failed:
      "Operation failed. Check device availability, selected category and backup integrity.",
    response_too_large:
      "Response exceeds the 8 MB limit. Use a smaller category or filtered export.",
    unknown_tunnel: "Unknown target tunnel",
    empty_exact: "Exact requires a nonempty CSV",
    category_unavailable: "The category is unavailable; its content is unknown",
    errors: {
      not_loaded: "Device is not loaded.",
      operation_failed: "Unable to produce verified preview or backup.",
      unavailable: "Device inventory unavailable.",
      device_unavailable:
        "The device is unavailable or returned an HTTP error.",
      authentication_error:
        "Authentication was rejected. Check your credentials.",
      session_expired:
        "The session expired and could not be restored. Reauthenticate.",
      unknown_response:
        "The response format is not supported. Download sanitized diagnostics.",
      missing_fields: "The response is missing required inventory fields.",
      pagination_error:
        "Inventory pagination is inconsistent, repeated or incomplete.",
      completeness_unproven:
        "Inventory completeness cannot be proved: no verified total is available. The list is not treated as empty.",
      tunnel_format: "The tunnel list has an unsupported format.",
      business_error:
        "AtomOS reported an application error. No configuration was changed.",
      unsafe_destination:
        "Unsafe destination or HTTP redirect rejected. No redirect is followed.",
      dns_error:
        "DNS resolution failed in Home Assistant Core. Check DNS and the device route.",
      unsafe_dns_address:
        "DNS returned a forbidden address or mixed safe/unsafe addresses. No connection was made.",
      dns_address_changed:
        "The pinned DNS address changed. Verify the device and reload the entry.",
      tls_error:
        "The TLS connection failed. No fallback to HTTP or weaker verification was attempted.",
      certificate_verification_error:
        "Certificate verification failed. The library did not supply a more specific supported reason.",
      untrusted_certificate:
        "The certificate chain or issuer is not trusted. Check the certificate; no automatic downgrade is allowed.",
      certificate_name_mismatch:
        "The certificate does not match the requested hostname or IP address. Try the verified device name or configure its certificate pin.",
      certificate_expired:
        "Certificate verification reported an expired certificate. Check the device certificate.",
      certificate_fingerprint_mismatch:
        "The leaf certificate SHA-256 pin did not match. Verify the new certificate independently, then update the pin through Reconfigure.",
      invalid_certificate_fingerprint:
        "Enter exactly 64 hexadecimal SHA-256 certificate characters (colons, spaces or hyphens are accepted). MD5, SHA-1 and SPKI pins are not supported.",
      invalid_tls_settings:
        "Select a valid HTTPS policy. HTTP uses strict as the neutral default without TLS; fingerprint/insecure and certificate pins cannot be used with HTTP. Pins are only allowed in fingerprint mode.",
      rsa_encryption_error:
        "Unable to encrypt the login password. Use 1–214 UTF-8 bytes. No plaintext fallback is allowed.",
      rsa_key_error:
        "The AtomOS login public key is invalid or incompatible with RSA-2048. Check firmware compatibility; no plaintext fallback is allowed.",
      atomos_decryption_error:
        "AtomOS could not decrypt the login password (decryptionError). Automatic login attempts stopped. Check the firmware/public-key compatibility.",
      login_request_error:
        "AtomOS rejected the login request (HTTP 400). Check the required credentials and protocol compatibility.",
      login_response_error:
        "The login response has no supported boolean success result. Authentication was not accepted; no protected snapshot is assumed.",
      csv_too_large: "CSV error at line {line}: file is too large.",
      csv_column_count: "CSV error at line {line}: incorrect column count.",
      csv_invalid_record: "CSV error at line {line}: invalid record.",
      csv_conflicting_duplicate:
        "CSV error at line {line}: conflicting duplicate.",
      csv_invalid_encoding_or_csv:
        "CSV error at line {line}: invalid UTF-8 or CSV syntax.",
      csv_invalid_domain: "CSV error at line {line}: invalid domain name.",
      csv_invalid_ip: "CSV error at line {line}: invalid IP address.",
      csv_invalid_tunnel: "CSV error at line {line}: invalid tunnel code.",
      csv_invalid_region: "CSV error at line {line}: invalid region code.",
      csv_invalid_country: "CSV error at line {line}: invalid country code.",
      response_too_large: "Response exceeds the 8 MB limit.",
      unknown_tunnel: "Unknown target tunnel.",
      empty_exact: "Exact requires a nonempty CSV.",
      category_unavailable:
        "Routing category is unavailable; its content is unknown.",
      backup_corrupt:
        "Backup or history index is corrupt. The original files are retained.",
      backup_not_found: "This backup was not found for the selected device.",
      backup_history_full:
        "The history safety bound was reached. Download and remove local copies explicitly.",
      confirmation_required:
        "Explicit local deletion confirmation is required.",
      backup_storage_error:
        "Local storage failed. Check free disk space and HA storage access. No device change was made.",
      csv_unknown_tunnel: "CSV error at line {line}: unknown tunnel code.",
      backup_index_corrupt:
        "Backup history index/journal could not be safely reconciled. Files were preserved.",
      backup_missing: "The indexed backup file is missing.",
    },
    sort: "Sort",
    sort_direction: "Sort direction",
    mode: "Preview mode",
    share: "Share of rules",
    status: "Status",
    category_available: "Available",
    unsupported: "Unsupported",
    session_recoveries: "Session recoveries",
    backup_size: "JSON size, bytes",
    count: "Records",
    checksum: "Category checksum",
    json_content: "JSON content",
    first_line: "First occurrence",
    manual_copy:
      "Clipboard access is unavailable. Copy the selected text with Ctrl+C (⌘C).",
  },
  ru: {
    distribution_partial: "Smart-категории неполны: общие доли неизвестны.",
    rules_not_health: "распределение правил, не состояние узлов",
    domain_short: "Домены",
    unknown_date: "Дата создания неизвестна",
    csv_category: "Категория CSV и сравнения",
    interval_minutes: "Интервал чтения (минуты)",
    csv_load_step: "1 · Загрузка локального CSV",
    csv_preview_step: "2 · Предварительный расчёт",
    csv_download_step: "3 · Скачивание и копирование",
    csv_export_step:
      "Предпросмотр не применяет изменения. CSV можно скачать или скопировать локально; отчёт JSON доступен ниже.",
    dpn_state: "DPN и выбор узлов",
    dpn_mode: "Глобальный режим DPN",
    dpn_smart: "Smart",
    dpn_full: "Полная маршрутизация",
    dpn_disabled: "Отключён",
    smart_backup: "Резервный туннель Smart",
    full_target: "Цель полной маршрутизации",
    selected_tunnel: "Выбранный туннель",
    node_selection: "Выбор узлов",
    node_none: "Обычный",
    node_random: "Случайный",
    node_domain: "С учётом домена",
    node_rr: "По кругу",
    active_ips: "Количество активных IP",
    active_ip: "Активный IP по данным AtomOS",
    field: "Поле",
    value: "Значение",
    active_not_health:
      "Число активных IP не равно числу правил и не доказывает доступность, задержку или качество выхода.",
    operational_hint:
      "Только чтение. Обновление перечитывает состояние, а не переинициализирует узлы. Неизвестные значения не угадываются. Глобальный DPN не равен Direct-правилам.",
    overview: "Обзор",
    routing: "Маршрутизация",
    tunnels: "Туннели",
    import: "Импорт и экспорт",
    backups: "Резервные копии",
    settings: "Настройки и диагностика",
    smart_domain: "Домены через DPN",
    direct_domain: "Домены напрямую",
    smart_ip: "IP через DPN",
    direct_ip: "IP напрямую",
    readonly: "Только чтение · настройки AtomOS не изменяются",
    refresh: "Обновить",
    loading: "Загрузка…",
    available: "Подключено",
    unavailable: "Недоступно",
    stale: "Устаревшие данные",
    ha_transport_error: "Нет связи с Home Assistant · данные из кеша",
    atomos_error: "Ошибка AtomOS",
    cache_refresh_error: "Не удалось обновить кешированный снимок",
    retention_deferred:
      "Новый лимит применяется после следующей проверенной копии. Изменение настройки сейчас не удаляет файлы.",
    missing: "Файл копии отсутствует",
    history_check_on_open:
      "Показано количество копий в индексе; целостность проверяется при открытии истории.",
    unknown: "Неизвестно",
    last_success: "Последнее успешное чтение",
    firmware: "Прошивка AtomOS",
    version: "Версия интеграции",
    search: "Поиск",
    all: "Все",
    domain: "Домен",
    region: "Регион",
    country: "Страна",
    tunnel: "Туннель",
    ip: "IP-адрес",
    direct: "Прямое подключение",
    route_type: "Тип маршрута",
    size: "Записей на странице",
    previous: "Назад",
    next: "Вперёд",
    found: "Найдено / всего",
    empty: "Список пуст",
    copy: "Копировать",
    copied: "Скопировано",
    export_csv: "Скачать CSV",
    export_json: "Скачать JSON",
    export_filtered: "Скачать отфильтрованный CSV",
    distribution: "Распределение правил (не состояние туннелей)",
    total_rules: "Всего правил",
    no_devices:
      "Нет загруженных устройств. Настройте или перезагрузите интеграцию в Home Assistant.",
    device: "Устройство",
    admin: "Требуются права администратора",
    csv_hint:
      "Локальный CSV проекта без заголовка. Совместимость со штатным импортом AtomOS не заявляется.",
    upload: "Выберите CSV-файл или перетащите его сюда",
    csv: "Содержимое CSV (можно вставить из буфера)",
    merge: "Merge · сохранить существующие правила",
    exact: "Exact · расчёт полного соответствия",
    exact_warning:
      "Exact может рассчитать удаления только в выбранной категории. Предпросмотр ничего не применяет.",
    preview: "Рассчитать изменения",
    report: "Скачать отчёт о различиях",
    source_count: "Исходных записей",
    target_count: "Целевых записей",
    additions: "Добавления",
    deletions: "Удаления",
    changes: "Изменения",
    unchanged: "Без изменений",
    fingerprint: "Контрольная сумма конфигурации",
    created: "Создано",
    before: "До",
    after: "После",
    create_backup: "Создать копию",
    complete: "Полный снимок маршрутизации",
    partial: "Частичный снимок маршрутизации",
    corrupt: "Повреждённая копия",
    format: "Формат",
    bytes: "Байт",
    view: "Посмотреть содержимое",
    download: "Скачать JSON",
    compare: "Сравнить",
    current: "Текущая конфигурация",
    delete: "Удалить локально",
    confirm_delete:
      "Удалить только эту локальную копию истории? Исходные файлы v1/v2 и AtomOS не изменятся.",
    cancel: "Отмена",
    confirm: "Подтвердить удаление",
    not_comparable: "Нельзя сравнить неизвестные или недоступные категории",
    retention: "Хранить новых копий (2–200)",
    save: "Сохранить локально",
    retention_hint:
      "По умолчанию 20. Миграционные копии и последний полный снимок защищены при автоматической очистке.",
    ha_settings: "Настройки интеграции Home Assistant",
    diagnostics: "Скачать безопасную диагностику",
    tls_mode: "Режим TLS",
    update_interval: "Интервал опроса (секунд)",
    category: "Категория маршрутов",
    error: "Ошибка",
    retry: "Повторить",
    line: "Строка",
    backup_scope:
      "Полный снимок охватывает четыре списка, а не все настройки AtomOS, и не гарантирует атомарность.",
    operation_failed:
      "Операция не выполнена. Проверьте доступность устройства, категорию и целостность копии.",
    response_too_large:
      "Ответ превышает 8 МБ. Выберите меньшую категорию или отфильтрованный экспорт.",
    unknown_tunnel: "Неизвестный целевой туннель",
    empty_exact: "Для Exact требуется непустой CSV",
    category_unavailable: "Категория недоступна; её содержимое неизвестно",
    errors: {
      not_loaded: "Устройство не загружено.",
      operation_failed:
        "Не удалось получить проверенный предпросмотр или резервную копию.",
      unavailable: "Инвентарь устройства недоступен.",
      device_unavailable: "Устройство недоступно или вернуло ошибку HTTP.",
      authentication_error: "Авторизация отклонена. Проверьте учётные данные.",
      session_expired:
        "Сессия истекла и не была восстановлена. Пройдите повторную авторизацию.",
      unknown_response:
        "Формат ответа не поддерживается. Скачайте обезличенную диагностику.",
      missing_fields: "В ответе отсутствуют обязательные поля инвентаря.",
      pagination_error:
        "Пагинация непоследовательна, содержит повторы или неполные данные.",
      completeness_unproven:
        "Полноту инвентаря невозможно доказать: достоверный total отсутствует. Список не считается пустым.",
      tunnel_format: "Формат списка туннелей не поддерживается.",
      business_error:
        "AtomOS сообщил об ошибке бизнес-логики. Конфигурация не изменена.",
      unsafe_destination:
        "Небезопасный адрес или HTTP-редирект отклонён. Переход не выполняется.",
      dns_error:
        "Не удалось разрешить DNS-имя из Home Assistant Core. Проверьте DNS и маршрут к устройству.",
      unsafe_dns_address:
        "DNS вернул запрещённый адрес или смешанный набор безопасных и небезопасных адресов. Соединение не установлено.",
      dns_address_changed:
        "Закреплённый DNS-адрес изменился. Проверьте устройство и перезагрузите запись.",
      tls_error:
        "Ошибка соединения TLS. Переход на HTTP или ослабление проверки не выполнялись.",
      certificate_verification_error:
        "Проверка сертификата не пройдена. Библиотека не предоставила более точной поддерживаемой причины.",
      untrusted_certificate:
        "Цепочка сертификата или издатель не являются доверенными. Проверьте сертификат; автоматическое ослабление проверки запрещено.",
      certificate_name_mismatch:
        "Имя или IP-адрес не совпадает с сертификатом. Используйте проверенное имя устройства либо настройте отпечаток его сертификата.",
      certificate_expired:
        "Проверка сертификата сообщила об истечении срока действия. Проверьте сертификат устройства.",
      certificate_fingerprint_mismatch:
        "SHA-256 отпечаток конечного сертификата не совпал. Независимо проверьте новый сертификат и обновите отпечаток через повторную настройку.",
      invalid_certificate_fingerprint:
        "Введите ровно 64 шестнадцатеричных символа SHA-256 сертификата; допустимы двоеточия, пробелы и дефисы. MD5, SHA-1 и SPKI не поддерживаются.",
      invalid_tls_settings:
        "Выберите допустимую проверку HTTPS. Для HTTP оставьте проверку сертификата как нейтральное значение без TLS. Режим отпечатка и небезопасный режим для HTTP запрещены.",
      rsa_encryption_error:
        "Не удалось зашифровать пароль входа. Допустимо от 1 до 214 байт UTF-8. Отправка открытого пароля запрещена.",
      rsa_key_error:
        "Открытый ключ входа AtomOS повреждён или несовместим с RSA-2048. Проверьте совместимость прошивки. Открытый пароль не отправляется.",
      atomos_decryption_error:
        "AtomOS не смог расшифровать пароль входа. Повторные автоматические попытки остановлены. Проверьте совместимость прошивки и открытого ключа.",
      login_request_error:
        "AtomOS отклонил запрос входа (HTTP 400). Проверьте обязательные учётные данные и совместимость протокола.",
      login_response_error:
        "В ответе входа нет ожидаемого логического результата. Авторизация не подтверждена; конфигурация не считается прочитанной.",
      csv_too_large: "Ошибка CSV в строке {line}: слишком большой файл.",
      csv_column_count:
        "Ошибка CSV в строке {line}: неверное количество столбцов.",
      csv_invalid_record: "Ошибка CSV в строке {line}: некорректная запись.",
      csv_conflicting_duplicate:
        "Ошибка CSV в строке {line}: конфликтующая повторная запись.",
      csv_invalid_encoding_or_csv:
        "Ошибка CSV в строке {line}: неверная кодировка UTF-8 или синтаксис CSV.",
      csv_invalid_domain: "Ошибка CSV в строке {line}: некорректный домен.",
      csv_invalid_ip: "Ошибка CSV в строке {line}: некорректный IP-адрес.",
      csv_invalid_tunnel:
        "Ошибка CSV в строке {line}: некорректный код туннеля.",
      csv_invalid_region:
        "Ошибка CSV в строке {line}: некорректный код региона.",
      csv_invalid_country:
        "Ошибка CSV в строке {line}: некорректный код страны.",
      response_too_large: "Ответ превышает ограничение 8 МБ.",
      unknown_tunnel: "Неизвестный целевой туннель.",
      empty_exact: "Для Exact требуется непустой CSV.",
      category_unavailable: "Категория недоступна; её содержимое неизвестно.",
      backup_corrupt:
        "Копия или индекс истории повреждены. Исходные файлы сохранены.",
      backup_not_found: "Эта копия не найдена у выбранного устройства.",
      backup_history_full:
        "Достигнут защитный предел истории. Скачайте и явно удалите локальные копии.",
      confirmation_required:
        "Требуется явное подтверждение локального удаления.",
      backup_storage_error:
        "Ошибка локального хранилища. Проверьте свободное место и доступ к хранилищу HA. Устройство не изменялось.",
      csv_unknown_tunnel:
        "Ошибка CSV в строке {line}: неизвестный код туннеля.",
      backup_index_corrupt:
        "Не удалось безопасно восстановить индекс/журнал истории. Файлы сохранены.",
      backup_missing: "Файл резервной копии отсутствует.",
    },
    sort: "Сортировка",
    sort_direction: "Порядок сортировки",
    mode: "Режим предварительного расчёта",
    share: "Доля правил",
    status: "Состояние",
    category_available: "Доступно",
    unsupported: "Не поддерживается",
    session_recoveries: "Восстановлений сессии",
    backup_size: "Размер JSON, байт",
    count: "Записей",
    checksum: "Контрольная сумма категории",
    json_content: "Содержимое JSON",
    first_line: "Первая запись",
    manual_copy:
      "Доступ к буферу обмена недоступен. Скопируйте выделенный текст: Ctrl+C (⌘C).",
  },
};
