# Finding the logs and the accounts

## Boundaries

| Boundary | Rule |
|---|---|
| Whose data | Scan only profiles, drives, distros and hosts the operator owns or has explicit permission to audit. Record consent before including anyone else's profile, server account or container. Leave unapproved roots out of the manifest and list the exclusions. |
| Other profiles and drives, WSL | Onboarding and standalone detection default to the operator's own local profile. Additional profiles and drives require `detect.all_profiles=y` or `detect_hosts.py --all-profiles`. WSL requires separate approval via `detect.wsl=y` or `detect_hosts.py --wsl`. The existing `--no-wsl` flag explicitly retains the default. |
| SSH hosts | Only hosts the operator names (at the prompt or in `config.json` `extra_hosts`), with an account they already hold; the skill never discovers hosts, never widens a login and never escalates. |
| Account attribution | Use per-host placeholders by default. The operator may supply a sanitised claims file or edit the private account registry. Keep identifiers pseudonymous unless the operator separately requests identifiable labels. Never inspect consumer login files or their backups. |
| Prompt text | The ledger holds counts and metadata by default. `prompts.capture` adds typed text to the store. Independently, `archive.raw_logs` can copy entire conversations even when prompt capture is off. Both options default off. |
| Escalation | Never `sudo`, never run as another user, never change permissions, never mount or copy a locked directory to get past an access error. A root that cannot be read as the current user is an exclusion: record the path, the reason and the date, and move on. |
| Outputs | Keep outputs private. SSH transfers the scanner to named hosts and returns scan results and any requested counters or archived logs. Before sharing, build an anonymised copy with `ledger.py run --anonymize` and check it with `ledger.py publish-check <dir>`. |

`scripts/detect_hosts.py` does the routine part of this automatically and `ledger.py init` runs it during onboarding. Read on for what it looks for, what it cannot see, and how to check its output.

## What the detector covers

| Platform | Home directories | Extra locations |
|---|---|---|
| Windows | `%USERPROFILE%`, plus other profiles under `Users` on mounted drives with `--all-profiles` | `%APPDATA%\{Code, Code - Insiders, VSCodium, Cursor, Windsurf, Trae, Kiro, Antigravity}\User\globalStorage` for Cline / Roo / Kilo and `%LOCALAPPDATA%` tools |
| WSL | With WSL detection enabled, every distro from `wsl.exe -l -q` except Docker distros and every home under its `/home` directory | `~/.vscode-server/data/User/globalStorage`, `~/.cursor-server/...` for remote-mode extensions. The manifest uses distro paths with the share as `share_fallback`. |
| macOS | `$HOME`, plus other profiles under `/Users` with `--all-profiles` | `~/Library/Application Support/<editor>/User/globalStorage` |
| Linux | `$HOME`, plus other profiles under `/home` with `--all-profiles` | `~/.config/<editor>/User/globalStorage`, `~/.vscode-server/...` |

Per home it checks, in order: `CODEX_HOME` or `~/.codex` (needs `sessions/` or `archived_sessions/`; `state_5.sqlite` noted), `~/.claude` (needs `projects/`; `stats-cache.json` noted), `COPILOT_HOME` or `~/.copilot/session-state`, `GEMINI_DATA_DIR` or `~/.gemini/tmp`, `QWEN_DATA_DIR` or `~/.qwen/history`, `KIMI_DATA_DIR` / `KIMI_SHARE_DIR` / `~/.kimi` / `~/.kimi-code`, `VIBE_HOME` or `~/.vibe/logs/session`, `~/.continue/dev_data`, `PI_AGENT_DIR` or `~/.pi/agent/sessions`, `OPENCODE_DATA_DIR` or `~/.local/share/opencode/opencode.db`, `OPENCLAW_DIR` or `~/.openclaw/agents`, the Cline family under each editor's global storage and `~/.cline`, and generic roots for Codebuff (`~/.config/manicode`), Droid (`~/.factory/sessions`), Amp, LM Studio, OpenHands, Grok, Hermes and Zcode. Environment overrides apply only to the profile the detector runs as.

Two profiles that resolve to the same directory (a mapped or `subst` drive letter, a bind mount, a symlinked home) are reported once; the note `same volume as an already detected profile` explains the skip. Without that rule every call would be stored twice under two host names.

