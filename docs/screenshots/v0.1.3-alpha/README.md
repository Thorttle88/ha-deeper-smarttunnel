# Visual acceptance captures

Actual Chromium screenshots of the custom panel inside **real HA Core 2026.12.0**,
using an isolated temporary HA configuration and synthetic AtomOS transport.
These are browser-rendered components, not mockups and not hardware evidence.
Synthetic `.example` domains, documentation IPs and four synthetic tunnel codes
are deliberately different from a production export. 10000 is a frontend test
size, not an AtomOS capacity claim. The script/test sources are reproducible via
DEVELOPMENT.md. No session tokens, cookies or real configuration are shown.

| Capture | State |
| --- | --- |
| [01](01-overview-light.png) | Overview, actual counters/distribution, light theme |
| [02](02-smart-domain-10000.png) | Paginated large Smart Domain table |
| [03](03-direct-domain.png) | Nonempty synthetic Direct Domain |
| [04](04-smart-ip.png) | Smart IP |
| [05](05-direct-ip-empty.png) | Successfully empty Direct IP |
| [06](06-tunnels.png) | Dynamic tunnel inventory/distribution |
| [07](07-preview-merge.png) | Merge preview |
| [08](08-preview-exact.png) | Exact preview with deletion warning |
| [09](09-csv-validation.png) | CSV field/line validation error |
| [10](10-backup-history.png) | Verified backup history |
| [11](11-backup-compare.png) | Snapshot comparison |
| [12](12-dark-english.png) | Native dark theme / English |
| [13](13-mobile.png) | Mobile viewport |
| [14](14-unavailable-cached.png) | Explicit stale/unavailable state with retained counts |
| [15](15-category-unavailable.png) | Unavailable category, not an invented empty list |
| [16](16-settings.png) | Local retention, native settings and category diagnostics |

The stale/device-unavailable and category-unavailable captures are explicit synthetic presentation states; backend behavior for
failed refresh/partial snapshots is covered separately by authenticated WS tests.
No production device was contacted to obtain these screenshots.

PR #5 review refresh: history/compare captures show the first new backup only once; settings explicitly explain deferred retention. Captures remain synthetic real-browser HA output.
