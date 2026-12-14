import { translations } from "../custom_components/deeper_smarttunnel/frontend/locales.js";
import { format } from "prettier";
import { readFileSync, readdirSync, writeFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
const root = "custom_components/deeper_smarttunnel/frontend";
const files = readdirSync(root)
  .filter((name) => name.endsWith(".js"))
  .sort();
for (const language of ["en", "ru"]) {
  const codes = JSON.parse(
    readFileSync(`${root}/flags/index.json`, "utf8"),
  ).codes;
  if (
    codes.some(
      (code) =>
        typeof translations[language].country_names?.[code] !== "string",
    )
  )
    throw Error(`Missing country label ${language}`);

  const native = JSON.parse(
    readFileSync(
      `custom_components/deeper_smarttunnel/translations/${language}.json`,
      "utf8",
    ),
  );
  for (const [code, data] of Object.entries(native.exceptions))
    translations[language].errors[code] = data.message;
}
writeFileSync(
  `${root}/locales.js`,
  await format(`export const translations = ${JSON.stringify(translations)};`, {
    parser: "babel",
  }),
);
const countryNames = Object.fromEntries(
  ["en", "ru"].map((lang) => [lang, translations[lang].country_names]),
);
writeFileSync(
  `${root}/country_names.json`,
  JSON.stringify(countryNames, null, 2) + "\n",
);
const resources = {
  "country_names.json": createHash("sha256")
    .update(readFileSync(`${root}/country_names.json`))
    .digest("hex"),
};
const hashes = {};
for (const name of files) {
  execFileSync(process.execPath, ["--check", `${root}/${name}`]);
  const source = readFileSync(`${root}/${name}`, "utf8");
  const methods = [...source.matchAll(/^  (?:async )?(\w+)\(/gm)].map(
    (m) => m[1],
  );
  if (new Set(methods).size !== methods.length)
    throw Error(`Duplicate class method in ${name}`);
  for (const [, dependency] of source.matchAll(/from ['"](.+?)['"]/g)) {
    if (
      !dependency.startsWith("./") ||
      !existsSync(`${root}/${dependency.slice(2)}`)
    )
      throw Error(`Nonlocal/missing module: ${dependency}`);
  }
  hashes[name] = createHash("sha256").update(source).digest("hex");
}
writeFileSync(
  `${root}/build.json`,
  JSON.stringify({ format: 1, modules: hashes, resources }, null, 2) + "\n",
);
console.log(
  `Frontend build verified: ${files.length} self-contained ES modules, no CDN or runtime Node dependency`,
);
