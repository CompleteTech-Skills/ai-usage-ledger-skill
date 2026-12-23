# Verifying a usage report

Use this checklist before reporting totals or handing evidence to another workflow. Keep private source paths, account identifiers and conversation content out of public copies.

## Verify the installation with synthetic data

Use a full checkout and a clean fixture output directory. The fixture generator can replace previous test outputs. Follow the project's local test runner policy. Before using real sources, confirm that `python3 tests/make_fixtures.py` reports `ALL OK` and `python3 tests/test_store.py` reports `STORE OK`. The security regressions in `tests/test_security.py` exercise hostile inputs, generated pages and consent boundaries. The full quality gate is `python3 scripts/validate_quality.py`.

The synthetic demonstration uses `python3 scripts/run_pipeline.py --manifest examples/manifest.fixtures.json`. Verify expected totals, inventory, coverage and layout in its outputs. A successful render does not verify provider charges or completeness.

## Check recorded evidence

1. **Scope.** Record the authorised hosts, roots, tools, date range, file counts and sizes. Document inaccessible hosts, missing logs, unsupported formats, unknown schemas and tools without token fields. Compare per-root inventories with native counts where authorised. Review skipped same-volume profiles before treating two hosts as distinct.
2. **Replay.** For a spawned Codex thread, compare its initial burst with the parent's corresponding events. Repeated events must be skipped. Check `codex_replay_skipped` on hosts with sub-agents. A surprisingly low count can indicate duplicate billing estimates.
3. **Counters.** Check that non-forked Codex totals agree with comparable thread counters within 2%. Explain spawned children separately. Check that the comparable Claude counter is at least the transcript total and investigate differences. Align periods, scope and units before drawing conclusions.
4. **Generic data.** Verify against two source files that each generic event is a single call rather than a cumulative counter. A median Codex context around 100–200K tokens can be plausible for heavy use. Treat unexpectedly high totals as a reason to check replay and units, never as proof of either accuracy or corruption.
5. **Idempotence.** Repeat with unchanged approved inputs and confirm zero new events. Investigate changing discovery scope, duplicate roots, unstable IDs or new source activity if additions continue. Use synthetic fixtures where a repeat real scan is outside scope.
6. **Account attribution.** Review placeholders, rule order, evidence and confidence. Prefer a plan stamp on the call to a host-level assumption. Distinguish pro, plus and prepaid usage-based plans. Older clients can leave the plan unknown. Never assign an unmatched call to a known subscriber without evidence.
7. **Specific collectors.** For Goose, use the dedicated `goose_roots` reader. The audited source is 1.54.0 with session schema 17. Explain that a private temporary database and WAL copy can contain raw transcript bytes even though the reader retains only approved usage metadata. Record unknown schemas, legacy exports and carried-forward totals as gaps. Keep provider inference and native cost provenance separate from snapshot estimates. Follow the [other integration guides](../SKILL.md#references) for source-specific checks.

## Explain units, estimates and evidence

Keep **A** per-call observations, **B** tool counters and **C** priced estimates separate. Record evidence and confidence for each finding and rule.

| Quantity | Interpretation |
|---|---|
| `input_uncached` | Fresh prompt tokens |
| `cache_read` | Tokens served from cache |
| `cache_write` | Tokens written to cache. Check separate five-minute and one-hour rates where supplied. |
| `output` | Generated tokens including reported reasoning. Avoid adding reasoning a second time. |
| `total` | Sum of the applicable input, cache and output components. Flag unclassified usage. |
| API-equivalent cost | Price each component with its applicable list rate, unit, context threshold and snapshot date. State any unpriced or assumed rows, the sibling rate used and the share of estimated cost that depends on it. |
| Cache savings | Estimated cost with the same prompt fully uncached minus the estimated cost with the observed cache usage. |
| Subscription comparison | Count a month only if that account made a call. Keep usage-based calls separate. Reconcile billed amounts against provider evidence. |

Check the precise cutoff and most recent activity for scoped reports. A pricing override applies only to the report. Explain any stale snapshot, service-tier premium, unavailable metric, partial period or changed estimate. Filling in a template never supplies missing evidence.

## Inspect the handoff

Confirm that the requested time, project and account scope matches the source tables. Check every template placeholder, chart label, table, page break and link. Resolve missing recipient facts with the operator. Include scope, confidence, evidence paths, exclusions, price snapshot, branding approval and sharing status. Deliver private outputs only to the approved audience. Use the [separate release checks](../SKILL.md#core-workflow) before sending any copy outside that scope.
