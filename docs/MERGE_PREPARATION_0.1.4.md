# Merge preparation and version 0.1.4-alpha

Status: version-only PR #15 is open for review; the four prior merges are completed
as recorded below. **No permission to merge this version PR**. Owner source:
[Issue #14](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/14),
[exact specification](specifications/v0.1.4-alpha-preparation.md).
No auto-merge, main push, release, tag or AtomOS write is authorized now.

## Execution status — 2026-12-09

The owner explicitly authorized merging #10 → #11 → #12 → #13; see
[recorded confirmation](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/14#issuecomment-7546676010).
All four were merged in order with successful current-head CI:

| PR | Merge commit |
| --- | --- |
| #10 | 969e6761f4ffbb8858e40743d12f6a1ec354ef13 |
| #11 | 84fe17bed0282d85d83bb15d70ee10c6f35984ad |
| #12 | 14d8b0860368d63f1f7b875874fd3cbf1452e773 |
| #13 | 89cb42722c6dd99a6d34f2f5bf1644487e04467a |

#12 was retargeted to main only after #11, and tested again before merge.
Document conflicts retained both sections using the approved reference.
The resulting main tree is exactly 94146dc (tree hash
1430aefd10b25c28e5cfe1129227c0bdaf1b23d1). The test branch was not merged wholesale.
Version PR #15 is now based on actual main and includes it in its branch history;
its runtime delta remains manifest/version metadata only. The original preparation
procedure below is retained as an audit record, not an instruction to merge these
four PRs again. **#15 remains open for its own review/merge decision**. No release,
tag, hardware operation or automatic merge is authorized by the version task.

## Frozen approved inputs

| PR | Head | Target/order |
| --- | --- | --- |
| #10 | 2fb5d1b7a3a759afa54498a3f24fd27a26f0cd0d | main, first |
| #11 | 59fe654b2846b3e4e0dcff49000013eabf96fa9e | main, second |
| #12 | 5cccc818df9ee79b5bd1cd9b4854de332ef2449e | #11 branch now; main only after #11 merge |
| #13 | b6cd17e0ef6c4cdd28f22e309c5035864fb63524 | main, fourth |

Main baseline: c816b941199829d387b85a07d883fbc5a4a30dde.
Reference union: `test/pr-10-13-compatibility` at
94146dcc6f1d6c363557e684ed22035285c3a7d1.
[Full union CI passed](https://github.com/Thorttle88/ha-deeper-smarttunnel/actions/runs/48266754241):
405/409 Python tests, 25 browser scenarios in each HA × 1053/10000 combination,
Ruff/format/build/distribution, history benchmark, Hassfest and HACS.
The union is a reference, **do not merge the test branch wholesale**.

## Execution after explicit owner confirmation

1. Re-fetch main, all PR heads/comments and check approval/CI. If any frozen head
   or baseline changed, inspect the difference and repeat affected validation.
   Prefer merge commits to retain the approved stacked ancestry; do not silently
   squash/rebase/force-push. Do not enable auto-merge or bypass required checks.
2. Merge #10 only after confirmation and all required checks/branch policy permit.
3. Prepare #11 against the new main in its existing branch, preserving the
   ROADMAP additions of both #10 and #11 exactly as the reference resolution
   `1a302ee` does. Review the resulting diff, run CI, then merge #11 under the
   confirmed scope. Do not replace unrelated/new main changes with an old file.
4. **Only after #11 is actually merged**, retarget #12 to main. Merge the current
   main into the existing #12 branch if required, retaining reviewed changes and
   main documentation; inspect the new PR diff and wait for current-head CI.
   The PR must contain the panel delta, not duplicate backend changes. Merge #12
   only under the confirmed scope and required checks.
5. Prepare #13 against the new main. Preserve both appended sections in
   ROADMAP.md, docs/ATOMOS_API.md, docs/ATOMOS_FEATURE_MATRIX.md and
   docs/UPSTREAM_RESEARCH.md, matching reference resolution `94146dc`.
   Runtime must remain unchanged by #13. Check diff/CI before merge.
6. Compare the resulting four-PR tree against 94146dc. Expected difference is
   none if the frozen inputs/resolutions are unchanged. Any difference requires
   explanation/revalidation. Commit identities alone need not match.
7. Retarget the separate version PR from the reference test branch to main only
   after #13. Its diff must remain restricted to version metadata, expectations
   and current documentation. Recheck CI; version PR needs its own review and
   explicit merge confirmation. Do not publish a release or tag afterwards.

These are future conditional steps. During preparation #12 stays based on #11;
retargeting it early would include unmerged backend changes and obscure review.
Branch protection or a new required approval must never be bypassed.

## Version PR scope and validation

The version branch is based on the verified union to provide a reviewable small
PR before main contains its dependencies. It changes manifest to 0.1.4-alpha,
current README/install/changelog/roadmap and Python/browser version expectations.
Historical specs, reports, screenshots and hardware observations keep their
original 0.1.3 labels. No runtime logic, endpoint, service/CSV/backup schema, entity
identifier, security setting changes. CI validation jobs/matrix remain unchanged; only the
installable ZIP filename/artifact label is updated to 0.1.4-alpha. No new upstream/API
feature iteration is being claimed.

Run the existing full CI matrix unchanged; record actual head/run/results in
Issue #14 and the version PR. Local checks: Ruff and format, pytest in both HA
venvs, npm format/build/tests, distribution and git diff --check. Browser header
and panel API/cache-buster tests must agree with the new manifest version.

## Version-only follow-up and frontend build

The owner reiterated version-only scope and full CI without merge/release:
[Issue #14 amendment](https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/14#issuecomment-7550532844).
PR #15 is reused instead of creating a duplicate version PR. CHANGELOG reflects
the already merged baseline and does not present its features as new code here.

The frontend modules and assets are unchanged from main. `npm run build` verifies
the two self-contained modules and build.json SHA-256 values; a version-only
manifest bump does not require changing module bytes/hashes. Backend supplies the
panel version and versioned module URL; existing Python and real-browser tests
assert 0.1.4-alpha. Current README/install instructions, manifest and CI ZIP/artifact
names are aligned. Historical reports/screenshots keep their original labels.
All CI checks/matrix remain enabled; actual fresh results are recorded in #14/#15.

## Install, rollback and hardware gate

Until merge, use the complete version-PR GitHub Actions runtime ZIP or its
custom_components/deeper_smarttunnel directory. Preserve configuration, five
sensor registries and backup v1/v2/history, replace the integration directory,
restart HA and hard-refresh browser cache. No reconfiguration is required.
Rollback: restore the previous complete integration directory/archive, restart
HA and refresh cache. Do not delete HA storage or existing entries.

Installation is optional owner testing, not evidence of hardware validation.
Reuse HARDWARE_ACCEPTANCE_0.1.3.md for unchanged functions, plus confirm version
0.1.4-alpha in panel/API and unchanged credentials/TLS/IDs/history. Operational
fields, nonempty Direct cases, session expiry and firmware boundaries retain
previous limitations. Resource packs are documentation only. No Apply,
reinitialize, DNS collector, DPN controls or configuration restore is introduced.
