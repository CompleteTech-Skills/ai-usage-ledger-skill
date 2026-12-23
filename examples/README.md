# Examples

## Synthetic demonstration

From the skill root, run the following commands with Python 3.12. They generate synthetic inputs under `tests/fixtures/` and write the results to `tests/out/pipeline/`. A repeat can replace previous fixture outputs.

```bash
python3 tests/make_fixtures.py
python3 scripts/run_pipeline.py --manifest examples/manifest.fixtures.json
```

The fixture manifest uses `accounts.fixtures.json` and the CompleteTech demonstration brand. The fixture accounts, contact address and prices are illustrative. The demonstration requires no personal logs, remote hosts or schedules. The rendered examples in `assets/examples/` use synthetic data.

## Operator configuration

Before onboarding, review the **Before You Start** table in [SKILL.md](../SKILL.md) with the operator. Use `python3 scripts/ledger.py init` to create a private configuration. The detector drafts a manifest and per-host account placeholders. Review the hosts and attribution rules before using the ledger.

- `config.example.json` illustrates saved preferences after an explicit brand choice. Let onboarding generate private paths and a fresh anonymisation salt.
- `report_config.completetech.json` supplies the logo, palette, tagline and footer for authorised CompleteTech output. Set the contact line to an approved value. The default ledger is neutral.
- `manifest.workstation.json` shows Windows, WSL, SSH and backup roots. It is a template for a manual run. Remove every host and root outside the approved scope before using it.

For a manual run without a store, copy the workstation manifest, `templates/pricing.json` and `templates/accounts.example.json` into a private working directory. Rename the account template to `accounts.json` and replace the synthetic rules with verified account information. Select an approved report configuration or omit the manifest's `report_config` key for neutral output. Replace every `path/to/...` prefix with the actual absolute directory on the relevant host. The scanner treats shell variables as literal text. Replace `server.example` only if the operator has named and authorised that SSH host.

Run the reviewed manifest from the skill root using the private copy's actual path.

```bash
python3 scripts/run_pipeline.py --manifest /path/to/private/manifest.workstation.json
```
