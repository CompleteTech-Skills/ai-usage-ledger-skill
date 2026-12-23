#!/usr/bin/env python3
"""
detect_hosts.py - find every AI coding-agent log root and account on this machine, per OS.

    python3 detect_hosts.py                 # human-readable summary
    python3 detect_hosts.py --json          # manifest hosts + draft accounts + notes as JSON
    python3 detect_hosts.py --all-profiles  # also look at other user profiles and other drives
    python3 detect_hosts.py --wsl           # opt into WSL distro probing on Windows

Knows the default directories and environment overrides for the tools in references/harness-catalog.md
on Windows, macOS, Linux and WSL, including VS Code / Cursor / VSCodium global storage for the Cline
family. Emits host entries in the manifest schema consumed by run_pipeline.py and a draft accounts.json
using host placeholders or a separately prepared account labels file. No login files are read.

Standard library only.
"""
import argparse
import glob
import json
import os
import platform
import posixpath
import re
import stat
import subprocess
import sys

import goose_usage
import safety

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"


def expand(p):
    return os.path.expandvars(os.path.expanduser(p))


def first_existing(paths):
    for p in paths:
        p = expand(p)
        if p and os.path.exists(p):
            return p
    return None


# ----------------------------------------------------------------------------
# per-OS root locations
# ----------------------------------------------------------------------------

def vscode_global_storage_dirs(home_fs, posix=False):
    """Every <app>/User/globalStorage directory for VS Code-family editors under a home (as seen on this filesystem)."""
    apps = ["Code", "Code - Insiders", "VSCodium", "Cursor", "Windsurf", "Trae", "Kiro", "Antigravity"]
    J = posixpath.join if posix else os.path.join
    if posix:  # a WSL or Linux home: desktop editors plus the remote-server storage used by VS Code Remote / WSL
        bases = [J(home_fs, ".config", a, "User", "globalStorage") for a in apps] + [J(home_fs, ".vscode-server", "data", "User", "globalStorage"), J(home_fs, ".cursor-server", "data", "User", "globalStorage")]
    elif IS_WIN:
        bases = [J(home_fs, "AppData", "Roaming", a, "User", "globalStorage") for a in apps]
    elif IS_MAC:
        bases = [J(home_fs, "Library", "Application Support", a, "User", "globalStorage") for a in apps]
    else:
        bases = [J(home_fs, ".config", a, "User", "globalStorage") for a in apps] + [J(home_fs, ".vscode-server", "data", "User", "globalStorage")]
    return [b for b in bases if os.path.isdir(b)]


CLINE_FAMILY = {"cline": "saoudrizwan.claude-dev", "roo-code": "rooveterinaryinc.roo-cline", "kilo-code": "kilocode.kilo-code"}


