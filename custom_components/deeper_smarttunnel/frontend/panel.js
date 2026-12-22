import { listen, liveNode, patchChildren, patchNode } from "./ui.js";
import { translations } from "./locales.js";

const categories = ["smart_domain", "direct_domain", "smart_ip", "direct_ip"];
const views = [
  "overview",
  "routing",
  "tunnels",
  "import",
  "inspector",
  "backups",
  "settings",
];
const formats = {
  smart_domain: "example.com,EUN,LV,LV",
  direct_domain: "example.com",
  smart_ip: "192.0.2.10,LV",
  direct_ip: "192.0.2.10",
};
const css = `td.actions{max-width:none;min-width:310px;white-space:normal;overflow:visible}td.actions>button{margin:3px}
:host{display:block;color:var(--primary-text-color,#202124);background:var(--primary-background-color,#f6f7f9);font:14px var(--paper-font-body1_-_font-family,Roboto,Arial,sans-serif);min-height:100vh;--accent:var(--primary-color,#03a9f4)}*{box-sizing:border-box}button,input,select,textarea{font:inherit;color:inherit}button,select,input{min-height:36px;border:1px solid var(--divider-color,#d7dce1);background:var(--card-background-color,#fff);border-radius:8px;padding:7px 10px}button{cursor:pointer}button:hover{border-color:var(--accent)}button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}button:disabled{opacity:.5;cursor:wait}.primary{background:var(--accent);color:var(--text-primary-color,#fff);border-color:var(--accent)}header{display:flex;align-items:center;gap:12px;padding:10px 20px;background:var(--app-header-background-color,var(--card-background-color,#fff));border-bottom:1px solid var(--divider-color,#ddd);flex-wrap:wrap}header img{width:36px;height:36px}h1{font-size:18px;margin:0}h2{font-size:20px;margin:0 0 16px}h3{font-size:15px;margin:8px 0}p{line-height:1.55}.muted{color:var(--secondary-text-color,#626b73);font-size:12px}.spacer{flex:1}.status{border:1px solid var(--divider-color,#ddd);border-radius:20px;padding:5px 10px;font-size:12px}.layout{display:grid;grid-template-columns:190px minmax(0,1fr)}nav{display:flex;flex-direction:column;gap:6px;padding:20px 10px}nav button{text-align:start;border-color:transparent;background:transparent}nav button[aria-current=page]{background:var(--secondary-background-color,#e8eef5);color:var(--accent);font-weight:600}main{padding:20px;min-width:0;max-width:100%}.toolbar,.tabs,.pager,.counts{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:12px}.tabs button[aria-selected=true]{border-color:var(--accent);color:var(--accent)}.card{padding:16px;border:1px solid var(--divider-color,#ddd);border-radius:12px;background:var(--ha-card-background,var(--card-background-color,#fff));margin-bottom:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.metric{text-align:start;display:flex;flex-direction:column;gap:10px;padding:16px}.metric strong{font-size:28px}.table-wrap{overflow:auto;max-width:100%;border:1px solid var(--divider-color,#ddd);border-radius:10px}table{border-collapse:collapse;width:100%;font-size:13px;background:var(--card-background-color,#fff)}th,td{text-align:start;padding:9px 12px;border-bottom:1px solid var(--divider-color,#eee);white-space:nowrap;max-width:450px;overflow:hidden;text-overflow:ellipsis}th{background:var(--secondary-background-color,#f1f3f5);font-weight:500;position:sticky;top:0}td button{min-height:28px;padding:3px 6px;margin-inline-start:8px}.pager{justify-content:flex-end;margin-top:12px}.error{border-inline-start:4px solid var(--error-color,#db4437);padding:12px;background:var(--card-background-color,#fff);margin-bottom:12px;white-space:pre-wrap}.notice{border-inline-start:3px solid var(--warning-color,#dca930);padding:10px 12px;margin:12px 0;background:var(--card-background-color,#fff)}textarea{display:block;resize:vertical;width:100%;min-height:180px;border:1px solid var(--divider-color,#ddd);border-radius:8px;padding:12px;background:var(--card-background-color,#fff);font-family:monospace}.file{border:1px dashed var(--divider-color,#aaa);padding:14px;border-radius:8px;margin:12px 0}label{display:flex;flex-direction:column;gap:5px;font-size:12px}pre{overflow:auto;max-height:420px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.additions{border-inline-start:3px solid #388e3c}.deletions{border-inline-start:3px solid #d34242}.changes{border-inline-start:3px solid #c99718}a{color:var(--accent)}dialog{color:inherit;background:var(--card-background-color,#fff);border:1px solid var(--divider-color,#ddd);border-radius:12px;max-width:min(95vw,900px);max-height:90vh}dialog::backdrop{background:#0007}.progress{height:3px;background:var(--accent);animation:pulse 1s infinite}@keyframes pulse{50%{opacity:.3}}@media(max-width:760px){header{padding:10px;gap:8px}.layout{display:block}nav{flex-direction:row;flex-wrap:wrap;padding:8px;gap:4px}nav button{font-size:12px;padding:6px 8px}main{padding:12px}.metric strong{font-size:24px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}header .spacer{display:none}.table-wrap{max-width:calc(100vw - 24px)}th,td{padding:8px}.toolbar>label{flex:1;min-width:120px}.toolbar input,.toolbar select{width:100%}}`;

