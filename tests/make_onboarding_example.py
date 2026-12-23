#!/usr/bin/env python3
"""Generate the synthetic onboarding transcript with the real ledger and account drafter.

    python3 tests/make_onboarding_example.py

The CLI receives scripted answers and a simulated local workstation. All ledger
state stays in a temporary directory. No discovery, scans or scheduling occur.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

ANSWERS = [
    "none",
    "Northwind Trading Co.", "NORTHWIND TRADING CO.", "Ship it, measure it", "user@example.com", "",
    "#1E3A8A", "Northwind Trading Co. · internal ledger", "system", "sqlite", "", "America/New_York",
    "n", "n",  # current profile only, no WSL
    "none", "n",  # host placeholders, no identifying details
    "y", "n",  # anonymised copy, no prompt text
    "n", "y",  # no raw archive, leave compression at its default
    "daily", "03:00", "mon",  # preference only
    "",  # no SSH hosts
]


def onboarding(tmp):
    import detect_hosts
    import ledger

    answers = iter(ANSWERS)
    out = io.StringIO()

    def fake_input(prompt=""):
        answer = next(answers)
        out.write((prompt + answer).rstrip() + "\n")
        return answer

    home = os.path.join(tmp, ".ai-usage-ledger")
    profile = "/path/to/profile"
    hosts = [{
        "name": "workstation",
        "kind": "local",
        "codex_roots": [profile + "/codex"],
        "claude_roots": [profile + "/claude"],
        "_found": ["Codex: " + profile + "/codex", "Claude Code: " + profile + "/claude"],
    }]
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(ledger, "home_dir", return_value=home))
        stack.enter_context(patch.object(ledger, "local_tz_name", return_value="UTC"))
        stack.enter_context(patch.object(detect_hosts, "detect_hosts", return_value=(hosts, [])))
        stack.enter_context(patch("builtins.input", fake_input))
        stack.enter_context(patch.object(sys.stdin, "isatty", return_value=True))
        stack.enter_context(contextlib.redirect_stdout(out))
        stack.enter_context(patch.object(out, "isatty", return_value=True))
        ledger.onboard(SimpleNamespace(yes=False, reinit=False, set=[]))

    with open(os.path.join(home, "config.json"), encoding="utf-8") as fh:
        cfg = json.load(fh)
    with open(os.path.join(home, "accounts.json"), encoding="utf-8") as fh:
        accounts = json.load(fh)
    if cfg["accounts"]["claims_path"] or cfg["accounts"]["identifiable"] or accounts["_source"] != "host placeholders":
        raise RuntimeError("The example must use placeholders only")
    cfg["anonymize"].pop("salt")
    cfg["initialized_at"] = "<timestamp>"

    def clean(txt):
        return txt.replace("\\\\", "/").replace("\\", "/").replace(tmp.replace("\\", "/"), "~")

    return clean(out.getvalue()), clean(json.dumps(cfg, indent=2, ensure_ascii=False))


def main():
    with tempfile.TemporaryDirectory(prefix="ledger-onboarding-") as tmp:
        transcript, cfg_txt = onboarding(tmp)
    md = """# Example first-run onboarding

Before a real setup, review the **Before You Start** table in `SKILL.md` with the operator and confirm the
scope. This example uses scripted answers and a simulated workstation. The generator
`tests/make_onboarding_example.py` runs the real onboarding and account drafting code in a temporary
ledger home. It never discovers personal sources, scans logs or installs a scheduled task.

Choosing `none` for the account labels file creates per-host placeholders. Review the plans, prices and
rules in `accounts.json` before relying on account totals. To import account labels instead, supply a
private, operator-prepared `*.claims.json` file. Never provide a login file, token or key.

```text
$ python3 scripts/ledger.py init
%s```

The ledger saves preferences in `~/.ai-usage-ledger/config.json` and mirrors them into the store.
This copy omits the anonymisation salt and replaces the setup time with a placeholder.

```json
%s
```

After confirming each choice with the operator, an agent can pass the same preferences on a fresh setup
without interactive prompts.

```bash
python3 scripts/ledger.py init --yes \\
  --set "brand.name=Northwind Trading Co." --set "brand.eyebrow=NORTHWIND TRADING CO." \\
  --set "brand.tagline=Ship it, measure it" --set brand.contact=user@example.com \\
  --set "brand.footer=Northwind Trading Co. · internal ledger" --set brand.accent=#1E3A8A \\
  --set theme=system --set store.kind=sqlite --set timezone=America/New_York \\
  --set detect.all_profiles=n --set detect.wsl=n --set accounts.claims_path=none --set accounts.identifiable=n \\
  --set anonymize.on_every_run=y --set prompts.capture=n --set archive.raw_logs=n \\
  --set schedule.frequency=daily --set schedule.time=03:00
```

Review the detected roots with the operator before a first scan. The daily preference alone never installs
a schedule. `python3 scripts/ledger.py schedule install` shows the wrapper, sources, flags, output directories
and storage use before requesting confirmation. High-impact schedules require a second acknowledgement.
Without a terminal, only the operator may save the configuration-specific consent record shown by
`schedule consent`. Changes to the approved scope require fresh consent.
""" % (transcript, cfg_txt)
    dst = os.path.join(ROOT, "assets", "examples", "example-onboarding.md")
    with open(dst, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    print("wrote", dst)


if __name__ == "__main__":
    main()
