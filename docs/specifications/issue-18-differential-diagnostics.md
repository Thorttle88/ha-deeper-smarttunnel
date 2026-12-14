# Issue #18 — approved research specification

Source: https://github.com/Thorttle88/ha-deeper-smarttunnel/issues/18

updated_at: 2026-12-13T12:47:32Z

Body SHA-256: `3eebdf4e06c1408ad352d40e4fb997b1a7d3f1f63a52dae28cd19c65372eddc3`

## Scope
Investigate a reproducible case where Gemini works in AtomOS Full Route and standalone DPN App but fails in Smart Routing across node selection modes. Do not assume the cause is missing domains. Research-only; no production routing writes or automatic mode switching. No private configuration, actual IPs, account data, HAR or proprietary vendor binaries in the public repository.

## Evidence and hypotheses
Deeper's Sep–Oct 2026 newsletter reports expanded AI-app routing resources in DPN 3.0.8–3.0.9: https://deeper.io/blogs/newsletters/deeper-network-bi-monthly-newsletter-2026-9-01-2026-10-31 . This is vendor evidence, not proof of AtomOS parity. Distinguish browser/Gemini errors from AtomOS import business errors (1060 / DPN.CustomDomain.reachedMax if observed in import); confirm exact source of each error rather than conflating them. Compare built-in/App Relocator/manual Smart/Direct precedence, DNS A/AAAA/CNAME, encrypted DNS, QUIC vs TCP, IPv6, route choice, exit node variability, session/cache effects and rule-capacity/import failures. Review native Smart Route Logs and Query feature, actual vendor API consumers and existing upstream integrations, pin revisions. Do not assume native query reflects actual traffic unless demonstrated.

## Local Codex diagnostic protocol
Use local Windows Codex desktop (Computer Use for native AtomOS UI and DPN App, browser use/DevTools or local scripts for repeatable metadata collection). Cloud environment cannot observe owner's LAN. Owner opens authenticated sessions and performs/explicitly approves any mode or app connection changes individually. Start read-only: inventory, current DPN mode, native routing logs, relevant app assignments, exact error source; record only anonymized metadata. No passwords, cookie extraction, TLS interception, private prompt/response content, arbitrary probing, or unattended network changes. Use isolated test browser profile/test prompt, same client/browser/account conditions where practical, comparable country/exit node, repeated paired trials. Do not run DPN App over an active Full Route unintentionally; document topology and actual route. Compare matched requests by hostname, status/error, timing, protocol, DNS answers and actual route evidence; HTTP status alone does not establish geographic cause. HAR/NetLog/packet captures if specifically authorized, stored locally outside repo, redact secrets and query strings, no public uploads. Prefer metadata-only browser network capture and native routing logs. No automated collection beyond explicitly bounded test window. Stop on unexpected connectivity or auth issues. Restore initial configuration through owner-approved UI actions.

## Deliverables
Research report with anonymized evidence, ranked hypotheses, minimal reproducible experiment and confidence/limitations; distinguish observed vs inferred. Design a reusable local metadata-only differential analyzer (no runtime collector in this issue), candidate resource pack preview and conflict/capacity report; no automatic broad wildcard rules or application of rules. If no local device access, deliver protocol and scripts/design for owner execution, do not claim hardware results. Link #8 resource pack research and #6 tunnel research. Follow AGENTS.md and GitHub workflow, use separate branch/PR, no merge/release/tag, no runtime changes without separate approval. Public artifacts synthetic or anonymized only.

Execution note: current executor is Linux Cloud; Windows/LAN access unavailable. Use the explicitly permitted protocol/scripts fallback; no hardware findings claimed. PR #17 and roadmap PR #19 remain separate and unmerged.
