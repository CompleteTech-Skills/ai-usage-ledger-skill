"""Compare both report paths using isolated synthetic ledgers only."""
import csv
import hashlib
import json
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from fixture_env import fixture_env
from test_security import run as run_fixture

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import compile_ai_logs as compiler  # noqa: E402
import ledger  # noqa: E402
import ledger_store  # noqa: E402


class LowStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def fixture(self, kind="sqlite", capture=True):
        home = self.root / kind
        with patch.dict(os.environ, fixture_env(home), clear=True), patch.object(ledger, "local_tz_name", return_value="UTC"):
            cfg = ledger.default_config()
            cfg["prompts"]["capture"] = capture
            ledger.set_dotted(cfg, "store.kind", kind)
            ledger.save_config(cfg)
            ledger.write_manifest(cfg, [])
            rates = dict(input=1.67, output=7.99, cache_read=0.15, cache_write_5m=3.44, cache_write_1h=4.56)
            ledger.write_json_private(cfg["pricing_path"], {"models": {"fixture": rates}})
            ledger.write_json_private(cfg["accounts_path"], {})
        scans = Path(cfg["workdir"]) / "scans" / "fixture"
        scans.mkdir(parents=True)
        common = dict(tool="codex", host="private-host", session="private-session", cwd="/example/private-project")
        first = dict(common, ts="2026-01-01T00:00:00Z", date="2026-01-01", model="fixture", input_uncached=123,
                     cache_read=98, cache_write=0, output=12, total=233, request_id="first")
        last = dict(first, ts="2026-01-01T01:00:00Z", request_id="last")
        placeholder = dict(first, model="<synthetic>", total=0, request_id="placeholder")
        rows = {"events": [last, first, first, placeholder],
                "sessions": [dict(common, first_ts=first["ts"], last_ts=last["ts"], title="private-title")],
                "prompts": [dict(common, ts=first["ts"], text="private-prompt")]}
        for table, records in rows.items():
            (scans / (table + ".fixture.jsonl")).write_text(
                "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
        return home

    @staticmethod
    def cli(home, *args):
        result = run_fixture([sys.executable, str(SCRIPTS / "ledger.py"), *args], env=fixture_env(home), timeout=60)
        if result.returncode:
            raise AssertionError(result.stderr)

    def snapshot(self, work):
        compiled = work / "compiled"
        data = {p.name: p.read_bytes() for p in compiled.glob("*.csv")}
        data["all_prompts.jsonl"] = (compiled / "all_prompts.jsonl").read_bytes()
        study = next((work / "reports").glob("*/USAGE_REPORT.md")).read_bytes()
        for name in ("summary.json", "analysis.json"):
            # Verify the study's hashes before normalising per-run generation times.
            raw = (compiled / name).read_bytes()
            digest = hashlib.sha256(raw).hexdigest().encode()
            self.assertIn(digest, study)
            study = study.replace(digest, name.encode())
            data[name] = json.loads(raw)
            del data[name]["generated"]
        data["study"] = study
        self.assertTrue((compiled / "agent-ledger.html").is_file())
        self.assertTrue(list((work / "reports").glob("*.zip")))
        return data

    def test_rebuild_matches_default_and_preserves_prior_exports(self):
        home = self.fixture()
        work = home / "ledger"
        roots = [work, work / "anonymized"]
        run = ("run", "--no-scan", "--no-detect", "--anonymize")
        self.cli(home, *run)
        expected = [self.snapshot(root) for root in roots]
        private_map = json.loads((home / "anonymize-map.json").read_text(encoding="utf-8"))
        exports = [file for root in roots for file in (root / "store-export").glob("*.jsonl")]
        self.assertEqual(len(exports), 5)
        for file in exports:
            file.write_bytes(b"previous export")
        for root in roots:
            for p in (root / "compiled").iterdir():
                if p.is_file():
                    p.write_bytes(b"stale")
            next((root / "reports").glob("*/USAGE_REPORT.md")).write_bytes(b"stale")
        self.cli(home, *run, "--low-storage")
        self.assertEqual([self.snapshot(root) for root in roots], expected)
        self.assertEqual(json.loads((home / "anonymize-map.json").read_text(encoding="utf-8")), private_map)
        self.assertTrue(all(p.read_bytes() == b"previous export" for p in exports))
        self.assertFalse(list(work.rglob(".ledger-report-*")))
        summary = expected[0]["summary.json"]
        self.assertEqual((summary["events"], summary["total"]["total"], summary["prompts"]), (2, 466, 1))
        self.assertEqual(summary["total"]["api_cost_usd"], 0.0006)
        with (work / "compiled/all_events.csv").open(encoding="utf-8", newline="") as f:
            events = list(csv.DictReader(f))
        self.assertEqual([row["request_id"] for row in events], ["first", "last"])
        self.assertEqual(events[0]["api_cost_usd"], "0.000316")
        self.assertIn(b"private-prompt", expected[0]["all_prompts.jsonl"])
        self.assertEqual(expected[1]["all_prompts.jsonl"], b"")
        self.assertNotIn("private-", str(expected[1]))
        if os.name == "posix":
            for path in [home / "anonymize-map.json", *(root / "compiled/all_events.csv" for root in roots)]:
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with closing(ledger_store.Store.open("sqlite", str(home / "ledger.sqlite"))) as st:
            self.assertEqual(st.counts(), dict(events=3, sessions=1, prompts=1, runs=2))

    def test_concurrent_file_stores_without_prompt_consent(self):
        homes = [self.fixture(kind, capture=False) for kind in ("json", "csv")]
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(self.cli, home, "run", "--no-scan", "--no-detect", "--low-storage") for home in homes]
            for job in jobs:
                job.result()
        for home in homes:
            work = home / "ledger"
            self.assertFalse((work / "store-export").exists())
            self.assertFalse(list(work.rglob(".ledger-report-*")))
            data = self.snapshot(work)
            self.assertEqual(data["summary.json"]["events"], 2)
            self.assertEqual(data["all_prompts.jsonl"], b"")
            self.cli(home, "export", "--table", "events", "--format", "jsonl", "--out", str(home / "explicit.jsonl"))
            self.assertEqual(len((home / "explicit.jsonl").read_bytes().splitlines()), 3)

    def test_failed_or_interrupted_compiler_preserves_completed_files(self):
        home = self.fixture()
        work = home / "ledger"
        paths = ["store-export/events.store.jsonl", "compiled/all_events.csv", "compiled/all_events.unsorted.csv",
                 "reports/study.zip", "scans/fixture/events.fixture.jsonl", "anonymized/compiled/all_events.csv",
                 "anonymized/store-export/events.anon.jsonl", "anonymized/compiled/.ledger-report-other/keep"]
        with closing(ledger_store.Store.open("sqlite", str(home / "ledger.sqlite"))) as st:
            st.ingest_events_file(work / "scans/fixture/events.fixture.jsonl")
            for name in paths:
                p = work / name
                p.parent.mkdir(parents=True, exist_ok=True)
                if not p.exists():
                    p.write_bytes(b"preserve")
            (home / "archive").mkdir()
            (home / "archive/source").write_bytes(b"source")

            def persistent_files():
                # SQLite updates reader markers in shared memory even on read-only queries.
                return {p: p.read_bytes() for p in home.rglob("*") if p.is_file() and p.name != "ledger.sqlite-shm"}

            before = persistent_files()
            for exception, folder, an in [(KeyboardInterrupt, work, None),
                                          (OSError, work / "anonymized", ledger.anonymize.Anonymizer("fixture"))]:
                with patch.object(compiler, "price_event", side_effect=exception), self.assertRaises(exception):
                    ledger._compile_from_store(st, str(folder), "inventory.*.json", str(home / "pricing.json"),
                                               str(home / "accounts.json"), str(home / "manifest.json"), an)
                self.assertEqual(persistent_files(), before)
                self.assertEqual(list(work.rglob(".ledger-report-*")), [work / "anonymized/compiled/.ledger-report-other"])

    def test_late_publish_failure_restores_replaced_files_and_withdraws_new_ones(self):
        work = self.root / "work"
        output = work / "reports"
        output.mkdir(parents=True)
        for name in ("a.zip", "c.zip", "unrelated"):
            (output / name).write_bytes(b"old")
        replace = os.replace

        def fail_during_replace(src, dest):
            if Path(dest) == output / "c.zip" and Path(src).parent == stage / "reports":
                raise KeyboardInterrupt
            replace(src, dest)

        with tempfile.TemporaryDirectory(prefix=".ledger-report-", dir=work) as scratch:
            stage = Path(scratch)
            (stage / "reports").mkdir()
            for name in ("a.zip", "b.zip", "c.zip"):
                (stage / "reports" / name).write_bytes(b"new")
            with patch.object(os, "replace", side_effect=fail_during_replace), self.assertRaises(KeyboardInterrupt):
                ledger._publish_reports(scratch, str(work))
        self.assertEqual({p.name: p.read_bytes() for p in output.iterdir()},
                         {"a.zip": b"old", "c.zip": b"old", "unrelated": b"old"})
        self.assertFalse(list(work.glob(".ledger-report-*")))

    def test_build_guard_preserves_existing_package_and_tables(self):
        home = self.fixture()
        work = home / "ledger"
        run = ("run", "--no-scan", "--no-detect", "--low-storage")
        self.cli(home, *run)
        package = next((work / "reports").glob("*/USAGE_REPORT.md")).parent
        (package / "accounts.json").write_bytes(b"old account map")
        before = {p: p.read_bytes() for p in work.rglob("*") if p.is_file()}
        with self.assertRaisesRegex(AssertionError, "already contains an account map"):
            self.cli(home, *run)
        self.assertEqual({p: p.read_bytes() for p in work.rglob("*") if p.is_file()}, before)
        self.assertFalse(list(work.glob(".ledger-report-*")))

    def test_failed_rollback_keeps_recovery_copy_outside_scratch(self):
        target = self.root / "compiled" / "summary.json"
        target.parent.mkdir()
        target.write_bytes(b"original")
        replace = os.replace

        def locked(src, dest):
            if Path(dest) == target:
                raise PermissionError("busy")
            replace(src, dest)

        with tempfile.TemporaryDirectory(prefix=".ledger-report-", dir=self.root) as scratch:
            (Path(scratch) / "compiled").mkdir()
            (Path(scratch) / "compiled/summary.json").write_bytes(b"new")
            with patch.object(os, "replace", side_effect=locked), self.assertRaisesRegex(OSError, "rollback incomplete"):
                ledger._publish_reports(scratch, str(self.root))
        previous = Path(scratch + "-previous") / "compiled/summary.json"
        self.assertEqual(previous.read_bytes(), b"original")

    def test_scheduled_wrapper_cannot_change_mode(self):
        home = self.fixture()
        with self.assertRaisesRegex(AssertionError, "one-shot options.*--low-storage"):
            self.cli(home, "run", "--scheduled", "--low-storage")
        for options, reason in ((["--anonymize"], "wrapper flags"), (["--until", "2099-01-01"], "wrapper expiry")):
            with self.subTest(options=options), self.assertRaisesRegex(AssertionError, reason + ".*python3 scripts/ledger.py schedule install"):
                self.cli(home, "run", "--scheduled", *options)
        self.assertFalse((home / "ledger.sqlite").exists())