const countryCodes = new Set([
  "AF",
  "AX",
  "AL",
  "DZ",
  "AS",
  "AD",
  "AO",
  "AI",
  "AQ",
  "AG",
  "AR",
  "AM",
  "AW",
  "AU",
  "AT",
  "AZ",
  "BS",
  "BH",
  "BD",
  "BB",
  "BY",
  "BE",
  "BZ",
  "BJ",
  "BM",
  "BT",
  "BO",
  "BQ",
  "BA",
  "BW",
  "BV",
  "BR",
  "IO",
  "BN",
  "BG",
  "BF",
  "BI",
  "CV",
  "KH",
  "CM",
  "CA",
  "KY",
  "CF",
  "TD",
  "CL",
  "CN",
  "CX",
  "CC",
  "CO",
  "KM",
  "CK",
  "CR",
  "HR",
  "CU",
  "CW",
  "CY",
  "CZ",
  "CI",
  "CD",
  "DK",
  "DJ",
  "DM",
  "DO",
  "EC",
  "EG",
  "SV",
  "GQ",
  "ER",
  "EE",
  "SZ",
  "ET",
  "FK",
  "FO",
  "FM",
  "FJ",
  "FI",
  "FR",
  "GF",
  "PF",
  "TF",
  "GA",
  "GM",
  "GE",
  "DE",
  "GH",
  "GI",
  "GR",
  "GL",
  "GD",
  "GP",
  "GU",
  "GT",
  "GG",
  "GN",
  "GW",
  "GY",
  "HT",
  "HM",
  "VA",
  "HN",
  "HK",
  "HU",
  "IS",
  "IN",
  "ID",
  "IR",
  "IQ",
  "IE",
  "IM",
  "IL",
  "IT",
  "JM",
  "JP",
  "JE",
  "JO",
  "KZ",
  "KE",
  "KI",
  "KW",
  "KG",
  "LA",
  "LV",
  "LB",
  "LS",
  "LR",
  "LY",
  "LI",
  "LT",
  "LU",
  "MO",
  "MG",
  "MW",
  "MY",
  "MV",
  "ML",
  "MT",
  "MH",
  "MQ",
  "MR",
  "MU",
  "YT",
  "MX",
  "MD",
  "MC",
  "MN",
  "ME",
  "MS",
  "MA",
  "MZ",
  "MM",
  "NA",
  "NR",
  "NP",
  "NL",
  "NC",
  "NZ",
  "NI",
  "NE",
  "NG",
  "NU",
  "NF",
  "KP",
  "MK",
  "MP",
  "NO",
  "OM",
  "PK",
  "PW",
  "PA",
  "PG",
  "PY",
  "PE",
  "PH",
  "PN",
  "PL",
  "PT",
  "PR",
  "QA",
  "CG",
  "RO",
  "RU",
  "RW",
  "RE",
  "BL",
  "SH",
  "KN",
  "LC",
  "MF",
  "PM",
  "VC",
  "WS",
  "SM",
  "ST",
  "SA",
  "SN",
  "RS",
  "SC",
  "SL",
  "SG",
  "SX",
  "SK",
  "SI",
  "SB",
  "SO",
  "ZA",
  "GS",
  "KR",
  "SS",
  "ES",
  "LK",
  "PS",
  "SD",
  "SR",
  "SJ",
  "SE",
  "CH",
  "SY",
  "TW",
  "TJ",
  "TZ",
  "TH",
  "TL",
  "TG",
  "TK",
  "TO",
  "TT",
  "TN",
  "TM",
  "TC",
  "TV",
  "TR",
  "UG",
  "UA",
  "AE",
  "GB",
  "UM",
  "US",
  "UY",
  "UZ",
  "VU",
  "VE",
  "VN",
  "VG",
  "VI",
  "WF",
  "EH",
  "YE",
  "ZM",
  "ZW",
]);
const iconPaths = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  routing: "M5 4v12a4 4 0 0 0 4 4h10 M5 10h10 M12 7l3 3-3 3 M16 17l3 3-3 3",
  tunnels: "M3 7h18 M5 7v12h14V7 M9 7V3h6v4 M9 12h6 M9 16h6",
  import: "M4 5h16v14H4z M8 10l4 4 4-4 M12 3v11",
  backups: "M4 5h16v15H4z M8 5V2h8v3 M8 10h8 M8 15h5",
  settings:
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8 M12 2v3 M12 19v3 M2 12h3 M19 12h3 M5 5l2 2 M17 17l2 2 M5 19l2-2 M17 7l2-2",
  copy: "M8 8h12v12H8z M4 16V4h12",
  view: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6",
  delete: "M4 6h16 M9 6V3h6v3 M6 6l1 15h10l1-15 M10 10v7 M14 10v7",
  download: "M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5",
  export_csv: "M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5",
  export_json: "M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5",
  compare: "M4 3v18 M20 3v18 M7 8h10 M14 5l3 3-3 3 M17 16H7 M10 13l-3 3 3 3",
  refresh: "M20 7a9 9 0 1 0 1 9 M20 2v6h-6",
  smart_domain:
    "M3 12h18 M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M12 3c5 5 5 13 0 18-5-5-5-13 0-18",
  direct_domain: "M3 12h18 M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18 M7 7l10 10",
  smart_ip: "M4 4h6v6H4z M14 14h6v6h-6z M7 10v7h7",
  direct_ip: "M4 4h6v6H4z M14 14h6v6h-6z M10 7h7v7",
};
function icon(key) {
  const path = iconPaths[key];
  if (!path) return null;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  for (const [k, v] of Object.entries({
    viewBox: "0 0 24 24",
    width: "18",
    height: "18",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "1.7",
    "aria-hidden": "true",
    class: "action-icon",
  }))
    svg.setAttribute(k, v);
  const node = document.createElementNS(svg.namespaceURI, "path");
  node.setAttribute("d", path);
  svg.append(node);
  return svg;
}
const polish = `
:host{font-size:14px;line-height:1.45}header{padding:10px 18px;gap:10px}header h1{font-size:18px}header .muted{font-size:12px}header .status{font-weight:600;border:1px solid var(--divider-color);border-radius:16px;padding:4px 10px}.status.connected{color:var(--success-color,#22863a)}.status.unavailable,.status.connection-lost{color:var(--warning-color,#a76200)}
.layout{grid-template-columns:176px minmax(0,1fr)}main{min-width:0;overflow-wrap:anywhere;padding:18px 22px}nav{gap:5px;border-inline-end:1px solid var(--divider-color)}nav button{display:flex;align-items:center;gap:9px;text-align:start;border-radius:8px}nav button[aria-current=page]{background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:600}
button{display:inline-flex;align-items:center;justify-content:center;gap:6px;line-height:1.3}button svg{flex-shrink:0}.grid{gap:12px;margin:12px 0 20px;grid-template-columns:repeat(auto-fit,minmax(170px,1fr))}.metric{position:relative;text-align:start;display:grid;grid-template-columns:24px minmax(0,1fr);align-content:start;gap:6px 10px;padding:15px 16px;box-shadow:0 1px 3px #0001;border-inline-start:4px solid var(--primary-color)}.metric strong{grid-column:2;font-size:30px;font-weight:650;line-height:1.15}.metric[data-category^=direct]{border-inline-start-color:var(--success-color,#388e3c)}.metric .action-icon{margin-top:3px}.metric:not([data-category]){display:flex;flex-direction:column;align-items:flex-start}.card{min-width:0;border-radius:10px;margin-bottom:14px}.toolbar{gap:10px;align-items:end;flex-wrap:wrap;margin:12px 0}.toolbar label{min-width:120px}.toolbar input{max-width:320px}input,select{min-height:38px}h2{font-size:22px;margin-bottom:14px}h3{font-size:16px;font-weight:600}p.muted{font-size:13px}
.table-wrap{max-width:100%;border:1px solid var(--divider-color);border-radius:9px;overflow:auto;max-height:68vh}table{font-size:14px;width:100%;table-layout:auto}th,td{padding:8px 11px}th{position:sticky;top:0;z-index:1;background:var(--secondary-background-color);font-size:13px}tbody tr:nth-child(even){background:color-mix(in srgb,var(--primary-text-color) 3%,transparent)}tbody tr:hover{background:color-mix(in srgb,var(--primary-color) 8%,transparent)}.col-domain{min-width:240px;max-width:450px}.col-ip{min-width:180px}.col-region,.col-country{max-width:200px}.col-status{white-space:normal;min-width:140px}.col-share,.col-active_ips{font-variant-numeric:tabular-nums}.actions{min-width:190px!important;white-space:nowrap!important}td.actions>button{margin:2px}.icon-action{min-width:32px;min-height:32px;padding:6px}.icon-action .button-label{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}.icon-action[data-action=delete]{color:var(--error-color,#b3261e)}.flag{width:22px;height:16px;vertical-align:middle;border:1px solid var(--divider-color);margin-inline-end:7px}.monogram{display:inline-flex;width:24px;height:24px;border-radius:6px;align-items:center;justify-content:center;font-size:12px;font-weight:700;background:var(--secondary-background-color);color:var(--primary-color);margin-inline-end:8px}.pill{display:inline-block;padding:3px 7px;border-radius:5px;background:var(--secondary-background-color);font-size:13px}.tabs{gap:7px;flex-wrap:wrap;margin:12px 0}.tabs button[data-action^=smart]{border-inline-start:3px solid var(--primary-color)}.tabs button[data-action^=direct]{border-inline-start:3px solid var(--success-color,#388e3c)}.tabs button[aria-selected=true]{background:var(--primary-color);color:var(--text-primary-color,#fff)}
.op-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:12px}.op-grid dl{margin:0;padding:10px;background:var(--secondary-background-color);border-radius:7px}.op-grid dt{font-size:12px;color:var(--secondary-text-color);margin-bottom:5px}.op-grid dd{margin:0;font-size:15px;font-weight:600}.op-grid small{display:block;color:var(--secondary-text-color);font-weight:400;font-size:12px;margin-top:5px}.distribution{display:grid;gap:10px;margin:12px 0}.distribution-track{height:13px;border-radius:6px;overflow:hidden;display:flex;background:var(--secondary-background-color)}.distribution-domain{background:var(--primary-color)}.distribution-ip{background:var(--success-color,#388e3c)}.distribution-row .counts{font-size:13px;text-align:end;font-variant-numeric:tabular-nums}.section-step{display:flex;align-items:center;gap:8px;margin-top:20px}.settings-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.settings-list p{margin:0;padding:8px}.settings-list p span{display:block;color:var(--secondary-text-color);font-size:12px}code,pre{overflow-wrap:anywhere;max-width:100%}.pager{position:static;padding:10px 0;background:var(--primary-background-color);font-size:13px}.changes td{white-space:normal;overflow-wrap:anywhere}
@media(min-width:1700px){main{padding:20px 30px}.grid{grid-template-columns:repeat(4,minmax(170px,1fr))}.op-grid{grid-template-columns:repeat(5,minmax(150px,1fr))}}
@media(max-width:760px){.layout{display:block}main{padding:12px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.metric{padding:12px 10px}.metric strong{font-size:25px}nav{border-inline-end:0;border-bottom:1px solid var(--divider-color)}nav button{font-size:13px;padding:8px}header{padding:10px}.toolbar>*{max-width:100%}.toolbar input,.toolbar select{max-width:100%}.table-wrap{max-width:calc(100vw - 24px)}.op-grid{grid-template-columns:minmax(0,1fr)}.card{padding:12px}.col-domain{min-width:230px}}

:host{--smart-domain:#087eae;--direct-domain:#287c38;--smart-ip:#7950c8;--direct-ip:#007f83}
@media(prefers-color-scheme:dark){:host{--smart-domain:#64c8f3;--direct-domain:#83ce91;--smart-ip:#c5a5ff;--direct-ip:#64d6d5}}
.metric[data-category],.tabs button[data-action]{border-inline-start-width:4px;border-inline-start-style:solid;border-radius:10px}
.metric[data-category=smart_domain],.tabs button[data-action=smart_domain]{border-inline-start-color:var(--smart-domain)}
.metric[data-category=direct_domain],.tabs button[data-action=direct_domain]{border-inline-start-color:var(--direct-domain)}
.metric[data-category=smart_ip],.tabs button[data-action=smart_ip]{border-inline-start-color:var(--smart-ip)}
.metric[data-category=direct_ip],.tabs button[data-action=direct_ip]{border-inline-start-color:var(--direct-ip)}
.country-label,.domain-label,.tunnel-label{display:inline-flex;align-items:center;gap:7px;min-width:0;max-width:100%;vertical-align:middle}
.country-label .flag{flex:0 0 22px;width:22px;height:16px;margin:0;object-fit:cover}
.country-name,.domain-name{min-width:0;overflow-wrap:anywhere;white-space:normal}
.domain-label .monogram{flex:0 0 24px;margin:0}.domain-label{max-width:100%}.tunnel-label{flex-wrap:wrap}
th .sort-header{display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;border:0;border-radius:3px;background:transparent;padding:3px 0;text-align:start;font-weight:600;white-space:normal;min-height:32px}
th .sort-header span{flex:none}.distribution-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px 18px;align-items:center;border-bottom:1px solid var(--divider-color);padding:10px 0;max-width:100%;min-width:0}
.distribution-identity{display:flex;align-items:center;gap:10px;min-width:0;grid-column:1;grid-row:1}
.distribution-track,.distribution-unknown{grid-column:1/-1;grid-row:2}.distribution-row .counts{grid-column:2;grid-row:1;margin:0;display:block;white-space:normal}
.distribution-legend{display:flex;flex-wrap:wrap;gap:18px}.distribution-legend span:before{content:"";display:inline-block;width:12px;height:12px;border-radius:3px;margin-inline-end:7px}
.distribution-legend [data-category=smart_domain]:before,.distribution-domain{background:var(--smart-domain)}
.distribution-legend [data-category=smart_ip]:before,.distribution-ip{background:var(--smart-ip)}
.distribution{max-width:1600px}.op-grid dd{overflow-wrap:anywhere}.op-grid details{min-width:0}.card details{margin:12px 0}.card summary{cursor:pointer}
@media(max-width:767px){.distribution-row{grid-template-columns:minmax(0,1fr)}.distribution-identity{grid-column:1;grid-row:1}.distribution-row .counts{grid-column:1;grid-row:2;text-align:start}.distribution-track,.distribution-unknown{grid-column:1;grid-row:3}}

[data-category=smart_domain],[data-action=smart_domain]{--category-color:var(--smart-domain)}
[data-category=direct_domain],[data-action=direct_domain]{--category-color:var(--direct-domain)}
[data-category=smart_ip],[data-action=smart_ip]{--category-color:var(--smart-ip)}
[data-category=direct_ip],[data-action=direct_ip]{--category-color:var(--direct-ip)}
.tabs button[aria-selected=true]{background:color-mix(in srgb,var(--category-color,var(--primary-color)) 20%,var(--card-background-color));color:var(--primary-text-color)}
td.col-domain,td.col-ip,td.col-before,td.col-after,td.col-checksum{white-space:normal;overflow-wrap:anywhere;overflow:visible}
.col-country{min-width:160px;max-width:320px}.col-ip{max-width:320px}
`;

const auditCss = `[data-table="native-query-audit"] table{min-width:1050px}[data-table="native-query-audit"] th .sort-header,[data-table="inspector-compact"] th .sort-header{white-space:nowrap;overflow-wrap:normal}[data-table="native-query-audit"] td.actions,[data-table="inspector-compact"] td.actions{min-width:180px!important;white-space:normal!important}[data-table="native-query-audit"] .col-resource,[data-table="inspector-compact"] .col-resource{min-width:150px;max-width:280px;white-space:normal;overflow-wrap:anywhere}[data-table="native-query-audit"] td{vertical-align:top}[data-table="native-query-audit"] details{max-width:340px}[data-table="native-query-audit"] details[open]{width:320px;max-height:300px;overflow:auto}[data-table="inspector-compact"] details{max-width:450px}`;
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key.startsWith("on")) listen(node, key.slice(2), value);
    else if (key === "value") node.value = value;
    else if (key === "disabled") node.disabled = value;
    else if (key === "open") node.open = value;
    else node.setAttribute(key, value);
  }
  for (const child of children.flat(Infinity))
    if (child !== null && child !== undefined)
      node.append(
        child instanceof Node ? child : document.createTextNode(String(child)),
      );
  return node;
}

