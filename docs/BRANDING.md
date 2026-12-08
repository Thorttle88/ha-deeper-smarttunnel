# Branding verification (2026-12-08)

The repository's original square icon is shipped at
`custom_components/deeper_smarttunnel/brand/icon.png` (256×256 PNG).
A separate square logo is not needed: official HA/Brands rules fall back from
logo to icon. README images use an explicit 96×96 display size.

## What was actually verified

- [HA brand-image requirements](https://contributors.home-assistant.io/core/integrations/brands/): custom integration images ship locally since HA 2026.3; authenticated native image endpoints serve them. The 2026.12 Marketplace API also checks installed custom integration files first.
- Tests call the real native image-serving views (integration view on both test baselines and Marketplace view on HA 2026.12) for icon, logo, dark icon and high-resolution fallback. They assert HTTP 200, image/png and the exact local bytes, and fail if a CDN fetch is attempted. This proves backend image serving, not an end-to-end rendering claim for an owner's HACS installation.
- [HACS integration requirements](https://www.hacs.xyz/docs/publish/integration/) validate a bundled brand icon, but passing validation does not prove that every HACS frontend version displays it.
- The inspected [HACS dashboard](https://github.com/hacs/frontend/blob/main/src/dashboards/hacs-dashboard.ts) imports `brandsUrl` from its pinned HA frontend submodule. At the inspected submodule commit `3ffbd435e0e5cf23872057187f3da53bb62441a2`, [brands-url.ts](https://github.com/home-assistant/frontend/blob/3ffbd435e0e5cf23872057187f3da53bb62441a2/src/util/brands-url.ts) builds `https://brands.home-assistant.io/_/<domain>/icon.png`. That legacy card bypasses the bundled image entirely.
- A HEAD request to the direct, non-placeholder CDN path for this domain returned **404**. A successful response from the `/_/` fallback path alone would merely prove that a placeholder exists.
- Current [HA frontend brands utilities](https://github.com/home-assistant/frontend/blob/master/src/util/brands-url.ts) use authenticated local APIs. The [Brands repository](https://github.com/home-assistant/brands#marketplace-icons) describes a distinct `/marketplace/<domain>/...` path that indexes integrations' shipped images. That does not automatically repair the legacy HACS CDN path, and a custom repository is not automatically Marketplace catalog membership.

## Legacy HACS card remediation and status

A reviewable patch was prepared adding only the existing project-owned icon at
`custom_integrations/deeper_smarttunnel/icon.png` in Home Assistant Brands. The
owner explicitly authorized a separate **draft PR** for this asset on 2026-12-08.
The GitHub credential rejected the necessary fork request with HTTP 403
`Resource not accessible by integration`. No external fork, asset upload or PR
was created. This is a GitHub access limitation, not a local icon/test failure.

The generated patch is delivered separately in the task report. To apply it in
an authorized fork of home-assistant/brands:

```sh
git switch -c add-deeper-smarttunnel-icon
git apply /path/to/deeper-smarttunnel-brand.patch
git add custom_integrations/deeper_smarttunnel/icon.png
git commit -m "Add Deeper SmartTunnel Manager icon"
```

Open a draft PR against the Brands default branch, linking this project and
stating that the image is original project artwork, not official HA/Deeper
branding. Maintainer acceptance and CDN propagation are external prerequisites;
we do not claim the legacy HACS card is already fixed. Brands documents browser
caching up to seven days and CDN caching up to one day. After an accepted change,
check the direct CDN URL for a real image, then refresh HACS/browser caches.

The native HA 2026.12 Marketplace image endpoint is already tested locally.
Check the actual installed HACS/frontend version and requested image URL in its
browser network tools before treating a legacy frontend/CDN issue as an
integration transport problem. Never share brand access tokens or full HARs.
