"""Minimal process environment for synthetic fixtures, independent of the operator's profile."""
import os


def fixture_env(home):
    """Keep only platform tools, temp paths and locale. Use an isolated home for app discovery."""
    home = os.path.abspath(home)
    env = {}
    for key in ("PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL"):
        value = os.getenv(key)
        if value is not None:
            env[key] = value
    env.update(
        HOME=home,
        USERPROFILE=home,
        AI_USAGE_LEDGER_HOME=home,
        XDG_CONFIG_HOME=os.path.join(home, ".config"),
        XDG_DATA_HOME=os.path.join(home, ".local", "share"),
        XDG_CACHE_HOME=os.path.join(home, ".cache"),
        APPDATA=os.path.join(home, "AppData", "Roaming"),
        LOCALAPPDATA=os.path.join(home, "AppData", "Local"),
    )
    return env
