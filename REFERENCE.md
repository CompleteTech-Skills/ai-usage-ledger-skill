# AI Usage Ledger Skill

<p align="center">
  <img src="assets/logo.png" alt="CompleteTech LLC logo" width="260">
</p>

A CompleteTech LLC skill for compiling every locally recorded AI coding-agent call into one priced, account-attributed, validated ledger, kept append-only in SQLite, JSON or CSV, and rendered as a branded light/dark dashboard, a research-grade study package and fifteen ledger documents (statements, memos, briefs, billing evidence) in Markdown, HTML, PDF and DOCX. Onboard once; refresh by hand or on a schedule; keep the raw logs if you want them; anonymise for publication; ask it anything specific afterwards.

## About

Part of the CompleteTech LLC agentic services skill library. Where the `agentic-*` skills produce client-facing documents, this skill produces the evidence behind them: how much agent work happened, on which accounts, what it would have cost at list price, and what the cache and the subscriptions saved.

## OpenClaw / ClawHub Metadata

- Skill key: `ai-usage-ledger`
- The skill version is recorded in [SKILL.md](SKILL.md).
- Homepage: https://github.com/CompleteTech-Skills/ai-usage-ledger-skill
- README: https://github.com/CompleteTech-Skills/ai-usage-ledger-skill#readme
- Runtime binaries: `python3`
- The core ledger uses the Python standard library. See [requirements.txt](requirements.txt) for quality tools and optional PDF, DOCX and PNG dependencies, including `pillow==13.0.0` for image previews.
- Intended registry/discovery tags: `latest`, `complete-tech`, `codex-skill`, `claude-code`, `codex`, `token-usage`, `cost-analysis`, `observability`, `ledger`, `dashboard`, `pdf`, `anonymization`
- License: repository code, templates, and documentation use MIT; published by CompleteTech on ClawHub.
- Brand assets: CompleteTech LLC names, logos, seals, and brand assets are reserved; see `BRAND_ASSETS.md`.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).

```mermaid
flowchart LR
  O[Disclosure and onboarding<br/>brand, theme, store, scope] --> P[(Preferences<br/>config.json + store)]
  A[Detect approved local roots<br/>Add named SSH hosts] --> B[Manifest, pricing, accounts draft]
  P --> A
  B --> C[Scan approved roots]
  C --> S[(Append-only store<br/>SQLite / JSON / CSV)]
  S --> D[Merge, price, attribute]
  D --> E{Validated?}
  E -->|No| F[Fix rules, run --no-scan]
  F --> D
  E -->|Yes| G[Dashboard, study package, ledger documents]
  G --> H[Anonymise and review<br/>before sharing]
  T[Scheduled refresh<br/>Task Scheduler / cron] --> I{Consent still matches?}
  I -->|Yes| C
  I -->|No| J[Stop and request review]
  classDef source fill:#eef6ff,stroke:#3778c2,color:#102a43;
  classDef gate fill:#fff7e6,stroke:#c97a12,color:#3d2600;
  classDef output fill:#eefaf0,stroke:#2f8f46,color:#12351d;
  classDef store fill:#f3eefc,stroke:#6b46c1,color:#2a1a4d;
  class O,A,B,C,D source;
  class E,I gate;
  class F,G,H,J output;
  class P,S,T store;
```

## What It Does

