"""Account labels are explicit inputs. No live profiles or provider files are used."""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import detect_hosts  # noqa: E402
import ledger  # noqa: E402


class AccountClaims(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "sample.claims.json"
        self.hosts = [{"name": "workstation", "codex_roots": ["one", "two"], "claude_roots": ["three"]}]
        self.rows = json.loads((ROOT / "templates/claims.example.json").read_text(encoding="utf-8"))
        self.rows[0].update(email="user@example.com", orgs=["Example Org"])
        self.write(self.rows)
        self.stderr = io.StringIO()
        redirect = contextlib.redirect_stderr(self.stderr)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def write(self, value):
        self.path.write_text(json.dumps(value), encoding="utf-8")
        self.path.chmod(0o600)

    def draft(self, identifiable=False):
        return detect_hosts.draft_accounts(self.hosts, claims_path=self.path, identifiable=identifiable)

    def test_default_does_not_open_files_and_drafts_one_rule_per_host_tool(self):
        with patch("builtins.open", side_effect=AssertionError), patch("os.open", side_effect=AssertionError):
            result = detect_hosts.draft_accounts(self.hosts)
        rules = [r for r in result["rules"] if r["when"].get("host")]
        self.assertEqual([r["account"] for r in rules], ["codex:workstation", "claude:workstation"])
        self.assertEqual(result["_source"], "host placeholders")

    def test_separate_identity_consent_and_usage_priority(self):
        minimal = self.draft()
        self.assertNotIn("user@example.com", json.dumps(minimal))
        self.assertNotIn("Example Org", json.dumps(minimal))
        self.assertEqual(minimal["rules"][0]["account"], "codex:usage-based")
        self.assertEqual(minimal["accounts"]["codex:research"]["monthly_usd"], 20)
        self.assertEqual(minimal["accounts"]["claude:team"]["monthly_usd"], 0)
        self.assertEqual(minimal["rules"][2]["billing"], "usage-based")
        identified = self.draft(True)
        self.assertEqual(identified["accounts"]["codex:research"]["emails"], ["user@example.com"])
        self.assertEqual(identified["accounts"]["codex:research"]["orgs"], ["Example Org"])
        self.assertIn("minimised", self.stderr.getvalue())
        self.assertIn("identifiable", self.stderr.getvalue())
        self.assertNotIn("user@example.com", self.stderr.getvalue())

    def test_reject_inconsistent_or_unreviewed_labels(self):
        for changes in ({"host": "absent"}, {"account": "usage-based"}, {"tool": "other"},
                        {"plan": "person@example.com"}, {"orgs": [1]}, {"account": "a/b"},
                        {"billing": "guessed"}, {"monthly_usd": -1}, {"monthly_usd": True},
                        {"monthly_usd": float("nan")}, {"monthly_usd": float("inf")},
                        {"email": "invalid"}, {"tokens": "unreviewed"}):
            with self.subTest(changes=changes):
                self.write([dict(self.rows[0], **changes)])
                with self.assertRaises(ValueError) as err:
                    self.draft(True)
                self.assertNotIn("unreviewed", str(err.exception))
        for bad in ([], {}, [None], [self.rows[0]] * 2):
            self.write(bad)
            with self.assertRaises(ValueError):
                self.draft()

    def test_reject_duplicate_keys_and_oversize(self):
        self.path.write_text('[{"host":"one","host":"two"}]', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.draft()
        with patch.object(detect_hosts, "CLAIMS_BYTE_LIMIT", 4):
            with self.assertRaisesRegex(ValueError, "exceeds"):
                self.draft()

    def test_reject_login_files_before_open(self):
        with patch("os.open", side_effect=AssertionError):
            for name in ("auth.json", ".claude.json", "token.claims.json"):
                with self.assertRaises(ValueError):
                    detect_hosts.draft_accounts(self.hosts, claims_path=self.path.with_name(name))

    @unittest.skipUnless(os.name == "posix", "POSIX file restrictions")
    def test_reject_loose_mode_links_and_special_files(self):
        self.path.chmod(0o640)
        with self.assertRaisesRegex(ValueError, "owner-only"):
            self.draft()
        self.path.chmod(0o600)
        other = self.path.with_name("other.json")
        os.link(self.path, other)
        with self.assertRaises(ValueError):
            self.draft()
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(ValueError):
            self.draft()
        self.path.unlink()
        os.mkfifo(self.path)
        with self.assertRaises(ValueError):
            self.draft()

    def test_retired_option_refused_before_discovery(self):
        with patch.object(detect_hosts, "detect_hosts", side_effect=AssertionError), \
                patch.object(sys, "argv", ["detect_hosts.py", "--read-credentials"]):
            with self.assertRaises(SystemExit) as err:
                detect_hosts.main()
        self.assertEqual(err.exception.code, 2)
        self.assertIn("--claims-path", self.stderr.getvalue())

    def test_standalone_wsl_discovery_is_explicit(self):
        for args, expected in (([], False), (["--wsl"], True), (["--no-wsl"], False)):
            with patch.object(detect_hosts, "detect_hosts", return_value=([], [])) as discover, \
                    patch.object(sys, "argv", ["detect_hosts.py", *args]), contextlib.redirect_stdout(io.StringIO()):
                detect_hosts.main()
                discover.assert_called_once_with(all_profiles=False, probe_wsl=expected)

    def test_retired_saved_preference_keeps_edited_map(self):
        cfg = {"accounts": {"from_credentials": True, "identifiable": False, "explicit": True},
               "accounts_path": str(self.path)}
        previous = ledger.migrate_config(cfg)["accounts"].copy()
        self.assertNotIn("from_credentials", previous)
        self.assertFalse(previous["claims_path"])
        self.assertIsNone(ledger._account_draft_reason(cfg, previous, False))
        self.assertIn("retired", self.stderr.getvalue())

    def test_consumer_files_and_claims_are_not_account_maps(self):
        import analyze_events
        import compile_ai_logs
        import ledger_query
        import safety
        login = self.path.with_name("auth.json")
        login.write_text("{}", encoding="utf-8")
        inputs = [login, self.path]
        if os.name == "posix":
            alias = login.with_name("registry.json")
            alias.symlink_to(login)
            inputs.append(alias)
            other = login.with_name("counter.sqlite")
            os.link(login, other)
            inputs.append(other)
        with patch("builtins.open", side_effect=AssertionError):
            for source in inputs:
                self.assertTrue(compile_ai_logs.private_source(source))
                with self.assertRaises(safety.UnsafeValue):
                    analyze_events._read_thread_counters(source)
                with self.assertRaises(safety.UnsafeValue):
                    compile_ai_logs.load_accounts(source)
                with self.assertRaises(safety.UnsafeValue):
                    ledger_query.attach_accounts(None, source)

    def test_build_rejects_private_sources_and_unapproved_stale_account_maps(self):
        import run_pipeline
        import safety
        root = self.path.parent
        manifest = root / "manifest.json"
        settings = {"hosts": [], "package_prefix": "study", "snapshot_date": "2026-01-01"}
        package = root / "reports" / "study_2026-01-01"
        package.mkdir(parents=True)
        stale = package / "accounts.json"
        stale.write_text("{}", encoding="utf-8")
        with patch.object(sys, "argv", ["pipeline", "--manifest", str(manifest), "--only", "build"]), \
                patch.object(run_pipeline, "run", side_effect=AssertionError):
            for accounts, include in ((self.path, True), (stale, "false"), (stale, False)):
                manifest.write_text(json.dumps(dict(settings, accounts=str(accounts), package_accounts=include)), encoding="utf-8")
                with self.assertRaises(safety.UnsafeValue):
                    run_pipeline.main()
        self.assertEqual(stale.read_text(encoding="utf-8"), "{}")
        self.assertFalse(package.with_suffix(".zip").exists())

    def test_scan_rejects_output_escape_before_launch(self):
        import run_pipeline
        import safety
        with patch.object(run_pipeline, "run", side_effect=AssertionError):
            with self.assertRaises(safety.UnsafeValue):
                run_pipeline.scan_host({"name": "../outside"}, self.path.parent)

    def test_stale_counter_is_never_used_after_failed_refresh(self):
        import run_pipeline
        import safety
        scans = self.path.parent / "scans"
        work = scans / "synthetic"
        work.mkdir(parents=True)
        counter = work / "stats-cache.json"
        counter.write_text("{}", encoding="utf-8")
        host = {"name": "synthetic", "claude_stats_cache": str(self.path.parent / "missing.json")}
        with patch.object(run_pipeline, "run"), self.assertRaisesRegex(safety.UnsafeValue, "refresh"):
            run_pipeline.scan_host(host, scans)
        self.assertEqual(counter.read_text(encoding="utf-8"), "{}")

    @unittest.skipUnless(os.name == "posix", "requires POSIX file links")
    def test_counter_destination_cannot_replace_a_linked_file(self):
        import run_pipeline
        import safety
        scans = self.path.parent / "scans"
        work = scans / "synthetic"
        work.mkdir(parents=True)
        counter = work / "stats-cache.json"
        original = self.path.read_bytes()
        host = {"name": "synthetic", "claude_stats_cache": str(self.path.parent / "usage.json")}
        for link in (os.link, os.symlink):
            link(self.path, counter)
            with patch.object(run_pipeline, "run", side_effect=AssertionError), self.assertRaises(safety.UnsafeValue):
                run_pipeline.scan_host(host, scans)
            counter.unlink()
            self.assertEqual(self.path.read_bytes(), original)

    def test_command_boundaries_reject_unexpected_programs(self):
        import run_pipeline
        with patch("subprocess.run", side_effect=AssertionError):
            for launch in (ledger.run, run_pipeline.run):
                with self.assertRaises(SystemExit):
                    launch(["other", "--help"])
                with self.assertRaises(SystemExit):
                    launch("other --help")
                with self.assertRaises(TypeError):
                    launch([sys.executable, "--help"], shell=True)
