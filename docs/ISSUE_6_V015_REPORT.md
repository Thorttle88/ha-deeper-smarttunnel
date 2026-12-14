# Issue #6 / v0.1.5-alpha implementation report

Task source: comment 7695687794, exact revision/hash in specifications/v0.1.5-alpha.md.
Base: main after merged #17 (6d39dd3) and #19 (498815a). The #16 roadmap record and
approved #19 direction were both preserved. This new PR must not merge automatically.
Gemini #18 and its research PR are untouched. Version: 0.1.5-alpha, unreleased.

## Conflict reconciliation

Converged duplicate panel imports/actions/error handlers, schema parameters,
metadata additions, reinitialization UI methods and EN/RU keys onto one path.
Preserved stronger protections from both contributions: release-policy firmware
gate, per-entry consent, durable read-verified intent, complete verified backup,
nonce/user/target fencing, shared read lock, POST bound, no retry, crash/unknown
reconciliation, protected targets, actual post-read checks and native UI context
invalidation. The frontend build now rejects duplicate class methods. Existing
sensor/service/CSV/backup/config/TLS/DNS/auth contracts remain; no old test removed.

## Implementation / regressions

| Concern | Files | Evidence |
| --- | --- | --- |
| One fixed transport / no auth retry | api.py | strict success/reason and conflicting-envelope cases; POST 401 no login/repeat |
| Durable executor/default-off | reinitialize.py, coordinator.py, __init__.py | real HA Store journal/restart/corruption, intent before POST, storage failures/cancellation drain, timeout, cooldown/restart, nonce/target/user, membership/protected target, read-lock concurrency |
| Actual readback / unknown | reinitialize.py | unavailable/missing target metrics remain unknown; reauth on read failure; reconciliation requires fresh target data; acknowledged/rejected independent of same IP |
| Admin-only isolated API | panel.py, diagnostics.py | five WS actions reject nonadmin, foreign entry; release gate rejects enabling; one confirmed POST/replay rejection; safe state has no IP/nonce/secrets; existing 3 services unchanged |
| Real frontend | panel.js/locales.js, demo fixture, reinitialize.spec.js | locked RU/EN, explicit checkbox, same dialog over polling, device/reconnect invalidation, acknowledged/rejected/unknown with one synthetic POST and explicit unknown review |
| Packaging/version | manifest, CI artifact, distribution/build scripts | full runtime inventory/hash, duplicate-method guard, previous tests retained |

First real operation protocol, backup-history/rollback verification and limitations:
[TUNNEL_REINITIALIZATION.md](TUNNEL_REINITIALIZATION.md). Firmware allowlist is empty;
no hardware enabling or writes performed. All mutation fixtures are synthetic and
excluded from distribution; policy cannot be bypassed by a panel flag.

Local backend full baseline integration runs initially passed 467/471 tests before
additional strict-envelope/reconciliation cases. Final exact-head totals and full
CI links are recorded in the PR. Browser validation uses native HA with synthetic
data, never an owner device. Native Windows Edge/hardware acceptance is not claimed.


Manual review of actual synthetic screenshots found a historical coordinator
exception being displayed as a current AtomOS error after successful recovery.
Panel metadata now exposes last_error only while the last update failed; a real
WS regression verifies failure → successful readback clears that banner without
changing the operation's own unknown/acknowledged/rejected state.


## Review 7704393961 follow-up

- reinitialize.py: all protected fields must be explicit valid fresh members in
  Smart/Full/Disabled; no firmware-specific unset encoding has been verified.
  Confirmation/readback require explicit country and current typed metrics.
- Journal loading rejects pending/reconciled/post_read contradictions and reviewed
  unknown without readback; preserves corrupt original and disables opt-in.
- test_reinitialize_review.py adds 91 synthetic cases: raw absent fields in three
  modes × prepare/execute, malformed/unset/absent member identities, country/metric
  gaps, explicit zero, eight corrupt state combinations and six valid restart forms.
  137 targeted tests including all previous executor/WS cases passed locally.
- Existing restart fixture now models a real pending intent with post_read=false;
  the impossible pending/post_read=true combination is separately a corruption test.
- TUNNEL_REINITIALIZATION.md precisely scopes locks/journal/cooldown to config
  entry, documents URL alias/multiple-instance risk and the additional identity
  proof/serialization gate before future enabling. No physical-wide lock claimed.

No frontend/business schema/version change, hardware enabling or operation. Gemini
untouched. Final exact-head full CI results/links are recorded in the PR follow-up.