- Onboards once: brand, theme, storage backend, working directory and timezone are asked on first use (or passed as flags by an agent), stored, and never asked again; `reinit` starts over and keeps the old store.
- Drafts per-host account placeholders. Operators can supply a sanitised claims file or edit the private account registry. Identifiable labels require separate approval. The ledger does not inspect consumer login files.
- Detects current-profile logs on Windows, macOS and Linux, including environment overrides and editor storage. Other profiles, drives and WSL distros require explicit opt-ins. SSH scans are limited to named, authorised hosts.
- Keeps an append-only ledger in SQLite, JSON (JSONL) or CSV with stable per-call ids, so re-running never double counts and the history survives the tools' own log retention.
- Stores a refresh preference at onboarding. Only a separate, confirmed `schedule install` registers a task with Task Scheduler or cron.
- Renders fifteen ledger documents from a catalog with a machine-readable index: executive summary, monthly statement, quarterly review, account statement, subscription memo, renewal recommendation, cache brief, budget forecast, project allocation, billing evidence, model mix, tool adoption, host inventory, data-quality note and correction notice, as Markdown, themed HTML, PDF and DOCX.
- Anonymises for publication: salted pseudonyms for hosts, sessions, projects and accounts; paths, prompts and identities removed; a private map kept for the owner.
- Archives the raw log files themselves when asked at onboarding: every file the scanners read, from any tool on any host kind (local, other drive, WSL, SSH), gzip by default, indexed, append-only, with `grep` and `restore`; the transcripts outlive the tools' retention windows.
- Answers detailed questions from the accumulated store: thirty presets (per day, week, month, tool, host, model, project, account, plan, session, prompt text, cache, first and last use), free read-only SQL, and regex search inside the archived logs, with date, tool, host, account, model and project filters and table / CSV / JSON output. Prompt text is stored only after an explicit opt-in (`prompts.capture=y`); by default the ledger keeps counts and tokens, and `query prompts` says so.
- Parses Claude Code / Agent SDK, Codex CLI / Desktop / VS Code, GitHub Copilot CLI, Gemini CLI, Qwen Code, opencode, OpenClaw, pi, Cline / Roo Code / Kilo Code, aider, Kimi Code CLI, Mistral Vibe and Continue with dedicated parsers, and any other JSON-logging tool through a generic usage sniffer.
- De-duplicates streamed turns and Codex fork replay (the copy of a parent's history that every spawned thread carries), which otherwise inflates totals by an order of magnitude.
- Prices every call at list API rates by token class, computes cache savings, and compares each subscription account with its API-equivalent using the billing plan Codex stamps on each call.
- Validates against the tools' own counters and states confidence per finding and per attribution rule.
- Renders a themed, brandable dashboard and a dated, checksummed study package with a machine-readable ledger.

## Contents

- `SKILL.md` - operating instructions, validation checks and boundaries.
- `scripts/ledger.py` - `init` / `run` / `status` / `export` / `reinit`: onboarding, remembered preferences, append-only refresh.
- `scripts/detect_hosts.py` discovers approved local roots and drafts an account registry from placeholders or explicitly supplied claims.
- `scripts/ledger_store.py` - the append-only store (SQLite, JSON, CSV) with stable ids, prefs, run history and exports.
- `scripts/run_pipeline.py` - one command from raw logs to the packaged ledger (used by `ledger.py`; works alone with a manifest).
- `scripts/render_ledger_doc.py`, `scripts/render_pdf.py` - the document template system: catalog listing, placeholder filling from the ledger, Markdown / HTML / PDF / DOCX output.
- `scripts/anonymize.py` - pseudonymise a ledger for publication.
- `scripts/schedule.py` - Task Scheduler / cron entry for the scheduled refresh.
- `scripts/ledger_archive.py` - raw-log archive (status, list, grep, restore).
- `scripts/ledger_query.py` - the question layer over the store and the archive.
- `scripts/compile_ai_logs.py` - `scan` (14 parsers plus a generic sniffer) and `report` (merge, price, attribute).
- `scripts/analyze_events.py` - distributions, time of day, concentration, validation, sensitivity.
- `scripts/build_dashboard.py`, `scripts/build_report.py` - branded dashboard and study renderers.
- `scripts/validate_quality.py` - lint, parse, diagram, smoke, fixture and ClawHub bundle gates.
- `templates/` - manifest, pricing sheet, account and report-config examples.
- `examples/` - a workstation manifest and the CompleteTech brand preset.
- `references/` contains the harness and runtime catalog, log formats, discovery and account attribution, pitfalls, harness notes and the ledger document catalog. The machine-readable index is `assets/template-index.json`.
- `requirements.txt` - quality-validator dependencies plus the optional libraries for branded PDF / DOCX rendering.
- `tests/make_fixtures.py` - synthetic logs and totals check for every parser.
- `tests/test_store.py` - backend de-duplication, non-interactive onboarding and a double `ledger.py run` on the fixtures.

## Quick Start

Before first onboarding and before adding a new opt-in, relay the **Before You Start** table from [SKILL.md](SKILL.md). Confirm the permitted scope and review the detected roots and account draft before the first scan.

```bash
python3 tests/make_fixtures.py             # must print ALL OK (the pipeline is standard library only)
python3 scripts/ledger.py init             # choose the brand, theme, storage and authorised scope
python3 scripts/ledger.py run              # scan, append new calls, rebuild dashboard and study; repeat any time
python3 scripts/ledger.py status
python3 scripts/ledger.py doc --list       # ledger documents; render one with --template <id> [--pdf --docx]
python3 scripts/ledger.py run --anonymize  # prepare a copy for privacy review under <workdir>/anonymized/
python3 scripts/ledger.py schedule status  # check for a separately registered schedule
python3 scripts/ledger.py query --presets  # then e.g. query by-project --since 2026-08-01 --tool codex
python3 scripts/ledger.py archive status   # the raw-log archive, if enabled at onboarding
```

From an agent or CI, skip the prompts: `python3 scripts/ledger.py init --yes --set brand.name=Acme --set store.kind=json`. Preferences live in `~/.ai-usage-ledger/config.json` (override with `AI_USAGE_LEDGER_HOME`); review the generated `accounts.json` there before trusting the per-account tables. `python3 scripts/ledger.py reinit` starts over and keeps the previous store beside the new one.

For a one-off run without a store, prepare a private, reviewed manifest and account registry using the [workstation example](examples/README.md). Remove all unapproved roots, distros and hosts. The sample also shows how to choose an approved report configuration.

```bash
python3 scripts/run_pipeline.py --manifest /path/to/private/manifest.workstation.json
```

Rendered figures are API-equivalents at list price, not invoices. Attribution rules below high confidence are listed in the study; challenge those first.

## Example

![Dashboard preview](assets/examples/example.png)

[Onboarding transcript](assets/examples/example-onboarding.md) · [Study (Markdown)](assets/examples/example.md) · [HTML dashboard](assets/examples/example.html) · [HTML study](assets/examples/example-study.html) · [Executive summary Markdown](assets/examples/example-executive-summary.md) · [Document preview](assets/examples/example-document.png)

**Study and executive summary: synthetic fixture data across ten tools**

- Ten parsers exercised on generated logs, including a forked Codex thread whose replayed history is dropped.
- Per-account subscription versus API-equivalent, usage-based spend, and cache savings tables.
- Validation, distributions, time-of-day and concentration sections with confidence levels.
- The executive summary document rendered from the same ledger with the CompleteTech letterhead, in PDF and DOCX.
- A first-run onboarding transcript (`example-onboarding.md`) showing every question, the detection output and the saved preferences, generated by `tests/make_onboarding_example.py` on a synthetic machine.

![Executive summary preview](assets/examples/example-document.png)

To reproduce the PDF and DOCX from the checked-in summary, install the optional renderers in `requirements.txt` and run the command below. The repository keeps the source and PNG preview so the security scan can inspect the full package. The Quality workflow builds both document formats on every change.

```bash
python3 scripts/render_pdf.py --markdown assets/examples/example-executive-summary.md \
  --logo assets/logo.png --title 'Agent usage: executive summary' --date 2026-09-09 \
  --doc-type 'REPORTING · SUMMARY' \
  --footer 'CompleteTech LLC · Innovation at Every Integration · complete.tech · API-equivalent figures at list price, not an invoice' \
  --out tests/out/preview/example.pdf --docx tests/out/preview/example.docx \
  --png tests/out/preview/example-document.png
```

To regenerate the study and executive summary from synthetic logs, run the full fixture pipeline.

```bash
python3 tests/make_fixtures.py
python3 scripts/run_pipeline.py --manifest examples/manifest.fixtures.json
python3 scripts/render_ledger_doc.py --template executive-summary \
  --compiled tests/out/pipeline/compiled --report-config examples/report_config.completetech.json \
  --var prepared_for="Finance" --out tests/out/pipeline/example-executive-summary.md --pdf --docx --png
```

The committed examples use synthetic fixture data only; no real account or transcript is included.

## Branding Assets

`assets/logo.png` is the CompleteTech LLC logo used on the dashboard and study headers, on the HTML band of every ledger document, and in the PDF / DOCX letterhead, whenever the `completetech` preset is selected. Out of the box the skill renders neutral, unbranded pages. `examples/report_config.completetech.json` carries the palette (`#1E3A8A` accent, `#0F172A` ink, `#EEF2FF` soft accent, `#64748B` muted, `#E2E8F0` border, `#F8FAFC` zebra), eyebrow, tagline and footer used across the skill library; onboarding offers these as defaults and stores whatever the operator answers instead. Both pages render in light, dark and system themes with a persisted toggle, starting from the theme chosen at onboarding. They are self-contained: the logo is inlined, fonts fall back to locally installed faces or the system stack, and nothing is fetched from the network.

## Data Collected

- Read: agent transcripts, session logs and the tools' own counters and databases in your own profile (`~/.claude`, `~/.codex`, `~/.copilot`, IDE `globalStorage` and the other roots in `references/harness-catalog.md`); other profiles and drives, WSL distros and SSH hosts only when you enable `detect.all_profiles` / `detect.wsl` or name the host, and only where you own the data or are authorised to audit it. Nothing is modified and nothing needs elevation.
- The owner-only ledger retains timestamps, models, token counts, list prices, host and project paths, session IDs and account labels. It lives in `~/.ai-usage-ledger/`. The working directory holds the generated tables, dashboard, study and documents.
- The operator separately approves prompt text (`prompts.capture`), a sanitised account file (`accounts.claims_path`), email addresses and organisation names (`accounts.identifiable`), raw-log archival (`archive.raw_logs`) and scheduled refresh (`schedule install`). All default off.
- Sharing: build the anonymised copy (`ledger.py run --anonymize`, `doc --anonymize`) and run `ledger.py publish-check <dir>` before anything leaves the machine; it flags e-mails, account ids, organisation and host names and credential references.
- Removal: `ledger.py schedule remove`, then delete `~/.ai-usage-ledger/` and the generated directories under the working directory; `ledger.py reinit` starts a fresh configuration and keeps the previous store beside it. The full operator disclosure the agent relays before onboarding is the **Before You Start** table in `SKILL.md`.

## Security Model

- Configuration files (manifest, config, accounts, pricing, report config) are trusted input that names hosts to reach and text to render; keep them owner-writable (the scripts warn otherwise).
- No shell is ever handed a string: local commands are argument lists, the CSV merge sort is Python, and every word sent to an SSH or WSL shell is validated against a strict grammar and quoted (`scripts/safety.py`).
- Persistence is never registered by onboarding or by a configuration key: `schedule install` shows the wrapper, the hosts and roots it will read, the archive and anonymise flags, the output directories and the storage used so far, then needs a typed confirmation (a second one for high-impact schedules) or an operator-written consent record tied to a hash of that exact configuration; `--expires` makes the entry remove itself; `schedule remove` is printed everywhere it matters.
- The scheduler wrapper carries fixed flags only, is written with mode 0700 on POSIX, and its contents are printed before anything is registered.
- Branding is HTML-escaped and validated; logos are inlined from local files; generated pages carry a Content-Security-Policy and load nothing from the network unless `allow_external_resources` is set.
- Reports are neutral unless the operator chooses branding (a preset must be selected explicitly); an unconfigured `run` refuses rather than onboarding with defaults.
- Everything the ledger keeps about its owner (config, store, archive, logs, anonymisation map) is created owner-only, and a config file others can edit is refused.
- The raw-log archive validates host names and source paths, keeps every destination inside its root, and reaches SSH hosts with fixed commands fed a NUL-delimited file list.
- Account attribution uses per-host placeholders, operator-supplied rules or a private `.claims.json` file. See the [discovery guide](references/discovery.md#account-attribution-without-login-files) for the approved fields. Keep `accounts.json` owner-only. Study packages omit that file unless explicitly requested. Account labels and rule text can still appear in reports, so always check an anonymised copy before sharing it.
- `tests/test_security.py` keeps these properties under regression; the ClawHub audit findings for 1.5.0 and 1.5.1 are addressed in 1.5.1 and 1.5.2.

## Brand Notes

Use a direct, concrete, low-hype tone. Present figures as measured evidence with stated confidence: what was scanned, what was excluded, which rules are inferred. Do not present API-equivalents as invoices, do not smooth over corrections, and do not quote vendor dashboards that include replayed history as independent confirmation.

## Runtime Permissions

| Capability | Boundary |
|---|---|
| Files read | Approved agent transcripts, tool databases and counters, explicitly selected account claims, configuration, bundled templates, references and `assets/logo.png` |
| Files written | `~/.ai-usage-ledger/` (config, store, generated manifest, accounts, pricing, report config, private anonymisation map, scheduler wrapper and logs, and the raw-log archive when enabled); `scans/`, `compiled/`, `store-export/`, `reports/`, `anonymized/`, `documents/` under the chosen `workdir`; test fixtures during the test suites. |
| Local commands | `python3` scripts; `wsl.exe -l -q` during detection; `wsl.exe`, `ssh`, `scp` only for hosts in the manifest; `schtasks` / `crontab` only for `schedule install|remove`. |
| Not required | Outbound network access, credential use, persistence, privilege escalation, destructive file operations, background services. |

## License

Code, templates, and documentation are licensed under the MIT License. CompleteTech LLC names, logos, seals, and brand assets are reserved and are not licensed for reuse except to identify this project. See `LICENSE` and `BRAND_ASSETS.md`.

## Network Boundary

Local collection requires no network. WSL scans run only for approved distros. SSH uploads the scanner to named hosts and returns scan results, configured counters and any requested archive data. Generated pages block network loads by default. When the operator opts into `branding.allow_external_resources`, the viewing browser may fetch a remote logo or Google Fonts stylesheet.
