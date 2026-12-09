// Explicit, offline regeneration; never run implicitly in builds or at runtime.
// Names supplied by Node's ICU/CLDR data, Unicode License v3 (see runtime notice).
import { translations } from "../custom_components/deeper_smarttunnel/frontend/locales.js";
import { readFileSync, writeFileSync } from "node:fs";
import { format } from "prettier";
const root = "custom_components/deeper_smarttunnel/frontend";
const { codes } = JSON.parse(readFileSync(`${root}/flags/index.json`, "utf8"));
for (const lang of ["en", "ru"]) {
  const names = new Intl.DisplayNames([lang], { type: "region" });
  if (names.resolvedOptions().locale !== lang)
    throw Error(`Missing ICU locale ${lang}`);
  translations[lang].country_names = Object.fromEntries(
    [...codes].sort().map((code) => [code, names.of(code)]),
  );
}
writeFileSync(
  `${root}/locales.js`,
  await format(`export const translations = ${JSON.stringify(translations)};`, {
    parser: "babel",
  }),
);
console.log(
  `Generated 249 ISO country labels per language: Node ${process.versions.node}, ICU ${process.versions.icu}, Unicode ${process.versions.unicode}`,
);
