# PR #24 / #25 compatibility preparation

Test branch only, **not a merge into main or permission to merge PRs**.
Parents: Inspector `7831a32a8401626786c27666cca903836c24196f` and identity
`0ab362530d01a280d4dc5188f57b29c10016ef9a`, both based on main `7be391d`.
Owner priority remains Inspector first; branches/PRs stay separate.

Overlapping appended documentation (CHANGELOG, DEVELOPMENT, README/RU, ROADMAP,
API, feature matrix, upstream audit) retains **both** task sections. Locales retain
both Inspector and identity keys in EN/RU, including both error groups.
`check_distribution.py` requires both `inspector.py` and `identity.py`.
Frontend `build.json` is regenerated using the combined module sources, never
chosen from one parent or merged as JSON text. Panel component and WS handler
merge independently: Inspector actions plus identity status, no endpoint proxy,
no monitor or changed service/entity/CSV/backup semantics. Version 0.1.6-alpha
from #25 retained. Firmware allowlist stays empty; controller gate remains closed.

This branch records the reviewed union resolution. It does not retarget/merge
#24/#25 or publish a tag/release. After owner merges one PR, update the other's
base using the preserved resolutions, regenerate frontend hashes and rerun CI.
Do not overwrite an entire file with one parent's version. If either head changes,
these exact-parent results must be rechecked. Final test/CI links are recorded in
both PR Conversations; the test branch receives the unchanged full workflow.