What it does not do: read anything that needs elevation, follow SSH (name those hosts at the prompt or in `config.json` `extra_hosts`), or find gateway logs kept outside a home directory (`/srv`, `/opt`, containers). Use the sweep below for those and add them to the manifest by hand.

## Where each tool keeps usage

Here `~` represents an approved profile on its own host, including a WSL distro or a backed-up profile. Use concrete paths in the manifest.

| Tool | Per-call records (class A) | Tool's own counter (class B) | Prompt source if enabled |
|---|---|---|---|
| Claude Code | `~/.claude/projects/**/*.jsonl` | `~/.claude/stats-cache.json` | `~/.claude/history.jsonl` |
| Codex (CLI, Desktop, VS Code) | `~/.codex/sessions/**/rollout-*.jsonl`, `~/.codex/archived_sessions/` | `~/.codex/state_5.sqlite` | `~/.codex/history.jsonl` |
| Copilot CLI | `~/.copilot/session-state/*/events.jsonl` | `~/.copilot/session-store.db` | In events |
| opencode | `~/.local/share/opencode/opencode.db` | Same database | In messages |
| OpenClaw | `<deploy>/config/agents/*/sessions/*.jsonl` | – | In sessions |
| Antigravity / Gemini | `~/.gemini/antigravity/conversations/*.db` (protobuf blobs with no usable token counts) | – | – |
| Cursor / Cline / Continue | See the harness catalog in the [reference index](../SKILL.md#references) for editor-specific formats | – | – |

## Sweep commands

For a manual inventory on Windows Git Bash or a POSIX shell, supply a single approved directory. Review any access errors as coverage gaps. Repeat only for separately authorised locations.

```bash
root=/path/to/approved/profile
find "$root" -maxdepth 7 \( -name node_modules -o -name .git \) -prune -o \
  \( -type d \( -name .claude -o -name .codex -o -name .copilot -o -name .gemini -o -name .opencode \) \
     -o -type f \( -name history.jsonl -o -name 'rollout-*.jsonl' -o -name stats-cache.json \) \) -print
```

Keep Claude roots with `projects/` and Codex roots with `sessions/` or `archived_sessions/`. Repository-local settings alone provide no usage evidence.

Extend the sweep with the other names from `harness-catalog.md`: dot-dirs `.gemini .qwen .kimi .kimi-code .vibe .continue .pi .factory .amp .grok .hermes .zcode .cline .cursor .codeium .kiro .lmstudio .ollama .openhands .aider*`; VS Code storage `*/User/globalStorage/{saoudrizwan.claude-dev,rooveterinaryinc.roo-cline,kilocode.kilo-code}` and `*/User/workspaceStorage/*/chatSessions`; app data `Cursor/User/globalStorage/state.vscdb`, `Zed/threads`, `JetBrains/*/workspace`, `~/.config/manicode`, `~/.local/share/{opencode,amp,kilo,goose,crush,zed}`; and files `.aider.chat.history.md`, `tokensGenerated.jsonl`, `wire.jsonl`, `ui_messages.json`, `chat-messages.json`, `sessions.db`, `state.db`, `grok.db`.

Inside WSL: `find ~ -maxdepth 5 -type d \( -name .claude -o -name .codex \)`; also check `~/.local/share` and `~/.config`.

Remote hosts over SSH: only on a host the operator has named and holds an account on, and only after they have confirmed they are authorised to audit it. Run the same `find` under that account's own home. Do not `ls /home` or read other users' homes, and do not open gateway or container session logs in `/srv`, `/opt`, `/var/lib` or under `podman ps` / `docker ps`, unless the operator confirms those services and containers are theirs (or their owner has consented) and the paths are readable as the login user. Never use `sudo`, `su`, a shared root key or a permission change to get past an access error: note the path and the reason, record it as excluded, and leave the root out of the manifest.

Size first: `du -sh` each candidate. Codex trees of tens of GB are normal; the scanner streams them but a WSL tree scanned over the `\\wsl$` share is roughly four times slower than scanning inside the distro.

## Account attribution without login files

By default, `ledger.py init` drafts per-host placeholders in the private `accounts.json` registry. Confirm plan, price and billing dates with the operator before relying on account totals. Keep the draft pseudonymous. Never supply consumer OAuth files, login snapshots or tokens for attribution.

For a new draft from operator-supplied metadata, use [the synthetic claims example](../templates/claims.example.json) as a model. Create a private local file ending in `.claims.json` outside the checkout. Use mode `0600` on POSIX. Symbolic and hard links are refused. Use a nonempty UTF-8 JSON array no larger than 1 MiB with at most one row per detected host and tool pair. Include only the reviewed fields below.

| Field | What to enter |
|---|---|
| `host`, `tool` | Exact detected host name and either `codex` or `claude-code` |
| `account` | Stable pseudonym of 1 to 32 ASCII letters, digits, hyphens or underscores. Codex reserves `usage-based` for calls with a metered plan stamp. |
| `plan`, `monthly_usd` | Non-identifying plan name and finite, nonnegative monthly price in USD confirmed by the operator |
| `billing` | `subscription`, `usage-based` or `unknown` |
| `email`, `orgs` | Optional email address and list of organisation names. Omit both unless the operator requests identifiable output. |

After the onboarding disclosure and explicit approval, pass the file path as `--set accounts.claims_path=/path/to/private/ledger.claims.json` to `ledger.py init`, or as `--claims-path` to `detect_hosts.py` for a draft. Identifiable labels require separate consent via `--set accounts.identifiable=y` or `--identifiable`, respectively. Keep draft output private. The old `accounts.from_credentials=y` and `--read-credentials` options are refused. Review any existing registry for historical personal data before reusing it.

The claims file supplies an initial draft. Repeating onboarding with unchanged account preferences preserves existing rules, so editing the claims file in place does not refresh them. For corrections or project and date-specific attribution, edit the private registry directly. Use [the account template](../templates/accounts.example.json) for the rule format. Keep account evidence free of login paths, tokens and personal identifiers. Review the updated report with `ledger.py run --no-scan` when the ledger already contains the relevant events.

## Attribution rules you can defend

The first matching rule wins. Record a `why` and confidence for each rule.

1. Put per-call billing evidence first. Codex `rate_limits.plan_type` can establish usage-based billing without establishing who owns the account.
2. Match a documented account change by host, project and effective dates before a broader host rule.
3. Use a host-wide rule only when the operator confirms a single account for the whole remaining period. Label inferred historical coverage with its uncertainty.
4. Leave unmatched usage unattributed with unknown billing. Identity changes can invalidate earlier assumptions. Record the evidence for each change and keep distinct accounts separate.

## mini-SWE-agent: discovery is not source consent

The detector reports a disabled candidate for `last_mini_run.traj.json` under
`MSWEA_GLOBAL_CONFIG_DIR` or the platform's mini-SWE config directory. It does not
read `.env` or credentials and never automatically enables this source. Other
`agent.output_path` directories and usage exports must be explicitly selected.

Add approved paths as a host's `mini_swe_roots` in the existing `extra_hosts`
configuration (or use a reviewed manifest without rediscovery). The dedicated
`--mini-swe-root` flag accepts a trajectory file or a narrow directory of
`*.traj.json`, `*.usage.json`, and `*.usage.jsonl`. Source directories are not
recursively added to generic sniffing. Remove these roots or use the normal
skip-tool filter to disable collection; no scheduler is installed.

The mini-SWE-agent guide in the [reference index](../SKILL.md#references) covers exact platform paths,
configuration, exporter opt-in, default-file overwrite limitations, and
verification commands.

## Goose native roots

The dedicated `goose_roots` manifest field and `--goose-root` scanner argument
accept an absolute session directory or database file, optionally
`namespace=/absolute/path`. Detection follows audited Goose 1.54.0 paths:
Linux and macOS use `$XDG_DATA_HOME/goose/sessions` or
`~/.local/share/goose/sessions`; Windows uses the roaming Known Folder at
`%APPDATA%\Block\goose\data\sessions`. An absolute `GOOSE_PATH_ROOT` wins
and yields `<root>/data/sessions`. The macOS strategy is XDG, not Apple app-data.

These named locations are checked only within the already approved profile scope.
Current-process overrides are not applied to other profiles. No binary is run,
credentials loaded, unrelated tree searched or schedule enabled. Existing
`--tools goose`/`--skip-tools goose` filtering works. Read the Goose guide in the
[reference index](../SKILL.md#references) before collection. The WAL-safe reader creates a private, transient raw database
snapshot while retaining only usage metadata, and older schemas/exports are
coverage-only. Namespace/host stability is required for deduplication.
