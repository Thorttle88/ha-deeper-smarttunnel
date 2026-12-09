# PR #5 mandatory review fixes — 0.1.3-alpha

Review baseline: `33f623435db4156030753824af361f93f67083fa`.
Same branch `feature/management-panel`, same PR #5 and manifest version.
No AtomOS write, restore, merge, release or tag is part of this correction.

| Review item | Implementation | Regression evidence |
| --- | --- | --- |
| P1 corrupt legacy v1/v2 | `backup.py`, `history.py`: preflight raw storage without HA's corrupt-file rename, corrupt history markers, separate payload/index/storage failures; fresh saves remain possible | `test_corrupt_legacy_does_not_block_new_backup` (v1/v2 × invalid JSON/checksum), original migration and failed-write tests |
| P1 protect last verified full copy | `prune_history`: physical file proof and fresh decode/checksums; skip corrupt newest full and protect preceding good full; stop on missing/unprovable/read failure | `test_retention_revalidates_corrupt_newest_full`, `test_missing_payload_visible_and_retention_stops`, `test_read_failure_stops_retention_without_deleting_anything` |
| P1 reconciliation | Independent verified journal and index; exact per-entry scanning, orphan recovery, durable all-source tombstones, replay interrupted unlink; both authorities lost fail closed | `test_orphan_after_payload_write_is_reconciled_after_restart`, `test_index_rebuilt_from_independent_journal`, `test_committed_journal_recovers_interrupted_index_write`, `test_delete_intent_survives_failure_and_corrupt_index`, `test_corrupt_journal_rebuilt_from_valid_index_without_resurrection`, `test_both_registries_corrupt_fail_closed_without_resurrection`, namespace isolation and original cancellation/reload tests |
| P1 frontend automatic cache updates | One self-rescheduling 15 s timer, HA WS lifecycle listeners, coordinator metadata, no frontend-triggered AtomOS refresh; filters/page/CSV/dialogs preserved | Playwright “Coordinator cache changes propagate automatically…” uses a real coordinator update and asserts unchanged AtomOS request count; HA transport test closes/reconnects a real WS |
| P1 asynchronous context races | Every dependent WS response/error checks entry/category/mode/CSV, view/filter/page/settings/compare context, lifecycle epoch and per-action request ID; separate file sequence | Playwright delayed Preview, identical-input request ordering, mode/device/disconnect cases, delayed file/drop and comparison/filter-download tests |
| P2 stale distinctions | Last successful snapshot, HA transport and AtomOS/category states separated; an AtomOS failure clears only after a newer successful coordinator snapshot, not an old cache reply | Playwright “HA transport failure…”, “AtomOS read failure stays stale…”, backend partial/unavailable tests |
| P2 CPU/event loop | Heavy encode/decode/fingerprint/JSON/legacy hashing/filtered export offloaded; filesystem helpers in executor; signature-bound metadata cache; Overview count-only request never decodes all registered snapshots | `test_heavy_backup_work_and_file_helpers_run_in_executor`, `test_warm_metadata_does_not_decode_all_payloads_and_detects_damage`, `test_overview_summary_never_decodes_all_history_or_trusts_complete`; `scripts/benchmark_history.py` in both backend CI jobs |
| P2 retention semantics | Saving settings does not delete files; cleanup waits for next successful verified backup, explicitly explained in EN/RU UI/docs | `test_no_first_snapshot_duplication_and_retention_is_deferred`, existing settings browser workflow |
| First compatibility-copy duplication | New history ID equals operation ID; migration recognizes indexed/deleted compatibility operations; old originals/entries are not retroactively removed | `test_no_first_snapshot_duplication_and_retention_is_deferred`, `test_deleted_first_compatibility_snapshot_never_reappears` |
| Panel failure isolation | Native services register independently; global static/panel setup and per-entry registration errors preserve all five sensors and actions | `test_panel_failure_preserves_sensors_and_actions` (setup/registration), existing multi-entry/unload/ownership tests |

## Original frontend specification audit

- Native single admin panel, local bundled resources, multi-device lifecycle and
  ownership/unload behavior retained. No placeholders for future device mutations.
- Overview, all four category-specific tables, tunnel inventory/statistics,
  CSV/JSON/file/drop/paste/copy, Merge/Exact reports, backup history/content/download/
  comparison/confirmed local deletion, settings and safe diagnostics remain.
- Correct category columns, dynamic tunnel filters, search/sort/pagination, counts,
  unknown-versus-empty, explicit stale/error states and manifest/firmware versions
  remain. Cached Overview integrity is explicitly unknown until History is opened.
- HA themes, RU/EN, mobile layout, keyboard labels, XSS-safe text nodes and no CDN,
  runtime Node, manual Lovelace resource or direct AtomOS frontend request retained.
- Existing eight browser workflows were retained and extended with ten reliability
  workflows. Existing Python scenarios were retained; history/migration tests now
  use real private Store files. Two migration tests explicitly seed genuine legacy
  files instead of expecting the first-new-copy duplication; the unknown-secret
  index test now asserts safe reconstruction without reflecting the secret.
- New review tests exercise software/synthetic data only. Hardware acceptance,
  nonempty Direct/native formats/CIDR/precedence/firmware boundaries/session expiry
  remain unconfirmed, as in the original specification.

## Failure model and operational limits

See [Backup history recovery](BACKUP_HISTORY_RECOVERY.md) and the amended
[hardware plan](HARDWARE_ACCEPTANCE_0.1.3.md). If both registry authorities are lost,
files are preserved but automatic recovery deliberately refuses to guess deletion
history. Cold detailed history validates all uncached payloads and can take seconds
for large archives; subsequent opens reuse stat-validated summaries. Overview uses
only the lightweight indexed count. Timing/heartbeat results depend on CPU/I/O
contention and are measurements, not a guaranteed latency bound.

## Local validation of the corrected implementation

- HA 2026.10.4: **381 passed**; HA 2026.12.0: **385 passed**, 86 warnings retained.
- Relative to the reviewed commit: **24 added backend cases**; all previous scenarios retained.
- **18 Playwright workflows passed** on real HA/frontend with 10000 synthetic records; 10 new reliability workflows supplement the original eight. A focused real WS close/reconnect check also passed. Full CI exercises all 18 on both HA versions and both inventory sizes.
- Ruff/format (43 Python files), Prettier/build, distribution hashes and git diff --check passed.

Final isolated development-host benchmark (HA 2026.12.0; seconds):

| Routes per snapshot | Copies | Overview | Cold detailed history | Warm detailed history | Maximum 10 ms heartbeat lag |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1053 | 20 | 0.0042 | 0.2626 | 0.0032 | 0.0053 |
| 1053 | 200 | 0.0119 | 2.7304 | 0.0176 | 0.0693 |
| 10000 | 20 | 0.0265 | 2.5785 | 0.0038 | 0.0659 |
| 10000 | 200 | 0.0396 | 24.7941 | 0.0161 | 0.0715 |

These are measured development-host results, not guarantees. A preliminary run
concurrent with Chromium/pytest reached 0.62 s maximum scheduler lag; the final
isolated run above avoids that contention. Both CI Python jobs also publish the
full benchmark JSONL, rather than hiding variable timing or asserting fragile
wall-clock thresholds. Executor thread assertions separately guard against moving
heavy computations or file helpers back into the HA event loop.