def detect_roots(home, prefix="", use_env=False):
    """Return (host_fields, found_summary) for a home directory.

    prefix: a share root such as //wsl$/Ubuntu that makes a foreign home readable here (paths are then POSIX joined).
    use_env: honour CODEX_HOME-style overrides (only meaningful for the profile this process runs as).
    """
    posix = bool(prefix) or not IS_WIN
    J = posixpath.join if posix else os.path.join

    def H(*parts):
        return J(prefix + home, *parts)

    def env(name):
        v = os.environ.get(name) if use_env else None
        return expand(v) if v else None

    h = {}
    found = []

    def add(key, path, label):
        if path and os.path.exists(path):
            h.setdefault(key, []).append(path)
            found.append("%s: %s" % (label, path))

    goose_env = {k: os.getenv(k, "") for k in ("GOOSE_PATH_ROOT", "APPDATA", "XDG_DATA_HOME")} if use_env else {}
    for path in goose_usage.candidate_roots(home, "linux" if prefix else ("win32" if IS_WIN else "darwin" if IS_MAC else "linux"),
                                            goose_env,
                                            roaming=goose_usage.windows_roaming_dir() if IS_WIN and use_env and not prefix else None):
        add("goose_roots", prefix + path if prefix else path, "Goose sessions (native usage)")


    codex = env("CODEX_HOME") or H(".codex")
    if os.path.isdir(J(codex, "sessions")) or os.path.isdir(J(codex, "archived_sessions")):
        add("codex_roots", codex, "Codex")
        if os.path.isfile(J(codex, "state_5.sqlite")):
            h["codex_sqlite"] = J(codex, "state_5.sqlite")
    claude = H(".claude")
    if os.path.isdir(J(claude, "projects")):
        add("claude_roots", claude, "Claude Code")
        if os.path.isfile(J(claude, "stats-cache.json")):
            h["claude_stats_cache"] = J(claude, "stats-cache.json")
    copilot = env("COPILOT_HOME") or H(".copilot")
    if os.path.isdir(J(copilot, "session-state")):
        add("copilot_roots", copilot, "Copilot CLI")
    gemini = env("GEMINI_DATA_DIR") or H(".gemini", "tmp")
    if os.path.isdir(gemini):
        add("gemini_roots", gemini, "Gemini CLI")
    qwen = env("QWEN_DATA_DIR") or H(".qwen", "history")
    if os.path.isdir(qwen):
        add("qwen_roots", qwen, "Qwen Code")
    for k in (env("KIMI_DATA_DIR"), env("KIMI_SHARE_DIR"), H(".kimi"), H(".kimi-code")):
        if k and os.path.isdir(J(k, "sessions")):
            add("kimi_roots", k, "Kimi Code")
    vibe = env("VIBE_HOME") or H(".vibe")
    if os.path.isdir(J(vibe, "logs", "session")):
        add("vibe_roots", vibe, "Mistral Vibe")
    cont = H(".continue")
    if os.path.isdir(J(cont, "dev_data")):
        add("continue_roots", cont, "Continue")
    pi = env("PI_AGENT_DIR") or H(".pi", "agent", "sessions")
    if os.path.isdir(pi):
        add("pi_roots", pi, "pi")
    for db in (os.path.join(env("OPENCODE_DATA_DIR") or "", "opencode.db") if env("OPENCODE_DATA_DIR") else None,
               H(".local", "share", "opencode", "opencode.db")):
        if db and os.path.isfile(db):
            h.setdefault("opencode_dbs", []).append(db)
            found.append("opencode: %s" % db)
    openclaw = env("OPENCLAW_DIR") or H(".openclaw")
    if os.path.isdir(J(openclaw, "agents")):
        add("openclaw_roots", openclaw, "OpenClaw")
    for gs in vscode_global_storage_dirs(prefix + home, posix=posix):
        for tool, ext in CLINE_FAMILY.items():
            d = J(gs, ext)
            if os.path.isdir(J(d, "tasks")):
                h.setdefault("cline_roots", []).append("%s=%s" % (tool, d))
                found.append("%s: %s" % (tool, d))
    cline_cli = H(".cline")
    if os.path.isdir(J(cline_cli, "data")) or os.path.isdir(J(cline_cli, "tasks")):
        h.setdefault("cline_roots", []).append("cline=%s" % cline_cli)
        found.append("Cline CLI: %s" % cline_cli)
    for tool, path in (("codebuff", env("CODEBUFF_DATA_DIR") or H(".config", "manicode")), ("droid", env("DROID_SESSIONS_DIR") or H(".factory", "sessions")),
                       ("amp", env("AMP_DATA_DIR") or H(".local", "share", "amp")), ("lmstudio", H(".lmstudio", "conversations")), ("openhands", H(".openhands")),
                       ("grok", env("GROK_HOME") or H(".grok")), ("hermes", env("HERMES_HOME") or H(".hermes")), ("zcode", env("ZCODE_HOME") or H(".zcode"))):
        if path and os.path.isdir(path):
            h.setdefault("generic_roots", []).append("%s=%s" % (tool, path))
            found.append("%s (generic): %s" % (tool, path))
    # Candidate discovery is not authorization. Adding support must not silently
    # enable a new source in a previously consented manifest or scheduled scan.
    mini_dirs = [env("MSWEA_GLOBAL_CONFIG_DIR"), H(".config", "mini-swe-agent"),
                 H("Library", "Application Support", "mini-swe-agent"), H("AppData", "Local", "mini-swe-agent", "mini-swe-agent"),
                 J(env("XDG_CONFIG_HOME"), "mini-swe-agent") if env("XDG_CONFIG_HOME") else None,
                 J(env("LOCALAPPDATA"), "mini-swe-agent", "mini-swe-agent") if env("LOCALAPPDATA") else None]
    for directory in dict.fromkeys(d for d in mini_dirs if d):
        if os.path.isfile(J(directory, "last_mini_run.traj.json")):
            found.append("mini-SWE-agent candidate (disabled; requires mini_swe_roots consent): %s" % J(directory, "last_mini_run.traj.json"))
    return h, found


