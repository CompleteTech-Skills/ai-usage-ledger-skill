# Running this skill from different harnesses

Use a reviewed local copy of the complete skill. The core workflow uses the Python standard library and is tested with Python 3.12. Run it only on an explicit request. Review [Before You Start](../SKILL.md#before-you-start) with the operator before onboarding or adding any collection option.

## Install locations

| Harness | Skill directory | Notes |
|---|---|---|
| Claude Code | `~/.claude/skills/ai-usage-ledger/` (user) or `<repo>/.claude/skills/ai-usage-ledger/` (project) | Invoke explicitly with `/ai-usage-ledger`. |
| Codex | `ai-usage-ledger/` inside the selected Codex skills directory | Invoke explicitly with `$ai-usage-ledger`. Use the skills directory of the environment where Codex runs. |
| Other harnesses | `<configured-skills-directory>/ai-usage-ledger/` | Use the product's local installation procedure for the selected harness and scope. |
| Standalone | A private local `ai-usage-ledger/` directory | Run `python3 scripts/run_pipeline.py --manifest /path/to/approved/manifest.json` after reviewing all hosts and roots. |

Keep the original directory layout, including `SKILL.md`, scripts, templates, references and assets. Review any existing installation before replacing files. Run `python3 scripts/validate_package.py` from the full checkout to check its structure without opening a personal ledger.

## Claude Code

- Long scans: run `run_pipeline.py` in the background (`run_in_background`) and poll the `scans/<host>/inventory.<host>.json` file; a scan of a 90 GB Codex tree takes 8 to 10 minutes on NVMe.
- Keep the dashboard (`compiled/agent-ledger.html`) and study (`reports/<pkg>/report.html`) private. Inspect both locally before handing them to the operator.

## Codex

- Point `--manifest` and `workdir` at private, operator-controlled locations outside tracked source directories.
- When Codex itself is the tool being measured, its current rollout is still open; the scanner reads it fine but the last few calls will be missing until the session ends.
- Codex Desktop shows token totals that include replayed history (see pitfalls); do not "correct" the de-duplicated figures to match it.

## Remote and mixed hosts

- On a named, approved SSH host, `kind: ssh` copies the scanner with `scp`, runs it with the remote `python3`, and copies results back. Only the standard library is needed remotely.
- With WSL approval, `kind: wsl` runs inside the distro. A reviewed `share_fallback` lets the pipeline retry over `\\wsl$` if necessary. Check the inventory for missing files after fallback.
- On macOS, run the pipeline locally with `kind: local` or use an existing authorised SSH connection. Leave unavailable hosts out of scope.
- For a separately approved backup, use `kind: share` and list only the authorised tool roots.

## Delivering the result

Give the operator private paths to the requested outputs, such as the dated study package, dashboard and event-level `all_events.csv`. State the snapshot date, price date, excluded hosts and reasons, and attribution rules below high confidence. The package omits the account registry unless explicitly requested.

Only share on explicit approval. First prepare an anonymised copy, run `python3 scripts/ledger.py publish-check <directory>` and inspect the copy for residual names, accounts, paths and branding. Stop on findings or unscannable content. A successful check does not authorise publication.