function ipValue(value) {
  const text = String(value).toLowerCase();
  if (!text.includes(":")) {
    const parts = text.split(".");
    if (parts.length !== 4 || parts.some((p) => !/^\d+$/.test(p) || +p > 255))
      return null;
    return [1, 4, parts.reduce((n, p) => n * 256n + BigInt(p), 0n)];
  }
  let input = text;
  if (input.includes(".")) {
    const i = input.lastIndexOf(":");
    const v4 = ipValue(input.slice(i + 1));
    if (!v4) return null;
    input =
      input.slice(0, i) +
      ":" +
      (v4[2] >> 16n).toString(16) +
      ":" +
      (v4[2] & 65535n).toString(16);
  }
  const halves = input.split("::");
  if (halves.length > 2) return null;
  const left = halves[0] ? halves[0].split(":") : [];
  const right = halves.length === 2 && halves[1] ? halves[1].split(":") : [];
  const parts =
    halves.length === 2
      ? [
          ...left,
          ...Array(Math.max(0, 8 - left.length - right.length)).fill("0"),
          ...right,
        ]
      : left;
  if (parts.length !== 8 || parts.some((p) => !/^[0-9a-f]{1,4}$/.test(p)))
    return null;
  return [1, 6, parts.reduce((n, p) => n * 65536n + BigInt("0x" + p), 0n)];
}
function typedValue(value, key) {
  if (value == null || value === "") return null;
  if (typeof value === "object") {
    if (value.ip) return ipValue(value.ip);
    value = value.domain ?? JSON.stringify(value);
  }
  if (["ip", "active_ip"].includes(key)) return ipValue(value);
  if (["created", "last_success"].includes(key)) {
    const n = Date.parse(value);
    return Number.isFinite(n) ? [0, n] : null;
  }
  if (typeof value === "number")
    return Number.isFinite(value) ? [0, value] : null;
  return [2, String(value).toLowerCase()];
}
function compareValues(a, b) {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    if (a[i] < b[i]) return -1;
    if (a[i] > b[i]) return 1;
  }
  return 0;
}
class DeeperSmartTunnelPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.view = "overview";
    this.category = "smart_domain";
    this.page = 1;
    this.size = 50;
    this.search = "";
    this.sort = "domain";
    this.tunnel = "";
    this.region = "";
    this.country = "";
    this.mode = "merge";
    this.csv = "";
    this.preview = null;
    this.previewKind = "additions";
    this.previewPage = 1;
    this.previewSearch = "";
    this.generation = 0;
    this.busy = false;
    this.error = "";
    this.devices = [];
    this.data = null;
    this.history = [];
    this.limit = 20;
    this.epoch = 0;
    this.serial = 0;
    this.pending = {};
    this.deviceFailures = {};
    this.haConnected = true;
    this.pollDelay = 15000;
    this.tableSorts = new Map();
    this.routingSorts = new Map();
    this.disclosures = new Map();
    this.inspectorText = "";
    this.inspectorCategory = "smart_domain";
    this.inspectorTunnel = "";
  }
  connectedCallback() {
    this.bindConnection();
    if (this._hass?.user?.is_admin && !this.initialized) {
      this.initialized = true;
      this.initialize();
    }
    this.schedulePoll();
  }
  disconnectedCallback() {
    this.clearAudit();
    this.rememberDisclosures();
    clearTimeout(this.searchTimer);
    clearTimeout(this.pollTimer);
    this.pollTimer = null;
    this.epoch++;
    this.generation++;
    this.initialized = false;
    this.busy = false;
    this.unbindConnection();
    for (const dialog of this.shadowRoot.querySelectorAll(
      "dialog[data-operation-entry]",
    ))
      dialog.close();
  }
  context() {
    return [
      this.entry,
      this.category,
      this.mode,
      this.csv,
      this.compareId,
      this.compareOther,
      this.epoch,
      this.view,
      this.search,
      this.sort,
      this.tunnel,
      this.region,
      this.country,
      this.page,
      this.size,
      this.descending,
      this.limit,
      this.lang,
      this.inspectorText,
      this.inspectorCategory,
      this.inspectorTunnel,
      this.auditCategory,
      this.auditTunnel,
    ];
  }
  matches(context) {
    return this.isConnected && context.every((v, i) => v === this.context()[i]);
  }
  invalidate() {
    this.clearAudit();
    this.epoch++;
    this.preview = null;
    this.comparison = null;
    this.inspection = null;
    this.inspectorPreview = null;
  }
  unbindConnection() {
    this.connection?.removeEventListener?.("ready", this.onReady);
    this.connection?.removeEventListener?.("disconnected", this.onDisconnected);
    this.connection = null;
  }
  bindConnection() {
    if (!this.isConnected || this.connection === this._hass?.connection) return;
    this.unbindConnection();
    this.connection = this._hass?.connection;
    this.onReady = () => {
      this.haConnected = true;
      if (!this.entry) this.initialize();
      this.schedulePoll(0);
    };
    this.onDisconnected = () => {
      this.haConnected = false;
      this.epoch++;
      if (this.data || this.lastSnapshot)
        this.data = { ...(this.data || this.lastSnapshot), stale: true };
      this.render();
    };
    this.connection?.addEventListener?.("ready", this.onReady);
    this.connection?.addEventListener?.("disconnected", this.onDisconnected);
  }
  schedulePoll(delay = this.pollDelay) {
    clearTimeout(this.pollTimer);
    this.pollTimer = null;
    if (!this.isConnected) return;
    this.pollTimer = setTimeout(() => this.pollCache(), delay);
  }
  acceptInventory(data) {
    const failure = this.deviceFailures[this.entry];
    if (failure) {
      if (failure.baseline === undefined) failure.baseline = data.last_success;
      if (
        data.last_success &&
        data.last_success !== failure.baseline &&
        (!failure.baseline ||
          Date.parse(data.last_success) > Date.parse(failure.baseline))
      ) {
        delete this.deviceFailures[this.entry];
      } else {
        return {
          ...data,
          available: false,
          stale: true,
          last_error: failure.code,
        };
      }
    }
    return data;
  }
  syncRoutingSort() {
    const scope = `${this.entry}:${this.category}`;
    if (this.routingScope === scope) return;
    if (this.routingScope)
      this.routingSorts.set(this.routingScope, {
        key: this.sort,
        descending: !!this.descending,
      });
    const state = this.routingSorts.get(scope) || {
      key: this.category.endsWith("ip") ? "ip" : "domain",
      descending: false,
    };
    this.sort = state.key;
    this.descending = state.descending;
    this.routingScope = scope;
  }
  options() {
    this.syncRoutingSort();
    return {
      page: this.page,
      size: this.size,
      search: this.search,
      tunnel: this.tunnel,
      region: this.region,
      country: this.country,
      sort: this.sort,
      descending: !!this.descending,
      language: this.lang || "en",
    };
  }
  async pollCache() {
    clearTimeout(this.pollTimer);
    this.pollTimer = null;
    try {
      if (!this.isConnected || !this.entry || this.busy || !this.initialized)
        return;
      const data = await this.request("inventory", this.options());
      this.data = this.acceptInventory(data);
      if (this.data.available && !this.data.stale)
        this.lastSnapshot = this.data;
      this.haConnected = true;
      this.cacheError = "";
      this.refreshView();
    } catch (e) {
      if (!e?.stale) {
        if (this.data || this.lastSnapshot)
          this.data = { ...(this.data || this.lastSnapshot), stale: true };
        if (!e?.code || ["connection_lost", "not_connected"].includes(e.code))
          this.haConnected = false;
        this.cacheError = this.t(
          this.haConnected ? "cache_refresh_error" : "ha_transport_error",
        );
        this.refreshView();
      }
    } finally {
      this.schedulePoll();
    }
  }
  set hass(value) {
    const language = value.language?.startsWith("ru") ? "ru" : "en";
    const first = !this._hass;
    const changed = language !== this.lang;
    this._hass = value;
    this.bindConnection();
    this.lang = language;
    if (changed && !first && this.initialized && this.entry) {
      // Reject in-flight responses in the previous language and re-sort the full cache.
      this.page = 1;
      this.load();
    } else if (first || changed) this.render();
    if (value.user?.is_admin && !this.initialized) {
      this.initialized = true;
      this.initialize();
    }
  }
  t(key) {
    return translations[this.lang || "ru"][key] || key;
  }
  button(label, fn, attrs = {}) {
    return el(
      "button",
      {
        type: "button",
        onclick: fn,
        disabled: this.busy,
        "data-action": label,
        "aria-label": this.t(label),
        title: this.t(label),
        ...attrs,
      },
      icon(label),
      el("span", { class: "button-label" }, this.t(label)),
    );
  }
  label(key, input) {
    return el("label", { "data-dom-key": "label:" + key }, this.t(key), input);
  }
  async initialize() {
    try {
      const epoch = this.epoch;
      const result = await this._hass.callWS({
        type: "deeper_smarttunnel/panel",
        action: "devices",
      });
      if (!this.isConnected || epoch !== this.epoch) return;
      this.devices = result.devices;
      this.version = result.version;
      if (!this.devices.some((d) => d.entry_id === this.entry)) {
        this.invalidate();
        this.entry = this.devices[0]?.entry_id;
        this.data = null;
        this.lastSnapshot = null;
        this.history = [];
        this.csv = "";
      }
      if (this.entry) await this.load();
      else this.render();
    } catch (e) {
      this.fail(e);
    }
  }
  fail(e) {
    if (e?.stale || !this.isConnected) return;
    const dictionary = translations[this.lang || "ru"].errors;
    const code = Object.hasOwn(dictionary, e?.code)
      ? e.code
      : "operation_failed";
    const positions = /^line:(\d+)(?:;first:(\d+))?$/.exec(e?.message || "");
    const line = positions?.[1];
    this.error = dictionary[code]
      .replace("{line}", line || "—")
      .replace("{reason}", this.t("error"));
    if (positions?.[2])
      this.error += ` · ${this.t("first_line")}: ${positions[2]}`;
    this.render();
  }
  async request(action, extra = {}) {
    const context = this.context();
    const serial = ++this.serial;
    this.pending[action] = serial;
    let result;
    try {
      result = await this._hass.callWS({
        type: "deeper_smarttunnel/panel",
        action,
        entry_id: this.entry,
        category: this.category,
        ...extra,
      });
    } catch (e) {
      if (!this.matches(context) || this.pending[action] !== serial)
        throw { stale: true };
      if (
        ["device_read_failed", "authentication_failed"].includes(e?.message)
      ) {
        this.deviceFailures[context[0]] = {
          baseline: this.data?.last_success,
          code: e.code,
        };
        if (this.data)
          this.data = {
            ...this.data,
            available: false,
            stale: true,
            last_error: e.code,
          };
      } else if (
        !e?.code ||
        ["connection_lost", "not_connected"].includes(e.code)
      ) {
        this.haConnected = false;
        if (this.data || this.lastSnapshot)
          this.data = { ...(this.data || this.lastSnapshot), stale: true };
      }
      throw e;
    }
    if (!this.matches(context) || this.pending[action] !== serial)
      throw { stale: true };
    return result;
  }
  async load(action = "inventory") {
    const generation = ++this.generation;
    this.busy = true;
    this.error = "";
    this.render();
    try {
      const options = this.options();
      const data = await this.request(action, options);
      if (generation !== this.generation || !this.isConnected) return;
      this.data = this.acceptInventory(data);
      if (this.data.available && !this.data.stale)
        this.lastSnapshot = this.data;
      this.haConnected = true;
      this.cacheError = "";
      if (this.view === "backups" || this.view === "overview") {
        const h = await this.request("backups", {
          summary: this.view === "overview",
        });
        if (generation !== this.generation) return;
        this.history = h.items;
        this.historyUnverified = h.summary;
        this.limit = h.limit;
      }
      if (this.view === "settings") {
        this.diagnostics = await this.request("diagnostics");
        const settings = await this.request("settings");
        if (generation !== this.generation) return;
        this.limit = settings.limit;
      }
    } catch (e) {
      if (generation === this.generation && !e?.stale) {
        if (this.data || this.lastSnapshot)
          this.data = { ...(this.data || this.lastSnapshot), stale: true };
        if (!e?.code || ["connection_lost", "not_connected"].includes(e.code))
          this.haConnected = false;
        this.cacheError = this.t(
          this.haConnected ? "cache_refresh_error" : "ha_transport_error",
        );
        this.fail(e);
      }
    } finally {
      if (generation === this.generation) {
        this.busy = false;
        this.render();
      }
    }
  }
  navigate(view, category, tunnel = "") {
    this.invalidate();
    this.view = view;
    if (category) this.category = category;
    this.page = 1;
    this.search = "";
    this.tunnel = tunnel;
    this.region = "";
    this.country = "";
    this.preview = null;
    this.load();
  }
  async run(fn) {
    if (this.busy) return;
    this.busy = true;
    this.error = "";
    const context = this.context();
    this.render();
    try {
      await fn();
    } catch (e) {
      this.fail(e);
    } finally {
      if (this.matches(context)) {
        this.busy = false;
        this.render();
      } else if (this.isConnected) {
        this.busy = false;
        this.render();
      }
    }
  }
  save(content, name, mime = "application/json") {
    const url = URL.createObjectURL(new Blob([content], { type: mime }));
    const a = el("a", { href: url, download: name });
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  async download(action = "export", extra = {}) {
    const result = await this.request(action, {
      format: "csv",
      search: this.search,
      tunnel: this.tunnel,
      region: this.region,
      country: this.country,
      sort: this.sort,
      descending: !!this.descending,
      ...extra,
    });
    this.save(result.content, result.filename, result.mime);
  }
  async copy(text) {
    this.notice = "";
    try {
      await navigator.clipboard.writeText(text);
      this.notice = this.t("copied");
      this.render();
    } catch {
      this.render();
      const input = el("textarea", {
        value: text,
        readonly: "",
        "aria-label": this.t("manual_copy"),
      });
      this.dialog(el("section", {}, el("p", {}, this.t("manual_copy")), input));
      input.focus();
      input.select();
    }
  }
  selection(key, values, callback, current) {
    const missing =
      current != null &&
      String(current) !== "" &&
      !values.some(([v]) => String(v) === String(current));
    const choices = missing
      ? [...values, [String(current), `${current} (${this.t("unavailable")})`]]
      : values;
    return el(
      "select",
      {
        disabled: this.busy,
        "aria-label": this.t(key),
        "data-control": key,
        onchange: (e) => callback(e.target.value),
      },
      choices.map(([value, label, disabled = false]) => {
        const option = el("option", { value }, label);
        option.selected = String(value) === String(current);
        option.disabled =
          disabled || (missing && String(value) === String(current));
        return option;
      }),
    );
  }
  async file(file) {
    if (!file) return;
    this.invalidate();
    const context = this.context();
    const serial = ++this.serial;
    this.pending.file = serial;
    if (file.size > 2_000_000) {
      this.fail({ code: "csv_too_large" });
      return;
    }
    try {
      const bytes = await file.arrayBuffer();
      if (!this.matches(context) || this.pending.file !== serial) return;
      this.csv = new TextDecoder("utf-8", { fatal: true }).decode(bytes);
      this.preview = null;
      this.render();
    } catch {
      if (!this.matches(context) || this.pending.file !== serial) return;
      this.fail({ code: "csv_invalid_encoding_or_csv" });
    }
  }
  countryName(value) {
    return (
      translations[this.lang || "ru"].country_names?.[
        String(value).toUpperCase()
      ] || String(value ?? "")
    );
  }
  countryCell(value) {
    const code = String(value || "");
    if (!countryCodes.has(code)) return code || "—";
    const name = this.countryName(code);
    return el(
      "span",
      { class: "country-label", title: `${name} (${code})` },
      el("img", {
        class: "flag",
        src: `/deeper_smarttunnel/flags/${code.toLowerCase()}.svg`,
        alt: "",
        loading: "lazy",
        width: "22",
        height: "16",
      }),
      el("span", { class: "country-name" }, name),
    );
  }
  bytes(value) {
    if (typeof value !== "number") return this.t("unknown");
    const units =
      this.lang === "ru" ? ["Б", "КиБ", "МиБ"] : ["B", "KiB", "MiB"];
    const index = value >= 1048576 ? 2 : value >= 1024 ? 1 : 0;
    return `${new Intl.NumberFormat(this.lang, { maximumFractionDigits: 1 }).format(value / 1024 ** index)} ${units[index]}`;
  }
  cell(row, key) {
    if (key === "country") return this.countryCell(row[key]);
    if (key === "domain")
      return el(
        "span",
        { class: "domain-label", title: String(row[key] ?? "") },
        el(
          "span",
          { class: "monogram", "aria-hidden": "true" },
          String(row[key] || "?")[0].toUpperCase(),
        ),
        el("span", { class: "domain-name" }, String(row[key] ?? "—")),
      );
    if (key === "status")
      return el("span", { class: "pill" }, String(row[key] ?? "—"));
    return key === "route_type" ? this.t("direct") : String(row[key] ?? "—");
  }
  tableState(id, initial = {}) {
    const scope = `${this.entry}:${this.category}:${id}`;
    if (!this.tableSorts.has(scope))
      this.tableSorts.set(scope, { key: null, descending: false, ...initial });
    return this.tableSorts.get(scope);
  }
  sortedRows(rows, state) {
    if (!state?.key) return [...rows];
    const unknown = new Set([
      "—",
      this.t("unknown"),
      this.t("unavailable"),
      this.t("unknown_date"),
    ]);
    const raw = (r) =>
      Object.hasOwn(r._sort || {}, state.key)
        ? r._sort[state.key]
        : unknown.has(r[state.key])
          ? null
          : r[state.key];
    const tie = (r) =>
      String(r.id ?? r.domain ?? r.ip ?? r.tunnel ?? JSON.stringify(r));
    return rows
      .map((row) => ({
        row,
        value: typedValue(
          state.key === "country" && raw(row) != null
            ? this.countryName(raw(row))
            : raw(row),
          state.key,
        ),
        tie: tie(row),
      }))
      .sort((a, b) => {
        if (a.value == null && b.value != null) return 1;
        if (b.value == null && a.value != null) return -1;
        const order = a.value == null ? 0 : compareValues(a.value, b.value);
        return (
          (state.descending ? -order : order) || compareValues([a.tie], [b.tie])
        );
      })
      .map((item) => item.row);
  }

  table(rows, fields, actions, options = {}) {
    const id = options.id || `${this.view}:${fields.join(",")}`;
    const state = options.state || this.tableState(id, options.initial);
    const wrap = el("div", { class: "table-wrap", "data-table": id });
    const draw = () => {
      const displayed = options.preSorted ? rows : this.sortedRows(rows, state);
      patchChildren(liveNode(wrap), [
        el(
          "table",
          {},
          el(
            "thead",
            {},
            el(
              "tr",
              {},
              fields.map((key) => {
                const active = state.key === key;
                return el(
                  "th",
                  {
                    "data-column": key,
                    "aria-sort": active
                      ? state.descending
                        ? "descending"
                        : "ascending"
                      : "none",
                  },
                  el(
                    "button",
                    {
                      class: "sort-header",
                      "aria-label": this.t(key),
                      title: `${this.t("sort_by")} ${this.t(key)}`,
                      "data-focus": `sort:${id}:${key}`,
                      onclick: () => {
                        state.descending = active ? !state.descending : false;
                        state.key = key;
                        if (options.onSort) options.onSort(state);
                        else {
                          draw();
                        }
                      },
                    },
                    this.t(key),
                    el(
                      "span",
                      { "aria-hidden": "true" },
                      active ? (state.descending ? " ↓" : " ↑") : " ↕",
                    ),
                  ),
                );
              }),
              actions ? el("th", {}, this.t("actions")) : null,
            ),
          ),
          el(
            "tbody",
            {},
            displayed.map((row) =>
              el(
                "tr",
                {
                  "data-dom-key":
                    "row:" +
                    String(
                      row.id ??
                        row.resource ??
                        row.domain ??
                        row.ip ??
                        row.category ??
                        row.tunnel ??
                        row.key ??
                        JSON.stringify(row),
                    ),
                  ...(options.rowAttributes?.(row) || {}),
                },
                fields.map((key) =>
                  el(
                    "td",
                    { class: `col-${key}`, title: String(row[key] ?? "") },
                    this.cell(row, key),
                    key === "domain" || key === "ip"
                      ? this.button(
                          "copy",
                          () => this.copy(String(row[key] ?? "")),
                          {
                            "aria-label": `${this.t("copy")} ${String(row[key] ?? "")}`,
                          },
                        )
                      : null,
                  ),
                ),
                actions
                  ? el(
                      "td",
                      { class: "actions" },
                      actions(row).map((button) => {
                        if (!options.textActions)
                          button.classList.add("icon-action");
                        return button;
                      }),
                    )
                  : null,
              ),
            ),
          ),
        ),
      ]);
    };
    draw();
    return wrap;
  }
  render() {
    this.refreshView();
  }
  refreshView() {
    const desired = this.buildView();
    let body = this.shadowRoot.querySelector("#panel-body");
    if (!body) {
      body = el("div", { id: "panel-body" });
      this.shadowRoot.append(el("style", {}, css + polish + auditCss), body);
    }
    patchChildren(body, [desired]);
  }
  buildView() {
    this.rememberDisclosures();
    for (const dialog of this.shadowRoot.querySelectorAll("dialog"))
      dialog.operationUpdate?.();
    const root = el("div", {
      "data-dom-key": this._hass?.user?.is_admin
        ? "panel-admin"
        : "panel-denied",
    });
    if (!this._hass?.user?.is_admin) {
      root.append(el("p", { class: "error" }, this.t("admin")));
      return root;
    }
    const data = this.data;
    const device = this.devices.find((d) => d.entry_id === this.entry);
    root.append(
      el(
        "header",
        {},
        this.button(
          "☰",
          () =>
            this.dispatchEvent(
              new CustomEvent("hass-toggle-menu", {
                bubbles: true,
                composed: true,
              }),
            ),
          { "aria-label": "Home Assistant" },
        ),
        el("img", {
          src: "/deeper_smarttunnel_brand/icon.png",
          alt: "Deeper SmartTunnel",
        }),
        el(
          "div",
          {},
          el("h1", {}, "Deeper SmartTunnel"),
          el(
            "span",
            { class: "muted" },
            `${this.t("version")}: ${this.version || data?.version || "—"} · AtomOS ${data?.firmware || device?.firmware || "—"}`,
          ),
        ),
        el("span", { class: "spacer" }),
        this.devices.length > 1
          ? this.selection(
              "device",
              this.devices.map((d) => [d.entry_id, d.title]),
              (value) => {
                this.invalidate();
                this.entry = value;
                this.preview = null;
                this.data = null;
                this.lastSnapshot = null;
                this.history = [];
                this.compareId = null;
                this.comparison = null;
                this.diagnostics = null;
                this.csv = "";
                this.navigate(this.view);
              },
              this.entry,
            )
          : null,
        el(
          "span",
          {
            class: `status ${!this.haConnected ? "connection-lost" : data?.available ? "connected" : "unavailable"}`,
          },
          this.t(
            !this.haConnected
              ? "ha_transport_error"
              : data?.available
                ? "available"
                : "unavailable",
          ),
        ),
        this.button("refresh", () => this.load("refresh")),
      ),
    );
    const main = el("main", {
      "data-dom-key": `view:${this.entry}:${this.view}`,
    });
    root.append(
      el(
        "div",
        { class: "layout" },
        el(
          "nav",
          { "aria-label": "Deeper SmartTunnel" },
          views.map((view) =>
            this.button(view, () => this.navigate(view), {
              "aria-current": this.view === view ? "page" : "false",
            }),
          ),
        ),
        main,
      ),
    );
    main.append(
      el(
        "div",
        { class: "muted" },
        this.t(data?.reinitialize?.enabled ? "reinit_scope" : "readonly"),
      ),
      el(
        "p",
        { class: "muted" },
        `${this.t("last_success")}: ${data?.last_success ? new Date(data.last_success).toLocaleString(this.lang) : "—"}`,
      ),
    );
    if (this.cacheError)
      main.append(
        el(
          "div",
          { class: "notice", role: "status", "data-dom-key": "cache-error" },
          this.cacheError,
        ),
      );
    if (data?.last_error)
      main.append(
        el(
          "div",
          { class: "notice", "data-dom-key": "atomos-error" },
          `${this.t("atomos_error")}: ${translations[this.lang].errors[data.last_error] || this.t("unavailable")}`,
        ),
      );
    if (data?.stale)
      main.append(
        el(
          "div",
          { class: "notice", role: "status", "data-dom-key": "stale" },
          this.t("stale"),
        ),
      );
    if (this.busy)
      main.append(
        el("div", {
          class: "progress",
          "data-dom-key": "busy-progress",
          role: "progressbar",
          "aria-label": this.t("loading"),
        }),
      );
    if (this.error)
      main.append(
        el(
          "div",
          { class: "error", role: "alert", "data-dom-key": "action-error" },
          this.error,
          this.button("retry", () =>
            this.entry ? this.load() : this.initialize(),
          ),
        ),
      );
    if (this.notice)
      main.append(
        el("div", { role: "status", "data-dom-key": "notice" }, this.notice),
      );
    if (!this.entry) {
      main.append(el("p", {}, this.t("no_devices")));
      return root;
    }
    main.append(el("h2", {}, this.t(this.view)));
    if (!data) return root;
    if (this.view === "overview") this.overview(main);
    if (this.view === "routing") this.routing(main);
    if (this.view === "tunnels") this.tunnelsView(main);
    if (this.view === "import") this.importView(main);
    if (this.view === "inspector") this.inspectorView(main);
    if (this.view === "backups") this.backupsView(main);
    if (this.view === "settings") this.settingsView(main);
    return root;
  }
  overview(main) {
    const d = this.data;
    main.append(
      el(
        "div",
        { class: "grid" },
        categories.map((c) =>
          el(
            "button",
            {
              class: "card metric",
              "data-category": c,
              onclick: () => this.navigate("routing", c),
            },
            icon(c),
            el("span", {}, this.t(c)),
            el("strong", {}, d.counts[c] ?? "—"),
          ),
        ),
        el(
          "div",
          { class: "card metric" },
          this.t("total_rules"),
          el("strong", {}, d.total_rules ?? "—"),
        ),
        el(
          "button",
          { class: "card metric", onclick: () => this.navigate("tunnels") },
          this.t("tunnels"),
          el("strong", {}, d.tunnels.length),
        ),
        el(
          "button",
          { class: "card metric", onclick: () => this.navigate("backups") },
          this.t("backups"),
          el("strong", {}, this.history.length),
        ),
      ),
    );
    if (this.historyUnverified && this.history.length)
      main.append(el("p", { class: "muted" }, this.t("history_check_on_open")));
    this.operationalView(main);
    main.append(el("h3", {}, this.t("distribution")));
    this.distributionView(main);
  }
  categoryTabs(main) {
    main.append(
      el(
        "div",
        { class: "tabs", role: "tablist" },
        categories.map((c) =>
          this.button(
            c,
            () => {
              this.invalidate();
              this.category = c;
              this.page = 1;
              this.tunnel = "";
              this.region = "";
              this.country = "";
              this.preview = null;
              this.load();
            },
            { role: "tab", "aria-selected": String(this.category === c) },
          ),
        ),
      ),
    );
  }
  routing(main) {
    this.categoryTabs(main);
    const d = this.data;
    const smart = this.category.startsWith("smart");
    const domain = this.category.endsWith("domain");
    const fields = domain
      ? smart
        ? ["domain", "region", "country", "tunnel"]
        : ["domain", "route_type"]
      : smart
        ? ["ip", "tunnel"]
        : ["ip", "route_type"];
    main.append(
      el(
        "div",
        { class: "toolbar", "data-dom-key": "routing-toolbar-1" },
        this.label(
          "search",
          el("input", {
            value: this.search,
            "data-focus": "search",
            "aria-label": this.t("search"),
            oninput: (e) => {
              this.search = e.target.value;
              this.page = 1;
              clearTimeout(this.searchTimer);
              this.searchTimer = setTimeout(() => this.load(), 200);
            },
          }),
        ),
        smart
          ? this.label(
              "tunnel",
              this.selection(
                "tunnel",
                [["", this.t("all")], ...d.tunnels.map((t) => [t, t])],
                (v) => {
                  this.tunnel = v;
                  this.page = 1;
                  this.load();
                },
                this.tunnel,
              ),
            )
          : null,
        ...(this.category === "smart_domain"
          ? ["region", "country"].map((key) =>
              this.label(
                key,
                this.selection(
                  key,
                  [
                    ["", this.t("all")],
                    ...(
                      d[key === "region" ? "regions" : "countries"] || []
                    ).map((v) => [v, v]),
                  ],
                  (v) => {
                    this[key] = v;
                    this.page = 1;
                    this.load();
                  },
                  this[key],
                ),
              ),
            )
          : []),
        this.label(
          "size",
          this.selection(
            "size",
            [25, 50, 100].map((n) => [String(n), String(n)]),
            (v) => {
              this.size = Number(v);
              this.page = 1;
              this.load();
            },
            this.size,
          ),
        ),
      ),
    );
    main.append(
      el(
        "div",
        { class: "toolbar", "data-dom-key": "routing-toolbar-2" },
        this.button("export_csv", () => this.run(() => this.download())),
        this.button("export_filtered", () =>
          this.run(() => this.download("export", { filtered: true })),
        ),
        this.button("export_json", () =>
          this.run(() => this.download("export", { format: "json" })),
        ),
      ),
    );
    if (d.status !== "available") {
      main.append(
        el(
          "p",
          { class: "notice" },
          translations[this.lang].errors[d.error] ||
            this.t("category_unavailable"),
        ),
      );
      return;
    }
    main.append(
      el(
        "p",
        { class: "muted" },
        `${this.t("found")}: ${d.total} / ${d.category_total}`,
      ),
      d.rows.length
        ? this.table(d.rows, fields, null, {
            id: "routing",
            preSorted: true,
            state: {
              key: fields.includes(this.sort) ? this.sort : fields[0],
              descending: !!this.descending,
            },
            onSort: (state) => {
              this.sort = state.key;
              this.descending = state.descending;
              this.page = 1;
              this.load();
            },
          })
        : el("p", {}, this.t("empty")),
    );
    main.append(
      el(
        "div",
        { class: "pager" },
        this.button(
          "previous",
          () => {
            this.page--;
            this.load();
          },
          { disabled: this.busy || this.page <= 1 },
        ),
        `${this.page} / ${Math.max(1, Math.ceil(d.total / this.size))}`,
        this.button(
          "next",
          () => {
            this.page++;
            this.load();
          },
          { disabled: this.busy || this.page * this.size >= d.total },
        ),
      ),
    );
  }
  distributionView(main) {
    const d = this.data;
    const a = Number.isInteger(d.counts.smart_domain)
      ? d.distribution.smart_domain
      : null;
    const b = Number.isInteger(d.counts.smart_ip)
      ? d.distribution.smart_ip
      : null;
    const complete = !!a && !!b;
    const total = complete ? d.counts.smart_domain + d.counts.smart_ip : null;
    main.append(
      this.label(
        "sort",
        this.selection(
          "sort",
          ["smart_domain", "smart_ip", "tunnel"].map((k) => [k, this.t(k)]),
          (v) => {
            this.distributionSort = v;
            this.render();
          },
          this.distributionSort || "smart_domain",
        ),
      ),
    );
    const order = this.distributionSort || "smart_domain";
    const rows = d.tunnels.map((t) => ({
      tunnel: t,
      smart_domain: a ? a[t] || 0 : null,
      smart_ip: b ? b[t] || 0 : null,
    }));
    rows.sort((x, y) =>
      order === "tunnel"
        ? x.tunnel.localeCompare(y.tunnel)
        : (y[order] || 0) - (x[order] || 0),
    );
    if (!complete)
      main.append(
        el(
          "p",
          { class: "notice", "data-distribution-partial": "true" },
          this.t("distribution_partial"),
        ),
      );
    main.append(
      el(
        "div",
        { class: "distribution-legend" },
        ["smart_domain", "smart_ip"].map((category) =>
          el("span", { "data-category": category }, this.t(category)),
        ),
      ),
      el("p", { class: "muted" }, this.t("rules_not_health")),
      el(
        "div",
        { class: "distribution" },
        rows.map((r) => {
          const info = (d.operational?.tunnels?.value || []).find(
            (v) => v.code === r.tunnel,
          );
          const country =
            info &&
            !info.unavailable_fields?.includes("country") &&
            countryCodes.has(info.country)
              ? this.countryCell(info.country)
              : null;
          const share =
            total > 0
              ? (((r.smart_domain + r.smart_ip) * 100) / total).toFixed(1) + "%"
              : this.t("unknown");
          return el(
            "div",
            { class: "distribution-row" },
            el(
              "div",
              { class: "distribution-identity" },
              this.button(r.tunnel, () =>
                this.navigate(
                  "routing",
                  a ? "smart_domain" : "smart_ip",
                  r.tunnel,
                ),
              ),
              country,
            ),
            total > 0
              ? el(
                  "div",
                  { class: "distribution-track", "aria-hidden": "true" },
                  el("span", {
                    class: "distribution-domain",
                    style: `width:${(r.smart_domain * 100) / total}%`,
                  }),
                  el("span", {
                    class: "distribution-ip",
                    style: `width:${(r.smart_ip * 100) / total}%`,
                  }),
                )
              : el(
                  "span",
                  { class: "distribution-unknown" },
                  this.t("unknown"),
                ),
            el(
              "span",
              { class: "counts" },
              `${this.t("domain_short")}: ${r.smart_domain ?? this.t("unknown")} · IP: ${r.smart_ip ?? this.t("unknown")} · ${this.t("share")}: ${share}`,
            ),
          );
        }),
      ),
    );
  }
  tunnelLabel(code) {
    if (!code) return this.t("unknown");
    const info = (this.data.operational?.tunnels?.value || []).find(
      (r) => r.code === code,
    );
    return el(
      "span",
      { class: "tunnel-label", title: code },
      info &&
        !info.unavailable_fields?.includes("country") &&
        countryCodes.has(info.country)
        ? this.countryCell(info.country)
        : null,
      el("code", {}, code),
    );
  }
  rememberDisclosures() {
    // Capture synchronously too: native toggle events may still be queued.
    for (const details of this.shadowRoot.querySelectorAll(
      "details[data-disclosure-scope]",
    ))
      this.disclosures.set(details.dataset.disclosureScope, details.open);
  }
  disclosure(id, ...children) {
    const scope = `${this.entry}:${this.view}:${id}`;
    return el(
      "details",
      {
        "data-disclosure": id,
        "data-disclosure-scope": scope,
        open: this.disclosures.get(scope) || false,
        ontoggle: (event) => {
          if (event.target.isConnected)
            this.disclosures.set(scope, event.target.open);
        },
      },
      children,
    );
  }
  operationalView(main) {
    const op = this.data.operational || {},
      dpn = op.dpn || {},
      node = op.node_selection || {},
      state = dpn.value || {};
    const status = (o) =>
      `${o.status === "available" ? this.t("read_success") : this.t(o.status || "unknown")}${o.error ? ` · ${translations[this.lang].errors[o.error] || this.t("error")}` : ""}`;
    const tile = ([label, value, o]) =>
      el(
        "dl",
        {},
        el("dt", {}, this.t(label)),
        el(
          "dd",
          {},
          value,
          el("small", {}, status(o)),
          o.last_success
            ? el(
                "small",
                {},
                new Date(o.last_success).toLocaleString(this.lang),
              )
            : null,
        ),
      );
    const fields = [
      [
        "dpn_mode",
        state.mode ? this.t(`dpn_${state.mode}`) : this.t("unknown"),
        dpn,
      ],
      [
        "node_selection",
        node.value ? this.t(`node_${node.value}`) : this.t("unknown"),
        node,
      ],
    ];
    if (state.mode === "smart")
      fields.splice(1, 0, [
        "smart_backup",
        this.tunnelLabel(state.smart_backup),
        dpn,
      ]);
    if (state.mode === "full")
      fields.splice(1, 0, [
        "full_route_target",
        this.tunnelLabel(state.full_target),
        dpn,
      ]);
    const saved = [
      ["full_target", this.tunnelLabel(state.full_target), dpn],
      ["saved_smart_backup", this.tunnelLabel(state.smart_backup), dpn],
      ["selected_tunnel", state.selected ?? this.t("unknown"), dpn],
    ];
    main.append(
      el(
        "section",
        { class: "card", "data-operational": "true" },
        el("h3", {}, this.t("dpn_state")),
        el(
          "div",
          { class: "op-grid", "data-dpn-summary": "true" },
          fields.map(tile),
        ),
        dpn.stale || node.stale || this.data.stale
          ? el("p", { class: "notice" }, this.t("stale"))
          : null,
        this.disclosure(
          "dpn",
          el("summary", {}, this.t("dpn_details")),
          el("p", { class: "muted" }, this.t("saved_target_hint")),
          el("div", { class: "op-grid" }, saved.map(tile)),
        ),
        el("p", { class: "muted" }, this.t("operational_hint")),
      ),
    );
  }
  reinitializeView(main, settings = false) {
    const op = this.data?.reinitialize;
    if (!op) return;
    const section = el(
      "section",
      { class: "card", "data-reinitialize": "true" },
      el("h3", {}, this.t("reinit_title")),
      el("p", { class: "muted" }, this.t("reinit_policy")),
      op.blocked
        ? el(
            "p",
            { class: "notice" },
            translations[this.lang].errors[op.blocked] || this.t("error"),
          )
        : null,
    );
    if (settings && (op.firmware_verified || op.enabled))
      section.append(
        this.button(op.enabled ? "reinit_disable" : "reinit_enable", () => {
          this.operationDialog(
            "reinit_optin_confirm",
            () =>
              this.request("tunnel_configure", {
                enabled: !op.enabled,
                confirm: true,
              }),
            this.t("reinit_enable_warning"),
          );
        }),
      );
    if (op.retry_after)
      section.append(
        el("p", {}, `${this.t("reinit_cooldown")}: ${op.retry_after}s`),
      );
    const record = op.records?.at(-1);
    if (record) {
      section.append(
        el(
          "p",
          {},
          `${record.tunnel} · ${this.t(`reinit_${record.state}`)} · ${new Date(record.started * 1000).toLocaleString(this.lang)}`,
        ),
        el(
          "small",
          {},
          this.t(record.post_read ? "reinit_read_done" : "reinit_read_missing"),
        ),
      );
      if (record.reconciled)
        section.append(el("p", {}, this.t("reinit_reconciled")));
      else if (record.state === "unknown")
        section.append(
          this.button("reinit_reconcile", () => {
            this.operationDialog(
              "reinit_review_confirm",
              () =>
                this.request("tunnel_reconcile", {
                  operation_id: record.id,
                  confirm: true,
                }),
              this.t("reinit_review_hint"),
            );
          }),
        );
    }
    main.append(section);
  }
  operationDialog(checkLabel, operation, description = this.t("reinit_risk")) {
    const context = this.context();
    const check = el("input", {
      type: "checkbox",
      "aria-label": this.t(checkLabel),
    });
    const warning = el(
      "p",
      { class: "notice", hidden: "" },
      this.t("reinit_stale_confirmation"),
    );
    let dialog;
    const send = el(
      "button",
      {
        disabled: true,
        "data-confirm-operation": "true",
        onclick: () => {
          if (!check.checked || !this.matches(context) || this.busy) return;
          dialog.close();
          this.run(async () => {
            await operation();
            await this.load();
          });
        },
      },
      this.t("reinit_send"),
    );
    const update = () => {
      const stale = !this.matches(context);
      send.disabled = stale || !check.checked || this.busy;
      warning.hidden = !stale;
    };
    check.addEventListener("change", update);
    dialog = this.dialog(
      el(
        "section",
        {},
        el("h3", {}, this.t("reinit_title")),
        el("p", {}, description),
        el("label", {}, check, this.t(checkLabel)),
        warning,
        send,
      ),
    );
    dialog.operationUpdate = update;
    update();
    return dialog;
  }
  async prepareReinitialize(tunnel) {
    this.run(async () => {
      const prepared = await this.request("tunnel_prepare", { tunnel });
      this.operationDialog(
        "reinit_confirm",
        () =>
          this.request("tunnel_execute", {
            tunnel,
            confirmation: prepared.confirmation,
            confirm: true,
          }),
        `${prepared.device} · ${this.countryName(prepared.country || this.t("unknown"))} · ${prepared.tunnel}. ${this.t("reinit_risk")}`,
      );
    });
  }
  tunnelsView(main) {
    const d = this.data;
    const a = d.distribution.smart_domain,
      b = d.distribution.smart_ip;
    const details = d.operational?.tunnels;
    if (this.view === "tunnels") {
      this.reinitializeView(main);
      this.operationalView(main);
      main.append(el("p", { class: "notice" }, this.t("active_not_health")));
      main.append(
        this.label(
          "search",
          el("input", {
            value: this.tunnelSearch || "",
            "data-focus": "tunnel-search",
            oninput: (e) => {
              this.tunnelSearch = e.target.value;
              this.render();
            },
          }),
        ),
      );
    }
    let rows = d.tunnels
      .map((t) => {
        const info = (details?.value || []).find((r) => r.code === t);
        const field = (key) =>
          info?.unavailable_fields?.includes(key)
            ? this.t("unavailable")
            : (info?.[key] ?? this.t("unknown"));
        return {
          _sort: {
            region: info?.region,
            country: info?.unavailable_fields?.includes("country")
              ? null
              : info?.country
                ? this.countryName(info.country)
                : null,
            active_ips: info?.active_ips,
            active_ip: info?.active_ip,
            smart_domain: a ? a[t] || 0 : null,
            smart_ip: b ? b[t] || 0 : null,
            share:
              a && b && d.counts.smart_domain + d.counts.smart_ip > 0
                ? (((a[t] || 0) + (b[t] || 0)) * 100) /
                  (d.counts.smart_domain + d.counts.smart_ip)
                : null,
          },
          tunnel: t,
          region: field("region"),
          country: field("country"),
          active_ips: field("active_ips"),
          active_ip: field("active_ip"),
          smart_domain: a?.[t] ?? (a ? 0 : "—"),
          smart_ip: b?.[t] ?? (b ? 0 : "—"),
          share:
            a && b && d.counts.smart_domain + d.counts.smart_ip > 0
              ? `${((((a[t] || 0) + (b[t] || 0)) * 100) / Math.max(1, d.counts.smart_domain + d.counts.smart_ip)).toFixed(1)}%`
              : this.t("unknown"),
        };
      })
      .filter((r) =>
        Object.entries(r)
          .filter(([k]) => k !== "_sort")
          .map(([, v]) => v)
          .concat(r._sort.country || "")
          .join(" ")
          .toLowerCase()
          .includes((this.tunnelSearch || "").toLowerCase()),
      );
    if (this.view === "tunnels" && details)
      main.append(
        el(
          "p",
          { class: "muted" },
          `${details.status === "available" ? this.t("read_success") : this.t(details.status)} · ${this.t("last_success")}: ${details.last_success ? new Date(details.last_success).toLocaleString(this.lang) : "—"}${details.stale || d.stale ? ` · ${this.t("stale")}` : ""}`,
        ),
      );
    const tunnelTable = this.table(
      rows,
      this.view === "tunnels"
        ? [
            "region",
            "country",
            "tunnel",
            "active_ips",
            "active_ip",
            "smart_domain",
            "smart_ip",
            "share",
          ]
        : ["tunnel", "smart_domain", "smart_ip", "share"],
      (r) => [
        ...(this.view === "tunnels" &&
        !this.data?.reinitialize?.blocked &&
        this.data?.reinitialize?.enabled &&
        !Object.values(d.operational?.dpn?.value || {}).includes(r.tunnel)
          ? [
              this.button("reinit_action", () =>
                this.prepareReinitialize(r.tunnel),
              ),
            ]
          : []),
        this.button("smart_domain", () =>
          this.navigate("routing", "smart_domain", r.tunnel),
        ),
        this.button("smart_ip", () =>
          this.navigate("routing", "smart_ip", r.tunnel),
        ),
      ],
      { id: "tunnels", initial: { key: "tunnel" } },
    );
    main.append(el("section", { "data-tunnels": "true" }, tunnelTable));
  }
  importView(main) {
    this.categoryTabs(main);
    main.append(
      el(
        "h3",
        { class: "section-step" },
        icon("import"),
        this.t("csv_load_step"),
      ),
    );
    main.append(
      el("p", {}, this.t("csv_hint")),
      el("code", {}, formats[this.category]),
      el(
        "div",
        {
          class: "file",
          ondragover: (e) => e.preventDefault(),
          ondrop: (e) => {
            e.preventDefault();
            this.file(e.dataTransfer.files[0]);
          },
        },
        this.label(
          "upload",
          el("input", {
            type: "file",
            accept: ".csv,text/csv",
            "aria-label": this.t("upload"),
            onchange: (e) => this.file(e.target.files[0]),
          }),
        ),
      ),
      this.label(
        "csv",
        el("textarea", {
          value: this.csv,
          "data-focus": "csv",
          oninput: (e) => {
            this.invalidate();
            this.csv = e.target.value;
            this.preview = null;
            this.shadowRoot.querySelector("[data-preview]")?.remove();
          },
        }),
      ),
      el(
        "h3",
        { class: "section-step" },
        icon("compare"),
        this.t("csv_preview_step"),
      ),
      el(
        "div",
        { class: "toolbar", "data-dom-key": "importView-toolbar-1" },
        this.selection(
          "mode",
          [
            ["merge", this.t("merge")],
            ["exact", this.t("exact")],
          ],
          (v) => {
            this.invalidate();
            this.mode = v;
            this.preview = null;
            this.render();
          },
          this.mode,
        ),
        this.button(
          "preview",
          () =>
            this.run(async () => {
              this.preview = await this.request("preview", {
                csv: this.csv,
                mode: this.mode,
              });
              this.previewPage = 1;
            }),
          { class: "primary" },
        ),
      ),
    );
    main.append(
      el(
        "h3",
        { class: "section-step" },
        icon("download"),
        this.t("csv_download_step"),
      ),
      el(
        "div",
        { class: "toolbar", "data-dom-key": "importView-toolbar-2" },
        this.button("export_csv", () => this.run(() => this.download())),
        this.button("copy", () => this.copy(this.csv)),
      ),
      el("p", { class: "muted" }, this.t("csv_export_step")),
    );
    if (this.mode === "exact")
      main.append(el("div", { class: "notice" }, this.t("exact_warning")));
    if (this.preview) {
      const target = el("section", { "data-preview": "true" });
      main.append(target);
      this.previewView(target, this.preview);
    }
  }
  recordLabel(record) {
    return Object.entries(record)
      .map(([field, value]) => `${this.t(field)}: ${value}`)
      .join(" · ");
  }
  snapshotMismatch(source) {
    const current = this.data?.diagnostic_snapshot;
    return (
      !!source &&
      (!current ||
        [
          "fingerprint",
          "runtime_fingerprint",
          "configuration_complete",
          "runtime_complete",
        ].some((key) => source[key] !== current[key]))
    );
  }
  clearAudit() {
    clearTimeout(this.auditTimer);
    this.auditTimer = null;
    const id = this.auditId,
      entry = this.auditEntry;
    this.auditId = null;
    this.auditReport = null;
    if (id && entry && this._hass?.user?.is_admin)
      this._hass
        .callWS({
          type: "deeper_smarttunnel/panel",
          action: "audit_cancel",
          entry_id: entry,
          audit_id: id,
        })
        .catch(() => {});
  }
  async startAudit(resources = this.inspectorText) {
    if (["preparing", "running", "verifying"].includes(this.auditReport?.state))
      throw { code: "audit_busy" };
    if (!resources && arguments.length === 0) throw { code: "audit_invalid" };
    this.clearAudit();
    const context = this.context(),
      entry = this.entry;
    const result = await this._hass.callWS({
      type: "deeper_smarttunnel/panel",
      action: "audit_start",
      entry_id: entry,
      resources,
      audit_category: this.auditCategory || "all",
      tunnel: this.auditTunnel || "",
    });
    if (!this.matches(context)) {
      this._hass
        .callWS({
          type: "deeper_smarttunnel/panel",
          action: "audit_cancel",
          entry_id: entry,
          audit_id: result.id,
        })
        .catch(() => {});
      return;
    }
    this.auditId = result.id;
    this.auditEntry = entry;
    this.auditReport = result;
    this.scheduleAudit();
  }
  updateAuditReport(report) {
    const previous = this.auditReport;
    this.auditReport = report;
    if (
      (report.before && !previous?.before) ||
      (report.after && !previous?.after)
    ) {
      // Pull the shared coordinator generation without another AtomOS read.
      void this.pollCache();
    }
    const current = this.shadowRoot.querySelector('[data-ui-region="audit"]');
    if (!current || this.auditEntry !== this.entry || this.view !== "inspector")
      return;
    this.rememberDisclosures();
    const desired = el("section", { "data-ui-region": "audit" });
    this.auditView(desired);
    patchNode(current, desired);
  }
  scheduleAudit() {
    clearTimeout(this.auditTimer);
    this.auditTimer = null;
    if (
      !this.isConnected ||
      this.view !== "inspector" ||
      !this.auditId ||
      this.auditEntry !== this.entry
    )
      return;
    this.auditTimer = setTimeout(async () => {
      const id = this.auditId,
        previous = this.auditReport;
      try {
        if (this.haConnected === false) return;
        const report = await this.request("audit_status", { audit_id: id });
        if (this.auditId === id && this.auditReport === previous) {
          this.updateAuditReport(report);
        }
      } catch (e) {
        if (this.auditId !== id || this.auditReport !== previous) return;
        if (e.code === "audit_expired") this.clearAudit();
        if (!e.stale) this.fail(e);
      } finally {
        this.scheduleAudit();
      }
    }, 1000);
  }
  auditView(main) {
    main.append(
      el("h3", {}, this.t("audit_title")),
      el("p", { class: "notice" }, this.t("audit_boundary")),
    );
    const toolbar = el("div", {
      class: "toolbar",
      "data-dom-key": "audit-controls",
    });
    toolbar.append(
      this.selection(
        "category",
        ["all", "smart_domain", "direct_domain", "smart_ip", "direct_ip"].map(
          (c) => [c, this.t(c)],
        ),
        (v) => {
          this.clearAudit();
          this.auditCategory = v;
          this.render();
        },
        this.auditCategory || "all",
      ),
    );
    toolbar.append(
      this.selection(
        "tunnel",
        [["", this.t("all")], ...(this.data?.tunnels || []).map((t) => [t, t])],
        (v) => {
          this.clearAudit();
          this.auditTunnel = v;
          this.render();
        },
        this.auditTunnel || "",
      ),
    );
    toolbar.append(
      this.button("audit_start", () => this.run(() => this.startAudit())),
      this.button("audit_sample", () => this.run(() => this.startAudit(""))),
    );
    main.append(toolbar);
    if (this.error)
      main.append(el("p", { class: "error", role: "alert" }, this.error));
    const report = this.auditReport;
    if (!report || this.auditEntry !== this.entry) return;
    const active = ["preparing", "running", "verifying"].includes(report.state);
    main.append(
      el(
        "p",
        {
          "data-audit-progress": "",
          role: "status",
          "data-dom-key": "audit-progress",
        },
        `${this.t(report.state)} · ${report.counts.checked}/${report.counts.selected} · ${this.t("audit_batch")} ${report.batch ?? 0}/${report.batch_count ?? 1} · ${this.t("audit_errors")}: ${report.counts.errors} · ${this.t(report.verification)}`,
      ),
    );
    if (report.error)
      main.append(
        el(
          "p",
          { class: "error" },
          report.error === "timeout"
            ? this.t("audit_timeout")
            : translations[this.lang].errors[report.error] || this.t("error"),
        ),
      );
    if (
      report.stale ||
      this.data?.stale ||
      this.haConnected === false ||
      this.cacheError ||
      this.snapshotMismatch(report.before)
    )
      main.append(el("p", { class: "notice" }, this.t("audit_provisional")));
    if (active)
      main.append(
        this.button("audit_cancel", () =>
          this.run(async () => {
            const id = this.auditId;
            const cancelled = await this.request("audit_cancel", {
              audit_id: id,
            });
            if (id === this.auditId) this.auditReport = cancelled;
          }),
        ),
      );
    main.append(
      this.button("audit_export", () =>
        this.run(() =>
          this.download("audit_export", { audit_id: this.auditId }),
        ),
      ),
    );
    main.append(
      el(
        "p",
        { "data-audit-counts": "", "data-dom-key": "audit-counts" },
        Object.entries(report.counts)
          .map(([k, v]) => `${this.t("audit_" + k)}: ${v}`)
          .join(" · "),
      ),
    );
    const coverage = this.disclosure(
      "audit-coverage:" + report.id,
      el("summary", {}, this.t("audit_coverage")),
    );
    coverage.append(
      el(
        "p",
        {},
        `${this.t(report.scope.selection)} · ${this.t("audit_eligible")}: ${report.scope.eligible_resources ?? this.t("unknown")} · ${this.t("audit_exhaustive")}: ${this.t(report.scope.exhaustive ? "yes" : "no")}`,
      ),
    );
    for (const [category, total] of Object.entries(
      report.scope.category_totals,
    ))
      coverage.append(
        el("p", {}, `${this.t(category)}: ${total ?? this.t("unknown")}`),
      );
    for (const [group, total] of Object.entries(
      report.scope.group_totals || {},
    )) {
      const c = report.groups[group] || {
        checked: 0,
        matching: 0,
        mismatching: 0,
        unknown: 0,
        unchecked: 0,
      };
      coverage.append(
        el(
          "p",
          {},
          `${group}: ${c.checked}/${total} · ${this.t("audit_matching")}: ${c.matching} · ${this.t("audit_mismatching")}: ${c.mismatching} · ${this.t("audit_unknown")}: ${c.unknown} · ${this.t("audit_unchecked")}: ${Math.max(0, total - c.checked)}`,
        ),
      );
    }
    coverage.append(
      el(
        "pre",
        {},
        JSON.stringify(
          { before: report.before, after: report.after, error: report.error },
          null,
          2,
        ),
      ),
    );
    main.append(coverage);
    const filters = el("div", {
      class: "toolbar",
      "data-dom-key": "audit-filters",
    });
    filters.append(
      this.label(
        "search",
        el("input", {
          value: this.auditSearch || "",
          "data-focus": "audit-search",
          oninput: (e) => {
            this.auditSearch = e.target.value;
            this.render();
          },
        }),
      ),
    );
    filters.append(
      this.selection(
        "status",
        ["all", "matching", "mismatching", "unknown", "unchecked"].map((s) => [
          s,
          this.t(s),
        ]),
        (v) => {
          this.auditFilter = v;
          this.render();
        },
        this.auditFilter || "all",
      ),
    );
    main.append(filters);
    const rows = report.rows
      .filter(
        (r) =>
          (!this.auditSearch ||
            r.resource.includes(this.auditSearch.trim().toLowerCase())) &&
          (!this.auditFilter ||
            this.auditFilter === "all" ||
            r.state === this.auditFilter),
      )
      .map((r) => ({
        ...r,
        status: this.t(r.state),
        query_tunnel: r.query
          ? `${r.query.tunnel} · ${this.t(r.meaning)}`
          : "—",
        query_time: r.query?.observed_at
          ? new Date(r.query.observed_at).toLocaleString(this.lang)
          : "—",
        _sort: { query_time: r.query?.observed_at },
        expected: r.expected || this.t("unknown"),
        actual_route: this.t("not_observed"),
      }));
    main.append(
      this.table(
        rows,
        [
          "resource",
          "expected",
          "query_tunnel",
          "status",
          "query_time",
          "actual_route",
        ],
        (row) => {
          const details = this.disclosure(
            "audit-row:" + report.id + ":" + row.resource,
            el("summary", {}, this.t("audit_details")),
          );
          if (row.target_differs)
            details.append(el("p", {}, this.t("audit_target_differs")));
          if (row.assignment_missing)
            details.append(el("p", {}, this.t("audit_assignment_missing")));
          const code = row.query?.tunnel;
          const known = report.before?.tunnels?.observations?.find(
            (t) => t.code === code,
          );
          if (known?.country) details.append(this.countryCell(known.country));
          details.append(
            el(
              "pre",
              {},
              JSON.stringify(
                {
                  configuration: row.exact,
                  query: row.query,
                  error: row.error,
                },
                null,
                2,
              ),
            ),
          );
          return [
            details,
            this.button("audit_single", () =>
              this.run(() => this.startAudit(row.resource)),
            ),
          ];
        },
        {
          id: "native-query-audit",
          textActions: true,
          rowAttributes: (r) => ({ "data-audit-resource": r.resource }),
        },
      ),
    );
  }
  inspectorView(main) {
    main.append(el("p", { class: "notice" }, this.t("inspector_boundary")));
    const change = (key, value) => {
      this[key] = value;
      this.invalidate();
      this.error = "";
    };
    main.append(
      this.label(
        "inspector_resources",
        el("textarea", {
          value: this.inspectorText,
          "data-focus": "inspector-text",
          maxlength: 30000,
          oninput: (e) => {
            change("inspectorText", e.target.value);
            this.render();
          },
        }),
      ),
    );
    main.append(
      this.label(
        "inspector_file",
        el("input", {
          type: "file",
          accept: ".txt,text/plain",
          onchange: (e) => {
            const file = e.target.files[0];
            if (!file) return;
            const context = this.context();
            const serial = (this.resourceFile = (this.resourceFile || 0) + 1);
            if (file.size > 30000) {
              this.fail({ code: "inspector_size" });
              return;
            }
            file
              .text()
              .then((text) => {
                if (serial !== this.resourceFile || !this.matches(context))
                  return;
                change("inspectorText", text);
                this.render();
              })
              .catch(() => {
                if (this.matches(context))
                  this.fail({ code: "inspector_invalid" });
              });
          },
        }),
      ),
    );
    main.append(
      this.button("inspect", () =>
        this.run(async () => {
          this.inspection = await this.request("inspect", {
            resources: this.inspectorText,
          });
          this.inspectorPreview = null;
        }),
      ),
    );
    const report = this.inspection;
    if (report) {
      if (
        report.stale ||
        this.data?.stale ||
        this.haConnected === false ||
        this.cacheError ||
        this.snapshotMismatch(report.diagnostic_snapshot)
      )
        main.append(el("p", { class: "notice" }, this.t("stale")));
      main.append(el("p", {}, this.t("inspector_unknown")));
      for (const error of report.errors)
        main.append(
          el(
            "p",
            { class: "error" },
            `${this.t("inspector_invalid_line")}: ${error.line}`,
          ),
        );
      main.append(
        el(
          "p",
          {},
          Object.entries(report.categories)
            .map(
              ([c, status]) =>
                `${this.t(c)}: ${this.t(status === "available" ? "read_success" : status)}`,
            )
            .join(" · "),
        ),
      );
      const rows = report.rows.map((r) => ({
        ...r,
        coverage: this.t(r.coverage),
        status: r.issues.map((k) => this.t(k)).join(" · "),
      }));
      main.append(
        this.table(
          rows,
          ["resource", "coverage", "status"],
          (r) => {
            const details = this.disclosure(
              "inspector-row:" + r.resource,
              el("summary", {}, this.t("audit_details")),
            );
            details.append(
              el("p", {}, this.t("inspector_exact")),
              el("pre", {}, JSON.stringify(r.exact, null, 2)),
            );
            const parent = r.overlaps.filter((o) =>
                r.resource.endsWith("." + o.domain),
              ),
              child = r.overlaps.filter((o) =>
                o.domain?.endsWith("." + r.resource),
              );
            details.append(
              el("p", {}, this.t("audit_parents")),
              el("pre", {}, JSON.stringify(parent, null, 2)),
              el("p", {}, this.t("audit_children")),
              el("pre", {}, JSON.stringify(child, null, 2)),
            );
            details.append(
              el(
                "p",
                {},
                `${this.t("inspector_overlaps")}: ${r.overlap_count}`,
              ),
            );
            if (r.overlaps_truncated)
              details.append(el("p", {}, this.t("inspector_truncated")));
            return [
              details,
              this.button("audit_single", () =>
                this.run(() => this.startAudit(r.resource)),
              ),
            ];
          },
          {
            id: "inspector-compact",
            textActions: true,
            rowAttributes: (r) => ({ "data-resource": r.resource }),
          },
        ),
      );
    }
    const audit = el("section", { "data-ui-region": "audit" });
    this.auditView(audit);
    main.append(audit);
    main.append(
      el("h3", {}, this.t("inspector_merge")),
      el("p", {}, this.t("inspector_scope")),
    );
    const toolbar = el("div", { class: "toolbar", "data-dom-key": "controls" });
    toolbar.append(
      this.selection(
        "category",
        ["smart_domain", "smart_ip"].map((c) => [c, this.t(c)]),
        (value) => {
          change("inspectorCategory", value);
          this.render();
        },
        this.inspectorCategory,
      ),
    );
    const targets = this.data?.merge_targets || [];
    const selectedTarget = targets.find(
      (t) => t.tunnel === this.inspectorTunnel,
    );
    toolbar.append(
      this.selection(
        "tunnel",
        [
          ["", "—"],
          ...targets
            .filter((t) => !["ZZ", "LL"].includes(t.tunnel))
            .map((t) => [
              t.tunnel,
              t.available
                ? `${countryCodes.has(t.country) ? String.fromCodePoint(...[...t.country].map((c) => 127397 + c.charCodeAt(0))) + " " : ""}${this.countryName(t.country)} · ${t.region} · ${t.tunnel}`
                : `${t.tunnel} · ${translations[this.lang].errors[t.error] || this.t("unavailable")}`,
              !t.available,
            ]),
        ],
        (value) => {
          change("inspectorTunnel", value);
          this.render();
        },
        this.inspectorTunnel,
      ),
    );
    if (selectedTarget?.available)
      toolbar.append(
        el(
          "span",
          { "data-target-tuple": "", class: "muted" },
          this.countryCell(selectedTarget.country),
          ` · ${selectedTarget.region} / ${selectedTarget.country} / ${selectedTarget.tunnel}`,
        ),
      );
    main.append(
      el(
        "p",
        { class: "notice", "data-dom-key": "target-diagnostic-boundary" },
        this.t("target_diagnostic_boundary"),
      ),
    );
    if (!targets.some((t) => t.available))
      main.append(
        el(
          "p",
          { class: "notice", "data-dom-key": "target-metadata-missing" },
          this.t("target_refresh_required"),
        ),
      );
    main.append(
      toolbar,
      this.button(
        "inspector_preview",
        () =>
          this.run(async () => {
            this.inspectorPreview = await this.request("inspect_preview", {
              resources: this.inspectorText,
              category: this.inspectorCategory,
              tunnel: this.inspectorTunnel,
            });
            this.previewPage = 1;
          }),
        {
          disabled:
            this.busy ||
            !!this.data?.stale ||
            !this.data?.available ||
            !selectedTarget?.available,
        },
      ),
    );
    if (this.inspectorPreview) {
      if (this.inspectorPreviewFreshness(this.inspectorPreview).stale)
        main.append(
          el(
            "p",
            { class: "notice", "data-preview-stale": "" },
            this.t("stale"),
          ),
        );
      main.append(
        el(
          "p",
          { class: "notice" },
          `${this.t("inspector_excluded")}: ${this.inspectorPreview.excluded} · ${this.t("inspector_conflicts")}: ${this.inspectorPreview.conflicts.length}`,
        ),
      );
      for (const row of this.inspectorPreview.conflicts)
        main.append(
          el(
            "p",
            {},
            `${row.resource}: ${row.issues.map((k) => this.t(k)).join(" · ")}`,
          ),
        );
      this.previewView(main, this.inspectorPreview, false);
    }
  }
  inspectorPreviewFreshness(report, now = Date.now()) {
    const reasons = [];
    if (report.stale) reasons.push("source_stale");
    if (!this.haConnected) reasons.push("ha_transport_unavailable");
    if (this.cacheError) reasons.push("cached_inventory_error");
    if (!this.data?.available || this.data.stale)
      reasons.push("cached_inventory_stale");
    if (report.provenance?.entry_id !== this.entry)
      reasons.push("device_changed");
    if (
      !report.proposal_context ||
      report.proposal_context !== this.data?.proposal_context
    )
      reasons.push("proposal_context_changed");
    const target = this.data?.merge_targets?.find(
      (t) => t.tunnel === report.target_metadata?.tunnel,
    );
    if (!target?.available) reasons.push("target_metadata_unavailable");
    const observed = Date.parse(report.target_metadata?.observed_at);
    const maxAge = report.target_metadata?.max_age_seconds;
    if (
      !Number.isFinite(observed) ||
      !Number.isFinite(maxAge) ||
      maxAge <= 0 ||
      now < observed ||
      now - observed > maxAge * 1000
    )
      reasons.push("target_metadata_expired");
    return {
      stale: reasons.length > 0,
      reasons,
      checked_at: new Date(now).toISOString(),
      scope: "cached_inventory_and_local_clock",
    };
  }
  diagnosticReport(report) {
    if (
      !report.target_metadata ||
      report.provenance?.source !== "coordinator_cache"
    )
      return report;
    const freshness = this.inspectorPreviewFreshness(report);
    return { ...report, stale: freshness.stale, freshness };
  }
  previewView(main, report, showBoundary = true) {
    if (showBoundary && report.export_capabilities?.kind === "diagnostic")
      main.append(
        el(
          "p",
          { class: "notice", "data-dom-key": "diagnostic-export" },
          this.t("target_diagnostic_boundary"),
        ),
      );
    main.append(
      el(
        "div",
        { class: "card" },
        el(
          "div",
          { class: "counts" },
          ["source_count", "target_count"].map((k) =>
            el("span", {}, `${this.t(k)}: ${report[k] ?? "—"}`),
          ),
          Object.entries(report.counts || {}).map(([k, v]) =>
            el("span", {}, `${this.t(k)}: ${v}`),
          ),
        ),
        el(
          "p",
          { class: "muted" },
          `${this.t("created")}: ${report.created ? new Date(report.created).toLocaleString(this.lang) : "—"}`,
        ),
        el(
          "p",
          { class: "muted" },
          `${this.t("fingerprint")}: ${report.fingerprint || "—"}`,
        ),
        this.button("report", () => {
          const diagnostic = this.diagnosticReport(report);
          if (diagnostic !== report) this.render();
          this.save(
            JSON.stringify(
              diagnostic,
              (key, value) =>
                key === "_deeper_smarttunnel_response" ? undefined : value,
              2,
            ),
            "deeper-diff.json",
          );
        }),
      ),
    );
    main.append(
      el(
        "div",
        { class: "tabs" },
        ["additions", "deletions", "changes", "unchanged"].map((k) =>
          this.button(
            k,
            () => {
              this.previewKind = k;
              this.previewPage = 1;
              this.render();
            },
            { "aria-selected": String(this.previewKind === k) },
          ),
        ),
      ),
      this.label(
        "search",
        el("input", {
          value: this.previewSearch,
          "data-focus": "preview-search",
          oninput: (e) => {
            this.previewSearch = e.target.value;
            this.previewPage = 1;
            this.render();
          },
        }),
      ),
    );
    const id = `diff:${this.view}:${this.compareId || "csv"}:${this.compareOther || "current"}:${this.previewKind}`;
    const state = this.tableState(id);
    let rows = (report[this.previewKind] || [])
      .map((r) =>
        Array.isArray(r)
          ? {
              before: this.recordLabel(r[0]),
              after: this.recordLabel(r[1]),
              _sort: { before: r[0], after: r[1] },
            }
          : r,
      )
      .filter((r) =>
        JSON.stringify(r)
          .toLowerCase()
          .includes(this.previewSearch.toLowerCase()),
      );
    rows = this.sortedRows(rows, state);
    const page = rows.slice((this.previewPage - 1) * 50, this.previewPage * 50);
    main.append(
      el(
        "div",
        { class: `card ${this.previewKind}` },
        page.length
          ? this.table(
              page,
              this.previewKind === "changes"
                ? ["before", "after"]
                : Object.keys(page[0]).filter((k) => k !== "_sort"),
              null,
              {
                id,
                state,
                preSorted: true,
                onSort: () => {
                  this.previewPage = 1;
                  this.render();
                },
              },
            )
          : el("p", {}, this.t("empty")),
      ),
      el(
        "div",
        { class: "pager" },
        this.button(
          "previous",
          () => {
            this.previewPage--;
            this.render();
          },
          { disabled: this.previewPage <= 1 },
        ),
        `${this.previewPage} / ${Math.max(1, Math.ceil(rows.length / 50))}`,
        this.button(
          "next",
          () => {
            this.previewPage++;
            this.render();
          },
          { disabled: this.previewPage * 50 >= rows.length },
        ),
      ),
    );
  }
  backupsView(main) {
    main.append(
      el("h3", {}, this.t("csv_category")),
      el("p", { class: "muted" }, this.t(this.category)),
    );
    main.append(
      el("p", { class: "muted" }, this.t("backup_scope")),
      this.button(
        "create_backup",
        () =>
          this.run(async () => {
            await this.request("backup");
            const h = await this.request("backups");
            this.history = h.items;
          }),
        { class: "primary" },
      ),
    );
    main.append(
      this.table(
        this.history.map((row) => ({
          ...row,
          _sort: {
            created: row.created,
            backup_size: row.size,
            status: row.status,
            format: row.format,
            firmware: row.firmware,
          },
          created: row.created
            ? new Date(row.created).toLocaleString(this.lang)
            : this.t("unknown_date"),
          status: this.t(row.status),
          backup_size: this.bytes(row.size),
        })),
        ["created", "format", "status", "backup_size", "firmware"],
        (row) => [
          this.button("view", () =>
            this.run(async () => {
              const r = await this.request("download", {
                backup_id: row.id,
                format: "json",
              });
              this.dialog(
                el(
                  "section",
                  {},
                  el("h3", {}, `ID: ${row.id}`),
                  el(
                    "p",
                    { class: "muted" },
                    `${this.t("fingerprint")}: ${row.fingerprint ?? "—"}`,
                  ),
                  this.table(
                    Object.entries(row.categories || {}).map(([key, data]) => ({
                      category: this.t(key),
                      status:
                        data.status === "available"
                          ? this.t("category_available")
                          : this.t(data.status),
                      count: data.count ?? "—",
                      checksum: data.checksum ?? "—",
                    })),
                    ["category", "status", "count", "checksum"],
                  ),
                  el(
                    "details",
                    {},
                    el("summary", {}, this.t("json_content")),
                    el("pre", {}, r.content),
                  ),
                ),
              );
            }),
          ),
          this.button("download", () =>
            this.run(() =>
              this.download("download", { backup_id: row.id, format: "json" }),
            ),
          ),
          this.button("export_csv", () =>
            this.run(() =>
              this.download("download", { backup_id: row.id, format: "csv" }),
            ),
          ),
          this.button("compare", () => {
            this.invalidate();
            this.compareId = row.id;
            this.comparison = null;
            this.render();
          }),
          this.button("delete", () => this.confirmDelete(row.id)),
        ],
      ),
    );
    this.categoryTabs(main);
    if (this.compareId) {
      main.append(
        el(
          "div",
          { class: "toolbar", "data-dom-key": "backupsView-toolbar-1" },
          this.selection(
            "compare",
            [
              ["", this.t("current")],
              ...this.history
                .filter((r) => r.id !== this.compareId)
                .map((r) => [
                  r.id,
                  `${r.created || "—"} · ${r.id.slice(0, 8)}`,
                ]),
            ],
            (v) => {
              this.invalidate();
              this.compareOther = v;
              this.render();
            },
            this.compareOther || "",
          ),
          this.button("compare", () =>
            this.run(async () => {
              const result = await this.request("compare", {
                backup_id: this.compareId,
                ...(this.compareOther ? { other_id: this.compareOther } : {}),
              });
              this.comparison = result;
              this.previewPage = 1;
            }),
          ),
        ),
      );
    }
    if (this.comparison) {
      const section = this.comparison.sections[this.category];
      if (!section.comparable)
        main.append(el("p", { class: "notice" }, this.t("not_comparable")));
      else
        this.previewView(main, {
          ...section,
          counts: Object.fromEntries(
            ["additions", "deletions", "changes", "unchanged"].map((k) => [
              k,
              section[k].length,
            ]),
          ),
          fingerprint: `${section.before_checksum} → ${section.after_checksum}`,
        });
      main.append(
        el("h3", {}, this.t("tunnels")),
        this.table(
          Object.entries(this.comparison.tunnels).map(([kind, codes]) => ({
            changes: this.t(kind),
            tunnel: codes.join(", ") || "—",
          })),
          ["changes", "tunnel"],
        ),
      );
    }
  }
  settingsView(main) {
    const identity = this.data?.identity;
    if (identity)
      main.append(
        el(
          "section",
          { class: "card", "data-identity": "status" },
          el("h3", {}, this.t("physical_identity")),
          el("p", {}, this.t("identity_" + identity.status)),
          el(
            "p",
            {},
            identity.stale ? this.t("stale") : this.t("identity_observed"),
          ),
          el(
            "p",
            {},
            `${this.t("last_success")}: ${identity.last_verified ? new Date(identity.last_verified).toLocaleString(this.lang) : "—"}`,
          ),
          el("p", { class: "notice" }, this.t("identity_policy")),
        ),
      );
    this.reinitializeView(main, true);
    main.append(el("p", { class: "notice" }, this.t("retention_deferred")));
    main.append(
      el(
        "div",
        { class: "card settings-list" },
        ...Object.entries({
          version: this.version,
          firmware: this.data.firmware,
          last_success: this.data.last_success
            ? new Date(this.data.last_success).toLocaleString(this.lang)
            : "—",
          tls_mode: this.diagnostics?.tls_mode,
          interval_minutes:
            this.diagnostics?.update_interval == null
              ? "—"
              : this.diagnostics.update_interval / 60,
        }).map(([k, v]) =>
          el("p", {}, el("span", {}, this.t(k)), String(v ?? "—")),
        ),
      ),
      el(
        "div",
        { class: "card" },
        this.label(
          "retention",
          el("input", {
            type: "number",
            min: 2,
            max: 200,
            value: this.limit,
            "aria-label": this.t("retention"),
            onchange: (e) => (this.limit = Number(e.target.value)),
          }),
        ),
        el("p", { class: "muted" }, this.t("retention_hint")),
        this.button("save", () =>
          this.run(async () => {
            await this.request("settings", { limit: this.limit });
          }),
        ),
      ),
      el(
        "div",
        { class: "card" },
        el("h3", {}, this.t("category")),
        this.table(
          Object.entries(this.diagnostics?.categories || {}).map(
            ([key, value]) => ({
              category: this.t(key),
              status:
                value.status === "available"
                  ? this.t("category_available")
                  : this.t(value.status),
              error: translations[this.lang].errors[value.error] || "—",
            }),
          ),
          ["category", "status", "error"],
        ),
        el(
          "p",
          {},
          `${this.t("session_recoveries")}: ${this.diagnostics?.session_recoveries ?? 0}`,
        ),
        el(
          "p",
          {},
          `${this.t("error")}: ${translations[this.lang].errors[this.diagnostics?.last_error] || "—"}`,
        ),
      ),
      el(
        "a",
        { href: "/config/integrations/integration/deeper_smarttunnel" },
        this.t("ha_settings"),
      ),
      this.button("diagnostics", () =>
        this.run(async () => {
          const data = await this.request("diagnostics");
          this.save(
            JSON.stringify(
              data,
              (key, value) =>
                key === "_deeper_smarttunnel_response" ? undefined : value,
              2,
            ),
            "deeper-diagnostics.json",
          );
        }),
      ),
    );
  }
  dialog(content) {
    const dialog = el(
      "dialog",
      {},
      content,
      this.button("cancel", () => dialog.close(), { disabled: false }),
    );
    dialog.addEventListener("close", () => dialog.remove());
    this.shadowRoot.append(dialog);
    dialog.showModal();
    return dialog;
  }
  confirmDelete(id) {
    const dialog = this.dialog(el("p", {}, this.t("confirm_delete")));
    dialog.prepend(
      this.button("confirm", () => {
        dialog.close();
        this.run(async () => {
          await this.request("delete", { backup_id: id, confirm: true });
          this.history = (await this.request("backups")).items;
        });
      }),
    );
  }
}
if (!customElements.get("deeper-smarttunnel-panel"))
  customElements.define("deeper-smarttunnel-panel", DeeperSmartTunnelPanel);