# ----------------------------------------------------------------------------
# hosts: local profiles, other profiles/drives, WSL distros
# ----------------------------------------------------------------------------

def local_home():
    return os.path.expanduser("~")


def other_profiles():
    """Other readable user homes on this machine (and on other drives on Windows)."""
    homes = []
    me = os.path.abspath(local_home())
    if IS_WIN:
        drives = [d + ":\\" for d in "CDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.isdir(d + ":\\")]
        for d in drives:
            for p in glob.glob(os.path.join(d, "Users", "*")):
                if os.path.isdir(p) and os.path.abspath(p) != me and os.path.basename(p) not in ("Public", "Default", "Default User", "All Users"):
                    homes.append(p)
    elif IS_MAC:
        homes = [p for p in glob.glob("/Users/*") if os.path.isdir(p) and os.path.abspath(p) != me and os.path.basename(p) != "Shared"]
    else:
        homes = [p for p in glob.glob("/home/*") if os.path.isdir(p) and os.path.abspath(p) != me]
    return homes


def wsl_distros():
    if not IS_WIN:
        return []
    try:
        out = subprocess.run(["wsl.exe", "-l", "-q"], capture_output=True, timeout=safety.INVENTORY_TIMEOUT_SECONDS).stdout
    except Exception:
        return []
    names = [n.strip() for n in out.decode("utf-16-le", "ignore").replace("\x00", "").splitlines() if n.strip()]
    return [n for n in names if "docker" not in n.lower()]


def wsl_homes(distro):
    """List /home/* inside a distro via the \\wsl$ share (works even when wsl.exe is flaky)."""
    share = "//wsl$/%s" % distro
    homes = []
    for p in glob.glob(os.path.join(share, "home", "*")):
        if os.path.isdir(p):
            homes.append(("/home/" + os.path.basename(p), p))
    return share, homes


def _identity(path):
    """(device, inode) of a directory, so the same directory reached by two paths is recognised."""
    try:
        st = os.stat(path)
        return (st.st_dev, st.st_ino) if st.st_ino else None
    except OSError:
        return None


def _root_identities(h):
    ids = set()
    for key, val in h.items():
        if key.endswith("_roots") or key.endswith("_dbs"):
            for v in val:
                i = _identity(v.split("=", 1)[1] if "=" in v and key in ("cline_roots", "generic_roots") else v)
                if i:
                    ids.add(i)
    return ids


def detect_hosts(all_profiles=False, probe_wsl=False):
    hosts, notes = [], []
    seen = set()
    name = platform.node().lower().replace(" ", "-") or "local"
    h, found = detect_roots(local_home(), use_env=True)
    if h:
        hosts.append(dict({"name": name, "kind": "local", "_found": found}, **h))
        seen |= _root_identities(h)
    else:
        notes.append("no agent logs under %s" % local_home())
    if all_profiles:
        for home in other_profiles():
            h, found = detect_roots(home)
            ids = _root_identities(h)
            if h and ids and ids <= seen:
                notes.append("%s is the same volume as an already detected profile (mapped drive or symlink); skipped" % home)
                continue
            if h:
                seen |= ids
                label = "%s-%s" % (name, os.path.basename(home).lower())
                if not home.lower().startswith(os.path.splitdrive(local_home())[0].lower()):
                    label = "%s-%s" % (os.path.splitdrive(home)[0].rstrip(":").lower() or "drive", os.path.basename(home).lower())
                hosts.append(dict({"name": label, "kind": "share", "_found": found}, **h))
    if probe_wsl:
        for distro in wsl_distros():
            share, homes = wsl_homes(distro)
            for wsl_home, share_home in homes:
                h, found = detect_roots(wsl_home, prefix=share.rstrip("/"))
                if not h:
                    continue
                # paths were detected through the share; the manifest wants distro-native paths with the share as fallback
                native = {}
                for key, val in h.items():
                    if isinstance(val, list):
                        native[key] = [v.replace(share, "", 1) if "=" not in v else v.split("=", 1)[0] + "=" + v.split("=", 1)[1].replace(share, "", 1) for v in val]
                    else:
                        native[key] = val.replace(share, "", 1)
                hosts.append(dict({"name": "wsl-%s" % distro.lower(), "kind": "wsl", "distro": distro, "python": "python3", "share_fallback": share, "_found": found}, **native))
    return hosts, notes


# ----------------------------------------------------------------------------
# Operator-supplied labels. Consumer login files are never an account source.
# ----------------------------------------------------------------------------

CLAIMS_BYTE_LIMIT = 1024 * 1024
CLAIM_FIELDS = {"host", "tool", "account", "plan", "monthly_usd", "billing"}
ACCOUNT_TYPES = {
    "codex": ("codex_roots", "codex", "openai", "Codex"),
    "claude-code": ("claude_roots", "claude", "anthropic", "Claude Code"),
}


def _unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("Duplicate field in account claims")
        result[name] = value
    return result


def _read_claims(path, identifiable):
    """An explicitly selected, small, private data file. Reject aliases before reading."""
    path = os.path.abspath(os.fspath(path))
    if not path.endswith(".claims.json") or safety.is_credential_file(path, allow_claims=True):
        raise ValueError("Use a separate *.claims.json file for account labels")
    if path.startswith(("//", "\\\\")) or not path.isprintable():
        raise ValueError("Account claims require a local path without control characters")
    try:
        before = os.lstat(path)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError("Account claims require a regular file without links")
        if os.name == "posix" and (before.st_uid != os.geteuid() or before.st_mode & (stat.S_IRWXG | stat.S_IRWXO)):
            raise ValueError("Account claims must be owner-only (chmod 600)")
        sys.stderr.write("Reading account claims from %s (%s). Only supply labels and prices, never keys or tokens.\n"
                         % (path, "identifiable" if identifiable else "minimised"))
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
        with os.fdopen(os.open(path, flags), "rb") as fh:
            if not os.path.samestat(before, os.fstat(fh.fileno())):
                raise ValueError("Account claims file changed while opening")
            raw = fh.read(CLAIMS_BYTE_LIMIT + 1)
    except OSError:
        raise ValueError("Cannot open account claims file") from None
    if len(raw) > CLAIMS_BYTE_LIMIT:
        raise ValueError("Account claims file exceeds 1 MiB")
    try:
        rows = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    except (ValueError, RecursionError):
        raise ValueError("Invalid account claims JSON or duplicate field") from None
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON array of account labels")
    return rows


def _label(value):
    return isinstance(value, str) and value.strip() == value and value.isprintable() and bool(value)


def _validated_claim(row, identifiable):
    """Use only explicit fields. Never echo malformed input, even on a schema error."""
    if not isinstance(row, dict) or not CLAIM_FIELDS <= row.keys() <= CLAIM_FIELDS | {"email", "orgs"}:
        raise ValueError("Use only the fields in the account claims schema")
    if not all(_label(row[k]) for k in ("host", "tool", "account", "plan", "billing")):
        raise ValueError("Invalid account label")
    if row["tool"] not in ACCOUNT_TYPES or row["billing"] not in ("subscription", "usage-based", "unknown"):
        raise ValueError("Unsupported account tool or billing class")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", row["account"]) or "@" in row["plan"]:
        raise ValueError("Use a pseudonym and a non-identifying plan name")
    monthly = row["monthly_usd"]
    if type(monthly) not in (int, float) or not 0 <= monthly <= sys.float_info.max:
        raise ValueError("Account monthly_usd must be a finite nonnegative number")
    email, orgs = row.get("email"), row.get("orgs", [])
    if "email" in row and (not _label(email) or not re.fullmatch(r"[^\s@]+@[^\s@]+", email)):
        raise ValueError("Invalid account email")
    if not isinstance(orgs, list) or not all(_label(org) for org in orgs):
        raise ValueError("Account orgs must be a list of organization names")
    _, prefix, provider, label = ACCOUNT_TYPES[row["tool"]]
    key = prefix + ":" + row["account"]
    return key, {"provider": provider, "label": email if identifiable and email else label + " account " + row["account"],
                 "plan": row["plan"], "monthly_usd": monthly, "emails": [email] if identifiable and email else [],
                 "orgs": orgs if identifiable else [], "evidence": "operator-supplied account label"}


def _claim_map(hosts, path, identifiable):
    claims = {}
    known = {(h["name"], tool) for h in hosts for tool, (roots, *_) in ACCOUNT_TYPES.items() if h.get(roots)}
    for row in _read_claims(path, identifiable):
        key, metadata = _validated_claim(row, identifiable)
        target = (row["host"], row["tool"])
        if target not in known or target in claims or key == "codex:usage-based":
            raise ValueError("Unknown or duplicate host/tool pair or reserved account name in claims")
        claims[target] = key, metadata, row["billing"]
    return claims


def draft_accounts(hosts, claims_path=None, identifiable=False):
    """Use host placeholders unless the operator supplies reviewed account labels."""
    registry, rules = {}, []
    claims = _claim_map(hosts, claims_path, identifiable) if claims_path else {}
    for h in hosts:
        if h.get("goose_roots"):
            key = "goose:%s" % h["name"]
            registry.setdefault(key, {"provider": "mixed", "label": "Goose usage on %s" % h["name"],
                                      "plan": "unknown (review provider accounts and billing)", "monthly_usd": 0,
                                      "evidence": "host placeholder; no Goose credential file was read"})
            rules.append({"when": {"tool": "goose", "host": h["name"]}, "account": key, "billing": "unknown", "confidence": "low",
                          "why": "host placeholder only; provider switching and billing are not inferred from current configuration"})
        for tool, (roots, prefix, provider, label) in ACCOUNT_TYPES.items():
            if not h.get(roots):
                continue
            claim = claims.get((h["name"], tool))
            if claim:
                key, metadata, billing = claim
                why = "operator label assumed for this host's history; review account changes over time"
            else:
                key, billing = prefix + ":" + h["name"], "unknown"
                metadata = {"provider": provider, "label": label + " login on " + h["name"],
                            "plan": "unknown (review accounts.json)", "monthly_usd": 0,
                            "evidence": "placeholder; credential files were not read"}
                why = "host placeholder only; review account and billing before use"
            if registry.setdefault(key, metadata) != metadata:
                raise ValueError("Conflicting labels for the same account")
            rules.append({"when": {"tool": tool, "host": h["name"]}, "account": key, "billing": billing,
                          "confidence": "medium" if claim else "low", "why": why})
    rules.insert(0, {"when": {"tool": "codex", "plan": "self_serve_business_usage_based"}, "account": "codex:usage-based", "billing": "usage-based", "confidence": "high",
                     "why": "the call itself is stamped usage-based; assign it to the right org in this file if you know it"})
    registry.setdefault("codex:usage-based", {"provider": "openai", "label": "Codex usage-based org", "plan": "usage-based", "monthly_usd": 0, "evidence": "rate_limits.plan_type on the calls"})
    for tool, acct, label in (("openclaw", "openclaw:api-keys", "OpenClaw gateways (API keys / local models)"), ("opencode", "opencode:provider", "opencode provider (own cost column)"),
                              ("copilot-cli", "copilot", "GitHub Copilot"), ("gemini-cli", "gemini", "Gemini CLI / Code Assist"), ("cline", "cline:provider", "Cline provider keys"),
                              ("roo-code", "cline:provider", "Cline provider keys"), ("kilo-code", "cline:provider", "Cline provider keys"), ("aider", "aider:provider", "aider provider keys"),
                              ("kimi", "kimi", "Kimi Code"), ("mistral-vibe", "mistral", "Mistral Vibe"), ("continue", "continue:provider", "Continue provider keys"), ("pi", "pi:provider", "pi provider keys")):
        registry.setdefault(acct, {"provider": "mixed", "label": label, "plan": "usage-based or bundled", "monthly_usd": 0, "evidence": "tool default; edit if a subscription applies"})
        rules.append({"when": {"tool": tool}, "account": acct, "billing": "usage-based", "confidence": "medium", "why": "tool default"})
    # no catch-all rule: a call that matches nothing is reported as `unattributed` (billing unknown) by compile_ai_logs.assign_account
    # rather than silently charged to a real account; the dashboard and study show the count so the operator can add a rule.
    src = ("operator claims, identifiable" if identifiable else "operator claims, minimised") if claims else "host placeholders"
    return {"_comment": "Drafted by detect_hosts.py from %s. Review labels, prices and rules; first match wins. This file names accounts: it is written owner-only and is not copied into study packages unless package_accounts is true." % src,
            "_sensitivity": "account metadata" if claims else "placeholders",
            "_source": src, "accounts": registry, "rules": rules}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all-profiles", action="store_true", help="also scan other user profiles and other drives")
    wsl = ap.add_mutually_exclusive_group()
    wsl.add_argument("--wsl", action="store_true", help="also probe authorized WSL profiles on Windows")
    wsl.add_argument("--no-wsl", action="store_false", dest="wsl", help="skip WSL probing (default)")
    ap.set_defaults(wsl=False)
    ap.add_argument("--read-credentials", action="store_true", help="retired; supply --claims-path instead")
    ap.add_argument("--claims-path", help="optional owner-only *.claims.json account labels")
    ap.add_argument("--identifiable", action="store_true", help="also keep e-mails and organisation titles from the selected labels file")
    a = ap.parse_args()
    if a.read_credentials:
        ap.error("--read-credentials is retired; use --claims-path with account labels or edit accounts.json")
    hosts, notes = detect_hosts(all_profiles=a.all_profiles, probe_wsl=a.wsl)
    try:
        accounts = draft_accounts(hosts, claims_path=a.claims_path, identifiable=a.identifiable)
    except ValueError as exc:
        ap.error(str(exc))
    if a.json:
        print(json.dumps({"os": platform.system(), "hosts": hosts, "accounts": accounts, "notes": notes}, indent=2))
        return
    print("OS: %s %s" % (platform.system(), platform.release()))
    for h in hosts:
        print("\n[%s] kind=%s%s" % (h["name"], h["kind"], (" distro=" + h["distro"]) if h.get("distro") else ""))
        for f in h.get("_found", []):
            print("   ", f)
    print("\naccounts:")
    for k, v in accounts["accounts"].items():
        if k.endswith(":provider") or v.get("provider") == "mixed":
            continue
        print("    %-28s %-32s %s" % (k, v.get("label"), v.get("plan")))
    for n in notes:
        print("note:", n)


if __name__ == "__main__":
    main()
