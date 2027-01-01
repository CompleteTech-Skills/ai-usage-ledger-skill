<!-- showcase:banner:start -->
<p align="center">
  <img src="docs/images/banner.png" alt="ai-usage-ledger-skill by CompleteTech LLC" width="100%">
</p>
<!-- showcase:banner:end -->

<!-- showcase:nav:start -->
**CompleteTech LLC Skills** · [Start here](ONBOARDING.md) · [Agent instructions](SKILL.md) · [Skill library](https://github.com/CompleteTech-Skills/agentic-services-orchestrator-skill/blob/main/references/skill-family.md) · [Contributing](CONTRIBUTING.md)
<!-- showcase:nav:end -->

<div align="center">

# AI Usage Ledger Skill

<!-- showcase:badges:start -->
![Language Python](https://img.shields.io/badge/language-Python-1E3A8A)
![Agent skill](https://img.shields.io/badge/agent%20skill-Claude%20%7C%20Codex-005ADD)
![License MIT](https://img.shields.io/badge/license-MIT-64748B)
<!-- showcase:badges:end -->

<!-- showcase:tagline:start -->
<!-- showcase:tagline:generated sha256=76fd078e39bcc8e1525122fa1d9baf1d23f55baca9ca8d63e8d77f8864b0f113 -->
**Compile local AI coding-agent usage into a de-duplicated, priced ledger with optional CompleteTech LLC branding.**
<!-- showcase:tagline:end -->

</div>

---

Compile recorded AI coding-agent usage into an append-only, de-duplicated, priced and account-attributed ledger, then render dashboards, study packages and ledger documents. Preserve observed evidence, estimates, exclusions and attribution uncertainty separately.

## About

The ledger is the evidence member of the CompleteTech LLC skill family. It supplies usage and cost evidence to discovery, delivery and billing workflows; it does not issue invoices or authorize charging a client. Its activation key is **`ai-usage-ledger`**, not the repository name.

## OpenClaw / ClawHub Metadata

| Field | Value |
|---|---|
| Skill key | `ai-usage-ledger` |
| Version | `1.6.0` |
| Core runtime | `python3`; Python standard library |
| Optional document libraries | See [requirements.txt](requirements.txt) for PDF, DOCX and preview dependencies |
| Repository | `CompleteTech-Skills/ai-usage-ledger-skill` |
| Package contract | [skill-package.json](skill-package.json), schema 1 |

The full GitHub checkout contains the logo and previews. A text-only registry bundle can omit binary assets; the new package validator targets the full checkout. This change does not publish a registry release.

## Workflow Diagram

Source: [assets/diagrams/workflow.mmd](assets/diagrams/workflow.mmd).

```mermaid
flowchart LR
  A[Operator disclosure and choices] --> B[Remembered configuration]
  B --> C[Selected source scan]
  C --> D[Append-only store]
  D --> E[Price, attribute and validate]
  E --> F[Dashboard, study and documents]
  F --> G[Review before downstream use]
```

## Quick Start

[Onboarding](ONBOARDING.md) separates a safe fixture demonstration from real source onboarding. [BRANDING.md](BRANDING.md) describes presentation and downstream handoffs. See [REFERENCE.md](REFERENCE.md) for the catalog and examples. Use the current **Before You Start** and **Core Workflow** in [SKILL.md](SKILL.md) for consent and operational boundaries. In particular, onboarding does not register a schedule: `schedule install` requires its own operator consent.

### Synthetic inputs only

From a full checkout with Python 3.12, the package CI baseline:

```bash
python tests/make_fixtures.py
python scripts/run_pipeline.py --manifest examples/manifest.fixtures.json
```

The fixture test should print `ALL OK`. The example manifest writes under `tests/out/pipeline`; inspect the artifact paths printed by the pipeline. These commands do not initialize your personal ledger, select remote hosts or install schedules. Re-running can replace earlier test outputs.

For real use, first read the disclosure in [SKILL.md](SKILL.md), confirm the source and retention scope, then follow its `python scripts/ledger.py init`, `run` and `status` workflow. Do not substitute an unattended `init --yes` for informed operator choices.

### Rebuild full reports with less disk space

For an initialized ledger, run `python scripts/ledger.py run --no-scan --no-detect --low-storage` to compile directly from stored events. You still get the dashboard, study package and `compiled/all_events.csv`. This option leaves previous JSONL exports untouched, including when combined with `--anonymize`. See [report outputs and persistent exports](references/ledger-commands.md#rebuilding-with-less-disk-space).

### Report usage since midnight

For an initialized ledger, create a report from the stored events in your timezone:

```bash
python scripts/ledger.py report --since today --tz America/New_York
```

The HTML report shows the exact time window, latest recorded activity, tokens, calls, models, API-equivalent cost and cache savings using the selected price snapshot. Its accompanying CSV and JSON contain only events and totals from that window. It reads the existing store without rescanning sources, changing saved prices or registering schedules.

To use a reviewed price snapshot for this report:

```bash
python scripts/ledger.py report --since 2026-10-03 --until 2026-10-03T16:49:12.602-04:00 --tz America/New_York --pricing templates/pricing.json
```

The bundled snapshot includes explicit Sol 6.1, Sol, Luna and Sonnet 5.5 rates, with sources and verification dates on the updated rows. Older saved snapshots may still price these models through fallbacks. See [scoped reports](references/scoped-reports.md) for boundaries, freshness, artifact paths and pricing limitations.

### Full-conversation export

Use `python scripts/ledger.py conversation export --source <selected-transcript.jsonl> --out <new-directory>` to gather recorded messages and tool calls/results into private JSON and Markdown transcripts. `conversation list --source <file>` shows the sessions present. These explicit full-content operations leave usage capture settings and the ledger unchanged. See [supported formats, consent and coverage](references/conversation-export.md).

## Example

![Dashboard preview](assets/examples/example.png)

[Example dashboard](assets/examples/example.html) · [Example study](assets/examples/example.md) · [Onboarding transcript](assets/examples/example-onboarding.md) · [Full reference](REFERENCE.md)

The committed examples are synthetic. Keep new outputs outside committed preview paths. Use the actual `ledger.py doc --list`, `query --presets` and `archive status` interfaces documented in the specialist instructions; package alignment does not add a new ledger CLI or test-suite runner.

## Inputs

### Muse Mesh integration

[Native Muse usage and MCP reporting](references/muse-mesh.md) provides opt-in metadata collection, transactional replay-safe imports, and separately consented reports through Muse's existing MCP client. The guide includes an apply-ready upstream patch and a deterministic end-to-end example.

### OpenHands SDK usage

The [OpenHands integration guide](references/openhands-sdk.md) documents the opt-in
`scripts/openhands_usage.py` adapter and `collect_conversation` Python helper.
They read native per-request metrics or existing SDK completion logs, preserve
missing-evidence diagnostics, and export events for the existing ledger store,
queries, pricing and reports. No SDK dependency, logging switch, callback replacement,
source discovery, schedule or external telemetry is introduced.

```bash
python scripts/openhands_usage.py --help
python -m unittest discover -s tests -p 'test_openhands_*.py' -v
```

Full metrics histories are required: network snapshots and cumulative gateway
usage are not per-request evidence. Metrics without request timestamps remain
undated; SDK-reported cost is kept separate from API-equivalent pricing.

### Native Goose token tracking

Goose session schema 17 (audited 1.54.0 source) is supported through the existing
scanner and `goose_roots` manifest field. After normal onboarding and root review,
`python scripts/ledger.py run --tools goose` collects native usage records;
`--skip-tools goose` disables them for a run. No Goose changes or provider calls
are needed. Existing SQLite/JSON/CSV stores, queries and snapshot-priced reports
are reused. Session totals, legacy headers and exports are not extra billable
calls. Provider attribution may be inferred or unavailable; native cost is not
silently treated as billed USD. See [setup, mappings, privacy and validation](references/goose.md),
including the private temporary DB/WAL snapshot and supported-version limits.

## Brand Notes

Reports remain neutral until the operator explicitly chooses branding. Authorized CompleteTech output uses the [existing local logo](assets/logo.png) and the [CompleteTech report preset](examples/report_config.completetech.json). During real onboarding, the existing `--brand-preset completetech` option selects that preset. Preserve approved custom settings instead of forcing a company identity on personal reports.

Carry evidence, source coverage, price snapshot, attribution confidence, artifact paths, approved brand and approval status to the next specialist. API-equivalent figures are estimates, not proof of a provider invoice or permission to bill.

## Runtime Permissions

Read the complete disclosure in [SKILL.md](SKILL.md) before personal onboarding. The skill retains a durable local ledger and chosen output files. Prompt capture, account labels, identifiable details, raw-log archiving, other profiles and drives, WSL and named SSH hosts each require separate consent.

Schedules are never installed by these package checks or the fixture demonstration. The existing `schedule install` requires its separate disclosure and operator confirmation; `schedule remove` removes a registered schedule. Before external sharing, follow the anonymization and `publish-check` workflow and review the result; a passing check is not approval to publish.

### Account setup and migration

The ledger uses host placeholders by default. To attribute usage, edit the private `accounts.json` or supply a [reviewed account labels file](references/discovery.md#account-attribution-without-login-files) at onboarding. A separate opt-in controls retention of email addresses and organisation names. Never supply passwords, keys or provider login files.

The old `accounts.from_credentials=y` and `--read-credentials` options are retired. Saved settings no longer trigger login-file reads. Review existing account maps for historical personal information. Repeating onboarding with unchanged preferences keeps your edits. Changing the labels file path or identifiability setting creates a private backup before replacing the draft.

## Network Boundary

SSH operation is not network-free: for explicitly selected hosts, the existing implementation transfers the scanner and retrieves scan outputs using SSH/SCP. Generated pages are self-contained by default; explicitly enabling external resources can cause the viewer's browser to fetch remote resources. The manifest therefore records `operator-selected-hosts`, not a blanket local-only permission grant.

## Notes

### Development and quality

```bash
python -m unittest discover -s tests -p 'test_package_*.py' -v
python scripts/validate_package.py
python scripts/validate_quality.py
```

The first two commands use only the standard library and test the checkout contract. The original Quality command requires its documented development tools and runs its existing parser, store, security, diagram and bundle checks. See [QUALITY.md](QUALITY.md) and [CONTRIBUTING.md](CONTRIBUTING.md). No original test suite is replaced or weakened.

## License

Code, templates and documentation retain the [MIT license](LICENSE). Names, logos, seals and other brand assets remain subject to [BRAND_ASSETS.md](BRAND_ASSETS.md). No private assets or font files are added by this alignment.

<!-- showcase:credit:start -->
<!-- generated-by: github-showcase-skill v=1.0.0 std=ct-std-v1 -->
<p align="center"><sub>README styled with <a href="https://github.com/CompleteTech-Skills/github-showcase-skill">github-showcase-skill</a> by CompleteTech LLC · <a href="https://github.com/CompleteTech-Skills/github-showcase-skill#quick-start">Get the skill</a></sub></p>
<!-- showcase:credit:end -->

<!-- showcase:footer:start -->
<p align="center">
  <a href="https://www.complete.tech">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo-dark.png">
      <img src="https://raw.githubusercontent.com/CompleteTech-Skills/github-showcase-skill/main/assets/brand/logo.png" alt="CompleteTech LLC" width="200">
    </picture>
  </a>
  <br>
  Built by <a href="https://www.complete.tech">CompleteTech LLC</a> · Innovation at Every Integration
</p>
<!-- showcase:footer:end -->
