# Ledger commands and outputs

Start with [Before You Start](../SKILL.md#before-you-start). Run these commands from the installed skill root. Commands in the next tables follow `python3 scripts/ledger.py`. Check `--help` before supplying options. Where a command takes a path, replace the example with an approved path.

## Setup and refresh

| Command | What it does |
|---|---|
| `init` | Asks the onboarding questions, detects roots and drafts private settings. |
| `init --yes --set brand.name=Acme --set store.kind=sqlite` | Applies previously agreed answers without a terminal. Repeat `--set` per preference. Unguided defaults select neutral branding. |
| `status` | Shows the active ledger, stored counts, archive settings, schedule and recent log entries. Keep the output private. |
| `run` | Scans approved roots, appends new calls, refreshes the dashboard and study. |
| `run --hosts workstation --tools codex,claude-code` | Limits the scan by manifest host and tool. Use `--skip-tools` to omit selected tools or `--no-detect` to retain a reviewed manifest. This does not remove historical records. |
| `run --no-scan` | Rebuilds reports from the store after correcting rules or prices. |
| `run --low-storage` | Compiles directly from the store for this run. Combine with `--no-scan --no-detect` to reuse the current scans and manifest or `--anonymize` for a second, pseudonymised report. |
| `export --table events --format csv --out events.csv` | Exports events, sessions or authorised prompts. Formats include CSV, JSON and JSONL. Choose a new, private output path. |
| `run --anonymize` | Also prepares a separate anonymised copy. Add `--no-scan` when a refresh is unnecessary. |
| `publish-check <directory>` | Checks an output path for identifying details. Accepts individual files, ZIP, DOCX and PDF. Add `--term` for other private markers. Findings require review. |
| `reinit` | Starts a fresh configuration and sets the former store aside with a timestamp. Obtain explicit authorisation before this change. |

For a one-off pipeline without a durable store, run `python3 scripts/run_pipeline.py --manifest <approved-manifest>`. Limit its stages with `--only report,analyze,build` when scan outputs already exist. The [onboarding instructions](../SKILL.md#prerequisites) link to a synthetic demonstration.

### Rebuilding with less disk space

```bash
python3 scripts/ledger.py run --no-scan --no-detect --low-storage
```

The compiler reads timestamp-ordered events from the store, skips the JSONL exports and writes the final CSV without a disk sort. The dashboard, study, ZIP, `compiled/all_events.csv`, session tables and authorised prompt outputs remain available. The anonymised build also skips exports and excludes prompts. Capture, archive and retention settings stay unchanged.

Each report is built in a private directory in its working directory. Allow space for the new report alongside the old one. If replacing files fails or is interrupted, the ledger tries to restore the previous files. A forced stop or failed rollback can leave private `.ledger-report-*-previous/` directories with originals. Preserve these for recovery and verify the reports before reuse.

This one-run option is unavailable in scheduled wrappers. Existing `store-export/` files remain untouched and may be stale. Omit `--low-storage` to refresh them, or use `python3 scripts/ledger.py export --table events --format jsonl --out <new-private-file>` for a separate persistent export. Give concurrent runs separate ledger homes and working directories.

## Preferences

Settings persist in the ledger home and are mirrored to the store. Review existing values when enabling, withdrawing or changing a preference. Reducing future collection leaves previously stored records and raw archives in place.

| Key | Meaning |
|---|---|
| `brand.preset` | `none` or an explicitly selected named preset. `init --brand-preset completetech` applies the supplied company example. |
| `brand.name`, `brand.eyebrow`, `brand.tagline`, `brand.contact`, `brand.footer` | Text to show on branded reports. |
| `brand.logo`, `brand.accent`, `theme` | Local logo file, hex colour and `light`, `dark` or `system`. |
| `store.kind`, `workdir`, `timezone` | `sqlite`, `json` or `csv`, a private working directory and an IANA time zone. |
| `detect.all_profiles`, `detect.wsl` | Separate opt-ins for other profiles and drives, and for WSL distributions. Both default to `n`. |
| `extra_hosts` | Add only authorised targets at the SSH prompt or in the trusted configuration. Review the manifest before use. |
| `accounts.claims_path` | Blank by default. A supplied file must be a private regular file ending in `.claims.json`. No symlinks. Use mode 0600 on POSIX. Review the permitted fields in the discovery guide. |
| `accounts.identifiable` | Separately permits personal labels, email addresses and organisation names in the mapping. Defaults to `n`. |
| `prompts.capture` | Defaults to `n`. Only choose `y` with approval to retain and search prompt text. |
| `anonymize.on_every_run` | Set to `y` to create an anonymised copy on each refresh. Review each copy before use. |
| `archive.raw_logs`, `archive.compress`, `archive.path` | Enable the archive, choose gzip or directly readable copies, and select a dedicated directory. Retention defaults off. |
| `schedule.frequency`, `schedule.time`, `schedule.weekday`, `schedule.expires` | Preferences only. Use `none`, `daily`, `weekly` or `monthly`, local HH:MM, a weekday from mon to sun, and an optional YYYY-MM-DD expiry. |

The legacy `accounts.from_credentials=y` and detector `--read-credentials` are refused. A saved preference does not authorise access to login files. Review any existing private account mappings and backups separately.

## Answering detailed questions

Start with `query --presets`. Reuse the collected store where possible. Filters include date range, tool, host, account, model, project, session, kind, plan and billing. Use `--limit` to constrain detail and `--format csv`, `json` or `jsonl` for structured exports.

| Question | Command or preset after `query` |
|---|---|
| How much did a tool use in a calendar period? | `totals`, `by-day`, `by-week`, `by-month` with `--since`, `--until` and optional `--tool`, `--host` |
| Which model, project or account? | `by-tool`, `by-host`, `by-project`, `by-model`, `by-model-month`, `by-account`, `by-account-month`, `by-plan` |
| How did usage change by client or time? | `by-entrypoint`, `by-effort`, `by-version`, `by-hour`, `by-weekday`, `by-kind` |
| Which session or call? | `sessions`, `session-list`, `session --session <id>`, `biggest-calls`, `calls --limit 10` |
| Cache behaviour and activity range? | `cache`, `first-last` |
| What did the operator ask? | `prompts --grep "text"`, `prompt-count` on authorised captured prompts only |
| Other stored counts? | `sql "SELECT COUNT(*) FROM events"` for read-only SQL. Available tables include events, sessions and prompts. |
| What happened inside an archived transcript? | `logs "regex" --host <name> --since <date>`, optionally `--project <fragment>`. Requires an authorised archive. |

The `acct()` and `bill()` SQL functions apply the same account rules used in the dashboard. JSON and CSV stores load into in-memory SQLite for queries. Calendar filters use the stored date field. For exact boundaries, use `report --since today --tz America/New_York` or give ISO timestamps with `--since` and `--until`. For repeated or missing local clock times, provide an explicit UTC offset. A report's scope stays bounded even after a historical refresh.

## Deliverables

| Location | Contents |
|---|---|
| Ledger home | `config.json`, `manifest.json`, `accounts.json`, `pricing.json`, `report_config.json`, `anonymize-map.json`, `logs/` and one of `ledger.sqlite`, `ledger-json/`, `ledger-csv/`. |
| `scans/` and `store-export/` | Per-host inventory, event and session data, any opted-in prompt text, and intermediate exports. `--low-storage` skips the intermediate exports. |
| `compiled/` | `all_events.csv`, grouped CSVs, subscription comparisons, `SUMMARY.md`, `summary.json`, `analysis.json` and the dashboard `agent-ledger.html`. |
| `reports/` | Dated study and ZIP with Markdown, HTML, data, pricing, README and checksums. Account data is excluded by default. Explicit `package_accounts` also adds a sensitivity notice. |
| `documents/` | Ledger documents generated from compiled evidence. |
| `anonymized/` | Separate outputs generated with the private mapping. |

Use `doc --list` to select one of the fifteen templates. Filter by `--stage` or `--type`. The machine-readable catalogue is `assets/template-index.json`. Use `doc --template executive-summary --var prepared_for=Finance` to fill a document from compiled evidence. Recipient facts may include reference, notes, contract ID, billing period and correction values. For scope, pass `--var month=YYYY-MM`, `--var account=<key>` or `--var project=<fragment>`. Check the defaults of latest month, largest account or largest project before delivery.

The renderer reads the summary and analysis files from the configured ledger or `--compiled <directory>`. Keep generated financial values intact. Markdown and themed HTML are standard. Use `--pdf`, `--docx` or `--png` with the optional libraries, and `--anonymize` to render the sanitised copy. Billing evidence can feed a separately authorised invoicing workflow.

## Script map

| Script under scripts/ | Role |
|---|---|
| `ledger.py`, `detect_hosts.py` | Daily CLI, approved root discovery, private account drafts |
| `run_pipeline.py`, `compile_ai_logs.py` | Orchestration, per-tool scanning, merge, pricing and attribution |
| `ledger_store.py`, `ledger_query.py`, `ledger_archive.py` | Append-only storage, presets and read-only SQL, retained sources |
| `analyze_events.py`, `scoped_report.py`, `lifetime_reconciliation.py`, `installation_history.py` | Validation, distributions, bounded reports, provider counters and approved historical evidence |
| `build_dashboard.py`, `build_report.py`, `render_ledger_doc.py`, `render_pdf.py` | Dashboard, study, documents, PDF and DOCX |
| `anonymize.py`, `safety.py`, `schedule.py`, `conversation_export.py` | Privacy controls, input validation, schedule management and authorised transcript exports |
| `goose_usage.py`, `mini_swe_usage.py`, `mini_swe_export.py`, `muse_usage.py`, `openhands_usage.py`, `collect_plandex.py`, `ledger_mcp.py` | Integration-specific readers, export and reporting. Review the [source-specific guides](../SKILL.md#references) before use. |
| `validate_package.py`, `validate_quality.py` | Maintainer checks on a full checkout |
