# Issue #18 — Gemini differential routing research

Research date: 2026-12-14. The initial cloud study was followed by a bounded
read-only Windows session. The diagnostic scripts do not change modes, DPN App connections, routing rules or device settings.

## Local observations (Smart and Full)

- AtomOS 2.0.7.h2 Dashboard showed Smart Routing in Virtual Wire mode. The AI
  filter in App Relocator displayed only ChatGPT. This does not establish
  Gemini coverage in the built-in rules.
- Edge InPrivate reached the signed-out Gemini app and displayed its composer.
  After a neutral arithmetic prompt the Gemini UI displayed a regional
  availability error (1060). Loading the page alone missed this failure.
  Smart Route Logs showed a US route for gemini.google.com during the session.
  There was no request ID correlation or independent exit measurement.
- After the owner switched to Full Routing, the AtomOS UI showed a US
  tunnel. The same arithmetic prompt in the same signed-out Edge InPrivate
  window produced the same Gemini regional error (1060). One trial per mode
  did not reproduce the reported Full success. The session was reused,
  connections may have persisted and the effective exit was not verified.
  No DPN App comparison was performed. No rule changes are justified by this pair.
- In Smart, Windows reported two IPv4 and zero IPv6 default routes. The system DNS A
  query returned eight records. The AAAA query failed and a targeted retry
  returned RCODE_REFUSED. Browser DNS and the source of the refusal are unknown.
- The first baseline treated a missing IPv6 default as a failed inventory.
  A second run with the same study ID also hit a Windows privilege error while
  applying the folder ACL. Both cases now have a regression check.

