# Example first-run onboarding

Before a real setup, review the **Before You Start** table in `SKILL.md` with the operator and confirm the
scope. This example uses scripted answers and a simulated workstation. The generator
`tests/make_onboarding_example.py` runs the real onboarding and account drafting code in a temporary
ledger home. It never discovers personal sources, scans logs or installs a scheduled task.

Choosing `none` for the account labels file creates per-host placeholders. Review the plans, prices and
rules in `accounts.json` before relying on account totals. To import account labels instead, supply a
private, operator-prepared `*.claims.json` file. Never provide a login file, token or key.

```text
$ python3 scripts/ledger.py init

AI usage ledger — onboarding. Press Enter to accept a default.

Brand preset (none = neutral, or a named preset such as completetech) [none]: none
Brand name shown on the dashboard and study [Usage Ledger]: Northwind Trading Co.
Eyebrow line above the name (e.g. company legal name) []: NORTHWIND TRADING CO.
Tagline []: Ship it, measure it
Contact line (site · e-mail) []: user@example.com
Logo file (PNG/SVG path, URL, or blank for none) []:
Accent colour (hex) [#1E3A8A]: #1E3A8A
Footer text []: Northwind Trading Co. · internal ledger
Default theme (light / dark / system) [system]: system
Storage backend (sqlite / json / csv) [sqlite]: sqlite
Working directory for scans, compiled tables and reports [~/.ai-usage-ledger/ledger]:
Timezone for time-of-day analysis [UTC]: America/New_York
Also scan other user profiles and other drives on this machine? (y/n) [n]: n
Probe WSL distros on Windows? (y/n) [n]: n
Account labels file (*.claims.json, no tokens or keys, none for placeholders) [none]: none
Keep e-mail addresses and organisation names in accounts.json? (n = pseudonymous account ids only) (y/n) [n]: n
Also build an anonymised copy for publication on every run? (y/n) [n]: y
Record the text of your prompts (what you typed to each agent) in the store, so `query prompts` can search it? n keeps counts and tokens only. (y/n) [n]: n
Archive the raw log files themselves (every transcript the scanners read), so they outlive the tools' retention? (y/n) [n]: n
Compress the archive with gzip? (y/n; n keeps files re-scannable in place) [y]: y
Refresh automatically? (none / daily / weekly / monthly) [none]: daily
At what local time? (HH:MM) [03:00]: 03:00
Weekday for a weekly refresh (mon..sun) [mon]: mon

Detecting agent logs on this machine...
  [workstation] Codex: /path/to/profile/codex; Claude Code: /path/to/profile/claude

Accounts drafted (placeholders):
  codex:workstation            Codex login on workstation         unknown (review accounts.json)
  claude:workstation           Claude Code login on workstation   unknown (review accounts.json)
  codex:usage-based            Codex usage-based org              usage-based
Add an SSH host to scan? (user@host or blank) []:
Scheduled refresh preference saved (daily at 03:00). Nothing was registered: onboarding never installs persistence. When you are ready, run `python3 scripts/ledger.py schedule install`; it shows exactly what will run and asks you to confirm (to cancel later, run ledger.py schedule remove).

Saved preferences to ~/.ai-usage-ledger/config.json
Store: sqlite at ~/.ai-usage-ledger/ledger.sqlite
Manifest: ~/.ai-usage-ledger/manifest.json (1 host)  Accounts: ~/.ai-usage-ledger/accounts.json  Pricing: ~/.ai-usage-ledger/pricing.json
Next: python3 scripts/ledger.py run
```

The ledger saves preferences in `~/.ai-usage-ledger/config.json` and mirrors them into the store.
This copy omits the anonymisation salt and replaces the setup time with a placeholder.

```json
{
  "version": 3,
  "initialized_at": "<timestamp>",
  "home": "~/.ai-usage-ledger",
  "store": {
    "kind": "sqlite",
    "path": "~/.ai-usage-ledger/ledger.sqlite"
  },
  "workdir": "~/.ai-usage-ledger/ledger",
  "timezone": "America/New_York",
  "theme": "system",
  "branding": {
    "name": "Northwind Trading Co.",
    "eyebrow": "NORTHWIND TRADING CO.",
    "tagline": "Ship it, measure it",
    "contact": "user@example.com",
    "logo": "",
    "accent": "#1E3A8A",
    "footer": "Northwind Trading Co. · internal ledger",
    "explicit": true
  },
  "detect": {
    "all_profiles": false,
    "wsl": false,
    "on_every_run": true,
    "explicit": true
  },
  "pricing_path": "~/.ai-usage-ledger/pricing.json",
  "accounts_path": "~/.ai-usage-ledger/accounts.json",
  "report_config_path": "~/.ai-usage-ledger/report_config.json",
  "manifest_path": "~/.ai-usage-ledger/manifest.json",
  "package_prefix": "AI_Usage_Ledger",
  "extra_hosts": [],
  "accounts": {
    "claims_path": "",
    "identifiable": false,
    "explicit": true
  },
  "anonymize": {
    "on_every_run": true
  },
  "prompts": {
    "capture": false
  },
  "archive": {
    "raw_logs": false,
    "compress": true,
    "path": "~/.ai-usage-ledger/archive"
  },
  "schedule": {
    "frequency": "daily",
    "time": "03:00",
    "weekday": "mon",
    "install": false,
    "installed_at": null
  }
}
```

After confirming each choice with the operator, an agent can pass the same preferences on a fresh setup
without interactive prompts.

```bash
python3 scripts/ledger.py init --yes \
  --set "brand.name=Northwind Trading Co." --set "brand.eyebrow=NORTHWIND TRADING CO." \
  --set "brand.tagline=Ship it, measure it" --set brand.contact=user@example.com \
  --set "brand.footer=Northwind Trading Co. · internal ledger" --set brand.accent=#1E3A8A \
  --set theme=system --set store.kind=sqlite --set timezone=America/New_York \
  --set detect.all_profiles=n --set detect.wsl=n --set accounts.claims_path=none --set accounts.identifiable=n \
  --set anonymize.on_every_run=y --set prompts.capture=n --set archive.raw_logs=n \
  --set schedule.frequency=daily --set schedule.time=03:00
```

Review the detected roots with the operator before a first scan. The daily preference alone never installs
a schedule. `python3 scripts/ledger.py schedule install` shows the wrapper, sources, flags, output directories
and storage use before requesting confirmation. High-impact schedules require a second acknowledgement.
Without a terminal, only the operator may save the configuration-specific consent record shown by
`schedule consent`. Changes to the approved scope require fresh consent.
