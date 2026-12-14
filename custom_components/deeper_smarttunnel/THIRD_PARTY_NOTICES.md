# Third-party research and notices

Original integration code is MIT, copyright Thorttle88 (LICENSE).

- [eneasz / ha-deeper-connect](https://github.com/eneasz/ha-deeper-connect), MIT, copyright 2026 eneasz: additional RSA-OAEP/SHA-1 and AtomOS API research. The notice below is retained conservatively for the corroborating encryption recipe; its HTTP client, disabled TLS verification and mutation methods are not used.
- [lReDragol / Deeper Tools v4.1](https://greasyfork.org/ru/scripts/527972-deeper-tools/code), MIT: domain-management/pagination research. No userscript source is bundled.
- The AtomOS login public key supplied by the maintainer is public protocol material extracted from the device's auth.BlFP3fCu.js, not a private key or user credential. Its availability does not authenticate the device or replace TLS.

## eneasz / ha-deeper-connect — MIT

Copyright (c) 2026 eneasz

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## lReDragol / deeper-router-api-research — MIT research

The API inventory adapts factual catalog research from
https://github.com/lReDragol/deeper-router-api-research. Vendor frontend assets
are excluded from the upstream MIT grant and are not redistributed here.

MIT License

Copyright (c) 2026 lReDragol

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

For clarity, this license applies to the original code and documentation in
this repository. It does not grant rights to third-party or vendor-supplied
frontend assets, bundles, or other materials preserved for research purposes,
including the downloaded router web assets under `raw_router/assets_full/` and
the bundled frontend files under `raw_router/index.*`, which remain subject to
their original terms and applicable law.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## flag-icons 7.5.0

ISO country SVG flags only, copied from https://github.com/lipis/flag-icons / npm flag-icons@7.5.0. MIT, copyright (c) 2013 Panayiotis Lipiridis. Full license: custom_components/deeper_smarttunnel/frontend/flags/LICENSE. Country labels use the browser Intl.DisplayNames API; no external geography/favicon service.

## Local country display names

RU/EN ISO country display labels are generated offline from Node ICU/CLDR data
(Unicode data, Unicode License v3; https://www.unicode.org/license.txt).
The full notice is bundled at frontend/COUNTRY_NAMES_LICENSE in the integration.
Only country labels are included; no vendor application catalog/assets reused.