Requirements: [revisioned specification](../../specifications/issue-18-differential-diagnostics.md).
Related: [#6 DPN/tunnels](../../DPN_TUNNELS.md), [#8 resource packs](../../RESOURCE_PACKS_DESIGN.md).
Branch starts from main f281b93, independent of unmerged PR #17 and roadmap PR #19.
No integration runtime/version changes. MIT original scripts; vendor code/binaries
are not copied. Detailed source revision/hash evidence: [sources.json](sources.json).

## What is established, reported and unknown

| Finding | Evidence level | Limit |
| --- | --- | --- |
| Gemini fails Smart but works Full/App | Owner's Issue description | Both Smart and Full failed in this session. App untested |
| DPN App 3.0.8–3.0.9 expanded AI resources, including Gemini | Deeper newsletter, fetched HTTP 200 on research date, SHA recorded | Vendor statement, not proof of AtomOS parity or the cause of this case |
| Newsletter also describes parallel probing/CDN fallback/cached entry points and unified Smart Route/new tunnel configuration sources | Same vendor article | App transport/entry infrastructure can differ; does not prove which feature affects Gemini |
| Native Query consumer uses GET `/api/smartRoute/getRoutingRecord/{domain|ip}` with `params.routingAddress` | Vendor index.DstDD4yz.js in pinned research repository | No device request executed. Consumes domain/ip/tunnelCode/blocked; ZZ displayed as routing-not-found, not geography |
| Smart Route Logs consumer polls GET `/api/inform` and reads arrays `rgn` and `app` | Vendor index.Dr-ktp7K.js: rgn → Domain/IP relocation; app → Application relocation; renders message text | Not a lossless per-request trace. No correlation/time/completeness contract established |
| Native imports branch on response status `reachedMax`, imported count and domain translation `DPN.CustomDomain.reachedMax` | Domain/IP vendor consumers, hashes recorded | Not a demonstrated 1000/1024 capacity, and not a Gemini/browser error |
| 1060 after submission | Observed in Gemini UI | Regional availability message. No AtomOS import involved. The specific signal used for region determination is unknown |
| Manual Smart/Direct, built-in/App Relocator, ACL precedence | Unresolved, #8 already records uncertainty | No priority rule inferred from labels or one Query result |

Primary upstream HEADs remain eneasz 9454b57d9a044a2a9af484d38e6c60e622bdaea8
and lReDragol 0e13ea9c08257cd63b5576e713e0fcec4e5aecd0. Re-read actual Query,
logs and import consumers, not only READMEs. Existing upstream code/tests/licenses
and previous evidence remain in UPSTREAM_RESEARCH.md. Official knowledge-base
Markdown re-fetches failed HTTP access in this environment; cached previously
retrieved Query text is secondary dated evidence, not claimed freshly retrieved.
Deeper Tools is attribution retained/reference only, no code/list reused.

## Hypotheses ranked by next discriminating test, not probability

All case-specific confidence is **unresolved** until matched trials exist.

| Order | Hypothesis | Distinguishing observation / falsification |
| --- | --- | --- |
| 1 | Comparison is confounded by App-over-Full stacking, different exit/session/client | Establish topology and repeated same-condition pairs; saved Full target/country is not measured exit. If conditions remain unmatched, do not choose a root cause |
| 2 | DNS A/AAAA/CNAME, browser encrypted DNS or IPv6 path differ | Compare system DNS aliases and browser resolver setting; inspect protocol/family and time-correlated native logs. System Resolve-DnsName does not measure browser DoH or actual browser lookup |
| 3 | QUIC/UDP path differs from TCP | First observe h3/h2 and error timing. Separately approved test browser profile with QUIC variation, one factor at a time; never silently change production flags or disable IPv6 adapter |
| 4 | Built-in/App/manual/Direct/ACL selection differs | Record relevant assignments/conflicts read-only; correlate exact request host and log/query evidence. No blanket domain addition or precedence assumption |
| 5 | Exit/node reputation, region/ASN or churn | Repeated matched exits if independently measurable. HTTP 403/200 alone cannot establish geography; country code does not establish exit identity or health |
| 6 | Authentication/cache/session state | Same isolated profile/account and neutral test action; paired A/B/A trials. Stop at auth/captcha/security problems; do not clear production sessions/cache automatically |
| 7 | Rule/import capacity or partial import | Only if actual import provenance/status exists. Preserve legacy files, counts/checksums/completeness; no import performed merely to test a limit |

Missing domains remains a hypothesis within #4, not the default diagnosis.
Observing a dependency does not establish ownership/necessity: auth/CDN/background
traffic can be shared. No broad Google wildcard or permanent resolved-IP rules.

## Minimal reproducible experiment and stop rules

1. Owner opens native AtomOS and the isolated browser profile locally, authenticates
   personally; no credentials/cookies are read/exported. Record current mode,
   kill-switch/ACL/DoH settings, node-selection mode, app connection state, topology,
   versions and anonymous counts/statuses. Do not inspect unrelated app data.
2. Current mode only: up to two neutral, identical owner-approved Gemini actions,
   one 120-second metadata window each. Record exact failure source separately:
   browser UI/network transport vs native import business error. No private prompt,
   response, headers, body, query string or account identifier in evidence.
3. Read native Smart Route Logs relevant to that window and Query for only the
   observed host(s); a matching Query is a candidate lookup, not packet-route proof.
   Keep log contents locally; publicly record only categorized outcomes/aliases.
4. Prepare the next trial with the owner: name initial/target mode, tunnel/exit
   constraints, DPN App state, expected connectivity impact, window and return action.
   **Wait for approval for that individual mode/app connection change.** Do not
   assume permission for Regular→Random/Domain/RR, QUIC/DoH/profile flags or a restore.
5. Proposed comparison: Smart A → approved Full B → separately approved Smart A;
   then separately approved App-only C with hardware DPN not unintentionally Full.
   If isolating App needs another hardware change, ask separately. No automatic
   mode switching in scripts. At most three repeated paired blocks after approval.
6. Compare matched host alias + manually assigned action step, same condition and
   measured exit where available. Endpoint path is intentionally not captured;
   a same host/step is not proof of identical requests. Record missing/multiple
   requests and background traffic, not guessed deletions/missing domains.
7. Stop on unexpected connectivity loss, authentication/captcha, unplanned mode
   change, uncertain topology, excessive DNS errors or window expiration. Do not
   retry mutating calls. Restore initial state only via owner-approved UI action,
   then verify mode/app state/connection and report remaining differences.

No cloud probing of 34.34.34.34/11.22.33.44 or owner LAN is attempted. No TLS
interception, system proxy, cookie extraction, packet capture, HAR or NetLog here.
A later HAR/NetLog/capture requires specific approval and local-only retention
outside repo, with separate redaction review before any derived public evidence.

## Local Windows read-only commands

A successful route table read reports zero for a missing default route in either family. A failed read reports unavailable. Counts do not identify the route used by a browser request.

Review scripts first. In a local PowerShell, from the repository:

```powershell
$study = [Guid]::NewGuid().ToString('N')
./scripts/research/Get-ReadOnlyBaseline.ps1 -StudyId $study
# Only after choosing at most eight exact public DNS names observed in the test:
# ./scripts/research/Get-ReadOnlyBaseline.ps1 -StudyId $study -Phase smart -ResolveDns -DnsHosts @('owner-approved-host')
```

Default: no DNS queries; reads default-route counts only, never addresses/adapter
names/credentials. `Phase` is explicitly owner-declared, never measured AtomOS mode.
Optional DNS performs one A and AAAA lookup per supplied ASCII FQDN (max eight),
retains CNAME aliases/TTLs, QuickTimeout and a 120s loop budget (an already-running
OS DNS call is not hard-cancelled). No continuous capture or background process.
A query uses the OS resolver; do not infer browser DoH, route or exit from it.

Outputs/key stay in protected `%LOCALAPPDATA%\DeeperSmartTunnelResearch\Issue18\<study>`;
repository output is rejected. Same StudyId reuses a random 32-byte HMAC key across
phases. Host/IP/CNAME tokens are stable only within that study, not plain hashes.
No raw mapping/IP/hostname is persisted by the script. Do not upload the key/folder.
Keep a separate private owner worksheet mapping trial/condition/step aliases.
Before publication review timestamps, counts and correlation risk too; anonymized
is not a guarantee against all reidentification. Local retention/deletion is the
owner's decision after analysis, not an unattended cleanup task.

Browser metadata collection is **manual and bounded**, not an extension/CDP runtime
collector in this task: DevTools Network columns Domain, Status, Protocol, Time
and the relevant native log window. Remote address, if examined, stays local and
is only the peer, not necessarily the final DPN exit. Do not copy URLs/headers/
bodies; do not publicly screenshot DevTools or authenticated AtomOS. Tool-assisted
local Computer/Browser Use must obey the same boundary and approve each change.

## Offline analyzer and resource-pack preview

`compare_trials.py` accepts only metadata schema 1 illustrated by
[synthetic-trials.json](synthetic-trials.json). `host` and optional `exit` are 64-hex
HMAC aliases; `exit` is null until independently measured, never a DNS-answer or
saved-tunnel substitute. `condition` encodes an owner-verified invariant worksheet;
mode is declared, topology enum controls stacking flags, per-host `R1` step is
manually matched. Exact keys/enums/counts/ranges required; reject raw URL/account/
cookie fields, duplicate JSON keys/IDs/steps, >1MB, >30 trials or >200 rows/trial.
A malformed input prints only a generic error, never private content/path.

```powershell
python scripts/research/compare_trials.py docs/research/issue18/synthetic-trials.json "$env:TEMP\issue18-synthetic-diff.json"
```

Python 3.14 is the tested project version. Output is create-new (no overwrite).
Tool is offline; no network/AtomOS requests, no automatic candidate acceptance or
causal inference. A successful HTTP status is not Gemini application success.
Outputs differences/confounders/unmatched counts, explicitly labels Query-only
route evidence, and never generates Apply. PS baseline DNS JSON is a separate
companion artifact, **not** directly the trial schema; manual annotation required.

[Candidate/conflict/capacity preview](candidate-preview.json) is a design example,
not an importable HA pack, endpoint call or production recommendation. There are
**zero observed candidates** and capacity/precedence are unknown. After approved
trials, inspect exact-host candidates privately, map aliases deliberately and use
existing #8 provenance/licensing/ownership design. Native App assignments and ACL
may conflict even if four manual categories do not. A known current count does not
prove headroom, and complete:true backup covers four lists, not all mechanisms.

## Verification and remaining work

Synthetic offline unit tests cover privacy/schema/duplicates/bounds/confounders;
Windows CI parses and executes the no-DNS baseline on an isolated Windows runner
under Windows PowerShell and PowerShell 7, verifies protected output and rejected
DNS inputs. This validates script mechanics, not owner hardware/DNS/browser/app.
Final CI links/results are recorded in the research PR. Existing integration CI
is preserved; custom_components and version are unchanged.

Remaining work requires matched Smart/Full/App trials with individual owner
approval and a concrete return plan for each change. No root cause, route
priority, Gemini pack completeness or capacity limit has been established.
