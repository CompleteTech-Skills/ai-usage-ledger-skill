"""Synthetic regressions for preserving native parser usage and cost evidence."""

import contextlib
import importlib.util
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("evidence_compiler", ROOT / "scripts/compile_ai_logs.py")
assert SPEC and SPEC.loader
compiler = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(compiler)

import ledger_store  # noqa: E402 -- compiler makes its sibling modules importable


class ParserEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def write(self, path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    @staticmethod
    def claude_row(*, message_id=None, uuid=None, second=1):
        row = {
            "type": "assistant", "sessionId": "synthetic-session",
            "timestamp": f"2026-10-25T00:00:{second:02d}Z",
            "message": {"model": "synthetic", "usage": {"input_tokens": 10, "output_tokens": 2}},
        }
        if message_id is not None:
            row["message"]["id"] = message_id
        if uuid is not None:
            row["uuid"] = uuid
        return row

    def scan_claude(self, files):
        for name, rows in files.items():
            self.write(self.root / "projects" / "fixture" / name, rows)
        output = io.StringIO()
        stats = compiler.Stats()
        seen = set()
        compiler.scan_claude(str(self.root), "fixture", output, stats, seen, [])
        return [json.loads(line) for line in output.getvalue().splitlines()], stats

    def test_codex_thread_projection_is_limited_to_known_fields(self):
        # The URI must preserve literal fragment markers in a local directory.
        root = self.root / "synthetic #1"
        root.mkdir()
        database = root / "state_5.sqlite"
        with contextlib.closing(sqlite3.connect(database)) as db:
            db.execute('CREATE TABLE threads (model, "unrelated field", id, tokens_used)')
            db.execute("INSERT INTO threads VALUES (?, ?, ?, ?)", ("test", "omit", "session", 42))
            db.commit()
        before = database.read_bytes()
        self.assertEqual(compiler.load_codex_threads(root), {
            "session": {"id": "session", "model": "test", "tokens_used": 42},
        })
        self.assertEqual(database.read_bytes(), before)

    def test_codex_missing_id_does_not_treat_another_column_as_identity(self):
        with contextlib.closing(sqlite3.connect(self.root / "state_5.sqlite")) as db:
            db.execute("CREATE TABLE threads (model, tokens_used)")
            db.execute("INSERT INTO threads VALUES ('fixture', 42)")
            db.commit()
        with contextlib.redirect_stderr(io.StringIO()) as warning:
            self.assertEqual(compiler.load_codex_threads(self.root), {})
        self.assertIn("missing threads.id", warning.getvalue())

    def test_broad_json_scanners_exclude_credential_alias_before_open(self):
        root = self.root / "fixture-tool"
        alias = root / "chats" / "session-alias.json"
        alias.parent.mkdir(parents=True)
        source = self.root / "auth.json"
        self.write(source, [{"usage": {"input_tokens": 1, "output_tokens": 2}}])
        try:
            alias.symlink_to(source)
        except OSError:
            self.skipTest("symlink creation unavailable")
        args = (str(root), "fixture", io.StringIO(), compiler.Stats(), [], io.StringIO())
        with mock.patch.object(compiler, "open", create=True) as reader:
            self.assertEqual(compiler.scan_generic(*args, tool="generic"), 1)
            compiler.scan_gemini(*args)
            (root / "ui_messages.json").symlink_to(source)
            (root / "meta.json").symlink_to(source)
            compiler.scan_cline(*args)
            compiler.scan_vibe(*args)
            reader.assert_not_called()

    def test_generic_root_must_not_resolve_to_a_broad_directory(self):
        broad = self.root / "Documents"
        broad.mkdir()
        alias = self.root / "fixture-tool"
        try:
            alias.symlink_to(broad, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable")
        with self.assertRaisesRegex(SystemExit, "generic root"):
            compiler._generic_specs([str(alias)])

    def test_copilot_prefers_shutdown_usage_but_keeps_incomplete_sessions(self):
        sessions = self.root / "session-state"
        rows = [
            {"type": "session.start", "data": {"context": {"cwd": "workspace"}}},
            {"type": "session.auto_mode_resolved", "data": {"chosenModel": "first"}},
            {"type": "session.model_change", "data": {"newModel": "second"}},
            {"type": "user.message", "data": {"content": "fixture"}},
            {"type": "tool.execution_start"},
            {"type": "assistant.message", "data": {"outputTokens": 4}},
        ]
        details = {"input": {"tokenCount": 20}, "output": {"tokenCount": 5}}
        self.write(sessions / "complete" / "events.jsonl", rows + [
            {"type": "session.shutdown", "data": {"tokenDetails": details}},
        ])
        self.write(sessions / "partial" / "events.jsonl", rows)
        output, prompts, metadata = io.StringIO(), io.StringIO(), []
        compiler.scan_copilot(str(self.root), "fixture", output, compiler.Stats(), metadata, prompts)
        events = {event["session"]: event for event in map(json.loads, output.getvalue().splitlines())}
        self.assertEqual(events["complete"]["total"], 25)
        self.assertEqual(events["partial"]["total"], 4)
        self.assertTrue(events["partial"]["partial"])
        self.assertEqual(len(prompts.getvalue().splitlines()), 2)
        for session in metadata:
            self.assertEqual((session["model"], session["tool_calls"], session["user_msgs"]), ("second", 1, 1))

    def test_report_filters_placeholders_and_deduplicates_goose_per_host(self):
        record = {"tool": "goose", "host": "one", "request_id": "fixture", "total": 42}
        other = dict(record, host="two")
        self.write(self.root / "a.jsonl", [record, {"model": "<synthetic>", "total": 0}])
        self.write(self.root / "b.jsonl", [record, other])
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(list(compiler._report_events([str(self.root / "*.jsonl")])), [record, other])

    def test_claude_missing_ids_do_not_collapse_distinct_usage(self):
        rows, stats = self.scan_claude({"session.jsonl": [self.claude_row(), self.claude_row(second=2)]})
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(row["total"] for row in rows), 24)
        self.assertEqual(stats.dedup, 0)

    def test_claude_missing_ids_do_not_collapse_across_files(self):
        rows, stats = self.scan_claude({
            "one.jsonl": [self.claude_row()], "two.jsonl": [self.claude_row(second=2)],
        })
        self.assertEqual(len(rows), 2)
        self.assertEqual(stats.dedup, 0)

    def test_claude_empty_ids_do_not_identify_a_replay(self):
        rows, stats = self.scan_claude({
            "session.jsonl": [self.claude_row(message_id="", uuid=""),
                              self.claude_row(message_id="", uuid="", second=2)],
        })
        self.assertEqual(len(rows), 2)
        self.assertEqual(stats.dedup, 0)

    def test_claude_message_ids_still_deduplicate_across_files(self):
        rows, stats = self.scan_claude({
            "one.jsonl": [self.claude_row(message_id="native-id")],
            "two.jsonl": [self.claude_row(message_id="native-id", second=2)],
        })
        self.assertEqual(len(rows), 1)
        self.assertEqual(stats.dedup, 1)

    def test_claude_uuid_fallback_still_deduplicates(self):
        rows, stats = self.scan_claude({"session.jsonl": [
            self.claude_row(uuid="native-uuid"), self.claude_row(uuid="native-uuid", second=2),
            self.claude_row(uuid="other-uuid", second=3),
        ]})
        self.assertEqual(len(rows), 2)
        self.assertEqual(stats.dedup, 1)

    def test_openclaw_and_pi_preserve_zero_positive_and_unknown_costs(self):
        for tool in ("openclaw", "pi"):
            with self.subTest(tool=tool):
                rows = []
                for index, cost in enumerate(({"total": 0}, {"total": 0.125}, {"total": None}, None, {})):
                    usage = {"input": 10, "output": 2}
                    if index != 4:
                        usage["cost"] = cost
                    rows.append({
                        "type": "message", "id": f"synthetic-{index}",
                        "timestamp": f"2026-10-25T00:00:{index:02d}Z",
                        "message": {"role": "assistant", "provider": "synthetic", "model": "synthetic", "usage": usage},
                    })
                self.write(self.root / "agents" / "fixture" / "sessions" / "session.jsonl", rows)
                output = io.StringIO()
                stats = compiler.Stats()
                compiler.scan_openclaw(str(self.root), "fixture", output, stats, [], io.StringIO(), tool=tool)
                events = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual([row["cost_usd"] for row in events], [0, 0.125, None, None, None])
                self.assertEqual([row["total"] for row in events], [12] * 5)
                self.assertEqual(stats.events, 5)

    def test_falsy_malformed_costs_remain_unknown_and_ingestible(self):
        for tool in ("openclaw", "pi"):
            with self.subTest(tool=tool):
                rows = []
                costs = (0, 0.0, -0.0, False, "", {}, [], None)
                for index, cost in enumerate(costs):
                    rows.append({
                        "type": "message", "id": f"synthetic-{index}",
                        "timestamp": f"2026-10-25T00:00:{index:02d}Z",
                        "message": {"role": "assistant", "provider": "synthetic", "model": "synthetic",
                                    "usage": {"input": 10, "output": 2, "cost": {"total": cost}}},
                    })
                self.write(self.root / "agents" / "fixture" / "sessions" / "session.jsonl", rows)
                output = io.StringIO()
                compiler.scan_openclaw(str(self.root), "fixture", output, compiler.Stats(), [], io.StringIO(), tool=tool)
                events = [json.loads(line) for line in output.getvalue().splitlines()]
                self.assertEqual([row["cost_usd"] for row in events[:3]], [0, 0.0, -0.0])
                self.assertTrue(all(row["cost_usd"] is None for row in events[3:]))
                event_path = self.root / "events.jsonl"
                self.write(event_path, events)
                for kind in ("sqlite", "json", "csv"):
                    with self.subTest(kind=kind):
                        st = ledger_store.Store.open(kind, str(self.root / f"{tool}-{kind}"))
                        try:
                            self.assertEqual(st.ingest_events_file(event_path), (len(events), 0))
                            self.assertEqual(st.ingest_events_file(event_path), (0, len(events)))
                            stored = list(st.iter_events())
                            self.assertTrue(all(row["cost_usd"] is None for row in stored[3:]))
                            self.assertEqual([float(row["cost_usd"]) for row in stored[:3]], [0, 0.0, -0.0])
                        finally:
                            st.close()


if __name__ == "__main__":
    unittest.main()
