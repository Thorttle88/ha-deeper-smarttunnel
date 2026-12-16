# Issue #23 — Smart Routing Inspector

Source: https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/23

updated_at: 2026-12-14T16:39:10Z

Body SHA-256: `57599db49e8c46a77a8f6680e5841c24f25beb98bf2d9f7310d1f166d6df14ad`

## Approved requirements (verbatim)

Приоритет владельца 2026-12-14: основная ценность продукта — работоспособная Smart Routing, выявление проблем и подготовка исправлений. Аппаратный мониторинг отложить. Обобщить результаты #8 и #18/PR #20, не дублировать диагностические инструменты; #22 оставить минимальным prerequisite для будущей записи, без телеметрии в текущем этапе.

MVP read-only, отдельный раздел «Диагностика маршрутов» RU/EN. 1) Ручной ввод одного домена/IP или локального списка ресурсов приложения, нормализация и проверка типов. 2) Проверить четыре категории существующего inventory, точные совпадения, потенциальные parent/subdomain overlaps (не считать доказанным наследованием), Smart/Direct conflicts, отсутствующие/неизвестные туннели, coverage и capacity только при подтвержденных лимитах. 3) Повторно изучить native Query getRoutingRecord/{domain|ip}, точные метод/параметры/семантику; Smart Route Logs /api/inform: установить, является ли чтение destructive/consuming, данные и retention, не включать сбор по умолчанию; только при подтвержденном безопасном контракте, явном запуске владельцем и ограниченном окне/объеме. Отдельно native appRelocator/apps и appsData, ACL/встроенные правила; не придумывать precedence. 4) Разделить факт локальной конфигурации, ответ native Query, наблюдаемые записи журнала и фактический сетевой маршрут (последний не утверждать без корреляции). Отсутствие записи не доказательство direct; неизвестные/недоступные не ноль. 5) Предложить scoped Merge Preview, показать конкретные additions/changes/conflicts, не применять автоматически; не менять глобальный DPN и не использовать Exact всей категории для пакета. 6) Переиспользовать локальные инструменты #18/PR #20 после review, сопоставление Smart vs Full vs App по явно собранным metadata, Gemini лишь пример кейса, без хардкода и универсальных обещаний. Не запускать сканирование внешних ресурсов или перехват TLS, не собирать чужой трафик, не публиковать реальные домены/логи/IP/deviceId. Запросить реальные read-only API fixtures у владельца если отсутствуют; synthetic tests не hardware evidence. 7) Существующие admin/security/TLS/RSA/DNS, entity IDs, backup/CSV сохраняются. VERIFIED_FIRMWARES пустой, никакой записи в AtomOS, no auto merge/release. Full CI обеих HA версий, тесты конфликтов/unknown/stale/privacy/limits/async UI; отдельный PR, спецификация, отчет, обновление ROADMAP: Inspector и управление правилами выше hardware dashboard. Не блокировать read-only Inspector на identity #22. Будущий Apply — отдельная задача после identity и реального подтверждения контрактов add/delete/import/restore, с проверенной резервной копией и recovery.

## Implementation boundary

Read-only inventory Inspector is independent of identity #22. Native Query fixtures requested; no runtime Query until response contract verified. /api/inform consumption and retention unresolved: no calls or log collection. No actual traffic claims, hardware mutations or external resource requests.
