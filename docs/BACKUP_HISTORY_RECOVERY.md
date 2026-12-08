# Backup history failure model — 0.1.3-alpha

All operations remain local to HA. No restore or AtomOS mutation is implemented.
The per-device BackupManager lock and cancellation drain cover migration, payload,
registry commits, reconciliation and retention. Reload waits for ownership to drain.

## Storage and ordering

Existing `backup` (v1) and `backup_v2` (v2) originals are never overwritten or
renamed, including invalid JSON. History retains the existing HA Store payload
format and index filename. An independent private `history.journal` has the same
validated item registry plus durable `deleted` IDs. Registry format stays 1;
additional private journal does not change downloaded v1/v2 payloads or HA actions.

Create: verify empty authorities if needed → write/read-back payload → write/verify
journal → write/verify index → verify retention candidate content → commit deletion
intent in journal → index → unlink exact payload filenames. Write/verification
failure surfaces an error; a payload left behind is not falsely reported saved.

Delete: commit tombstone and remaining registry to journal before removing the
index reference or file. Tombstones cover **all** sources, including compatibility
operation IDs, and survive restart. Pruning uses the same ordering. Original legacy
files are outside this unlink namespace. Migration honors digest and operation-ID
tombstones and is idempotent. A fresh compatibility v2 with an already indexed
operation ID is the same copy, not a second unknown-date migration.

## Reconciliation

The journal is authoritative when present; the index also contributes deletion
intent. If either registry is damaged/missing and the other is valid, rebuild from
the valid authority. Discover only exact `deeper_smarttunnel.<entry>.history.<32 hex>`
payload files. Recover an unindexed payload as `recovered`, validate it and leave
unknown creation time unknown. Missing referenced payloads remain `missing`, corrupt
ones `corrupt`; neither can be downloaded/compared as valid. Pending, durably recorded
deletions may finish unlinking. Other orphan files are never blindly deleted.

If **both authorities** are corrupt/lost with existing payloads, automatic recovery
fails closed: it cannot prove which files were intentionally deleted. Files remain
for administrator investigation; no guessed resurrection or retention occurs.
Unknown metadata fields are rejected and reconstructed from the other verified
registry, never reflected to frontend. Payload/registry corruption and filesystem
errors have distinct safe codes; I/O/write errors are not swallowed.

Invalid raw legacy JSON is detected before calling HA Store loading, preventing
HA's normal corrupt-file rename. Its unchanged original remains in place and a
non-exportable corrupt marker appears in history. Bad checksums are similarly
visible but do not prevent a new good snapshot. A corrupt history payload is never
used as an empty configuration or as evidence protecting a different full backup.

## Retention, metadata and CPU work

Default 20, configurable 2–200 regular snapshots. Legacy originals/migrated copies
remain protected from automatic pruning. Changing the setting **only saves the
limit**; pruning waits for the next successfully persisted and verified backup.
There is no immediate deletion on the settings screen.

Before pruning, read and decode candidates newest-first, without trusting the
index's complete flag or metadata cache. Protect the latest actually valid full
snapshot. If the newest full copy is corrupt, protect the preceding valid full
copy. Missing files, read failures, or no provably valid full copy amid uncertain
content stop automatic pruning. A complete snapshot covers the four routing lists,
not all AtomOS settings and not an atomic device transaction.

List metadata is cached per entry/ID with inode/mtime_ns/ctime_ns/size. A scan checks
these signatures; unchanged files reuse verified summaries, changed files are
revalidated. Before retention integrity is always rechecked, regardless of cache.
No full private payloads are retained in the metadata cache. This is a trusted local
filesystem change detector, not protection against an attacker controlling HA disk.
Encode/decode/checksums/JSON, legacy hashing and filtered export run in HA executors;
filesystem scans/reads use executors or native asynchronous HA Store operations.

Run `python scripts/benchmark_history.py` in the selected HA environment. It measures
Overview and cold/warm detailed listing for 20/200 logical snapshots of 1053/10000 synthetic routes with
an independent 10 ms event-loop heartbeat. Identical synthetic payloads use hardlinks
to avoid duplicating test disk bytes; every cold logical entry is decoded. Results
are development-host measurements, not hardware/AtomOS limits or latency guarantees.

Overview has a separate lightweight count request (`backups`, `summary:true`),
which explicitly does not claim verified completeness. It never decodes all
registered payloads merely to show their count. Detailed History verifies cold
metadata on first open, then reuses signature-matched summaries. A very large
cold detailed history can take seconds while its work remains in executors.
