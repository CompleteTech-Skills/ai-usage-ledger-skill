# Quality Checks

Run the production-readiness checks from this repository root:

```bash
python3 scripts/validate_quality.py
```

The validator compiles Python files, runs Ruff, parses YAML/JSON files, renders Mermaid sources when Mermaid tooling is available, runs the pipeline `--help` smoke check, runs the parser fixture suite (`tests/make_fixtures.py`, `ALL OK`), the store and onboarding suite (`tests/test_store.py`, `STORE OK`), the security regression suite (`tests/test_security.py`, `SECURITY OK`: shell syntax in paths, manifest fields, the scheduler wrapper and branding stays literal; generated pages are self-contained with a CSP), checks that the committed example pages reference nothing on the network, and checks ClawHub bundle readiness.

GitHub Actions runs the same validator on push and pull request.

The gate also runs `test_conversation_export.py` using synthetic Codex, Claude,
pi and standard message histories. It checks message/tool preservation, repeated
turns and mirrored events, gzip inputs, partial-history disclosures, read-only
sources, private nonoverwriting outputs and the `ledger.py conversation` CLI.
It does not read personal transcripts or establish complete historical coverage.

The gate also runs synthetic pricing and scoped-report tests. These cover local-midnight and daylight-saving boundaries, timestamp cutoffs, cached-token arithmetic and context pricing, report-only price overrides, read-only store access, private artifacts and HTML escaping. They do not scan personal agent logs or certify provider billing totals.

The same gate also runs `test_goose*.py`. A separate read-only GitHub Actions
matrix runs native Goose tests on Ubuntu, macOS and Windows with Python 3.12.
These tests use synthetic schema-17 databases and metadata only, including WAL,
concurrent changes, source-file preservation, corrupt/missing sources, legacy
headers, export exclusions, stable namespaces and per-model provider ambiguity.
The E2E test invokes the real scanner, each existing store backend, SQL queries,
shared snapshot pricing and HTML report generation, requiring zero additions on
an unchanged scan and only new native records after growth. See
[fixture notes](tests/README.goose.md). These checks do not certify live Goose
execution, historical release compatibility or provider billing.

## Experimental Plandex export collector

The Quality workflow additionally runs:

```bash
python -m unittest discover -s tests -p 'test_plandex*.py' -v
```

`test_plandex.py` covers scoped local discovery, nullable token evidence, retries and fallbacks, growing plans, starts without terminal records, partial JSONL, duplicate exports, aggregate exclusion, schema rejection, immutable-identity conflicts, checkpoint replay, source read-only behavior, and privacy/path boundaries. `test_plandex_integration.py` requires a full checkout and exercises the real SQLite/JSON/CSV stores, repeated ingestion, price separation, unpriced models and existing scoped HTML reports. Its rates and provider responses are synthetic, not current pricing claims.

`tests/plandex_sources/usage-v1.json` is a legacy synthetic expected-format fixture. It is deliberately outside `tests/fixtures`, which the existing fixture workflow regenerates and removes. No test connects to a Plandex database, personal account or live model. PostgreSQL role enforcement is not tested because this collector has no PostgreSQL path. The collector-owned SQLite checkpoint is not a Plandex source database.

The separate [native producer workflow](.github/workflows/plandex-native.yml) applies the [version-bound companion patch](integrations/plandex/README.md), compiles the complete pinned server, runs Go transport/race tests and passes freshly generated exports through SQLite/JSON/CSV and scoped reports. Gateway usage must remain coverage-only. Stock Plandex, hosted-service support, real provider billing and production deployment remain outside the validated contract. Independent review and the existing merge gates still apply. See [the integration guide](references/plandex-self-hosted.md).

## SkillEvaluator Tier 1

Run from a clean checkout in its documented install directory, `ai-usage-ledger`. The repository suffix `-skill` is not part of the activation key. For a local checkout named differently, use the following from its root after committing. It tests the complete tracked tree, including examples, without copying local ledger outputs.

```bash
work=$(mktemp -d) && trap 'find "$work" -depth -delete' EXIT
mkdir -p "$work/skills/ai-usage-ledger"
git archive HEAD | tar -x -C "$work/skills/ai-usage-ledger"
(
  cd "$work/skills/ai-usage-ledger" || exit 1
  skillevaluator harness-check . -v
  skillevaluator validate . --profile default --tiers 1 -c --no-llm \
    -r json,markdown,sarif -o "$work/reports" --min-score 80
)
```

The workflow uses SkillEvaluator 1.4.0 with pinned scanners. It runs without model credentials. Only complete results with passing privacy and secret checks can be published as artifacts or sent to GitHub Code Scanning. Treat the local reports as private. Review unresolved findings before sharing. The Tier 1 publication status can remain incomplete because tiers 2 and 3 have not run. An incomplete scanner is a failure.

During rollout, completed failing verdicts are advisory. After P0 remediation merges, maintainers can set the repository variable `SKILLEVALUATOR_ENFORCE` to `true` and require the **Tier 1** check in branch protection. See [the invocation policy](SKILL.md#prerequisites) for the documented harness differences.

The script lint rule for numeric literals also reports named constants, array indices, protocol values and POSIX modes. Keep these explicit when a public format, interoperability or file permissions require the value. Do not suppress the rule.
