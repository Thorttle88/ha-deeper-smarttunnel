# Management panel presentation (Issue #7)

The panel remains read-only. This iteration changes presentation, not CSV,
Preview, backup formats, coordinator polling, services or AtomOS requests.
It builds on the separate operational observations in PR #11.

## Layout and accessibility

Compact header and navigation use HA theme variables, original inline SVG icons,
text labels, visible keyboard focus and status text in addition to colour.
Smart and Direct categories have distinct accents and equal navigation.
Overview has counters and sortable distribution bars; rule shares never imply
node health. Operational observations are a compact separate group.
Tables have sticky headers, alternating/hover rows, controlled column widths,
local horizontal scrolling and labelled, titled actions. Page-wide overflow is
forbidden by the visual browser test, including mobile import.
Import has three stages: load CSV, calculate Preview, download/copy. There is
no Apply. Backup sizes use localized binary units, dates use the selected
locale and unknown dates remain unknown. Settings show refresh minutes.

## Local assets and privacy

Country labels use Intl.DisplayNames only for the 249 ISO country codes in
flag-icons 7.5.0. Unknown codes remain literal text, without a flag or invented
geography. The 249 SVG assets are bundled locally (approximately 1.64 MB),
MIT © Panayiotis Lipiridis; see frontend/flags/LICENSE and THIRD_PARTY_NOTICES.
Only visible flags are lazily requested from Home Assistant. Distribution
validation checks the exact asset set, license and unsafe SVG references.
Icons are original inline SVGs. Domain monograms are text, never favicons.
No domain lookup, automatic website request, CDN, third-party icon service or
backend proxy is added. A curated, licensed pack icon may be designed later;
a domain-derived remote icon cache is deliberately unnecessary here.

## Reproducible visual acceptance

Run `CI=true CHROMIUM_PATH=/usr/bin/chromium npm test` with the development
Python environment documented in DEVELOPMENT.md. `visual.spec.js` exercises
all six sections in Russian/light desktop and mobile, English/dark wide desktop
and tablet, against native HA and synthetic data. CI repeats with both supported
HA versions and 1053/10000 records. Screenshots are actual DOM rendering,
not mockups; see [gallery](screenshots/issue-7/README.md).
The before capture exposed mobile import overflow; the permanent after test
asserts no page-wide overflow. Browser tests also preserve CSV/filter state,
context/race guards, downloads and backup workflows.

Owner hardware, alternative browsers, OS font rendering and custom themes
remain acceptance items. ISO correspondence is not an assertion of tunnel
availability or website location.

## PR #12 review correction

Distribution requires both Smart category inventories and counts to calculate a
combined share. If either is unavailable, its count is Unknown, a partial notice
is shown and combined percentages/bars are suppressed (not renormalized against
only known rules). Empty combined inventory also has no claimed percentage.
Complete shares include an explicit percent label. Local flag/country name is
shown only from validated country metadata, never inferred from a tunnel code.
Tunnel/distribution links use the same navigation helper as the sidebar: reset
search/region/country/page, select the requested category/tunnel, invalidate
Preview/comparison and ignore old in-flight contexts. CSV remains intact.
