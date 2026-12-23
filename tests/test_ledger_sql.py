"""Synthetic regression tests for read-only queries and persisted ledger keys."""
import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import analyze_events  # noqa: E402
import ledger_query  # noqa: E402
import ledger_store  # noqa: E402


class LedgerSqlTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_legacy_keys_and_python38_fallback(self):
        # Fixed IDs from the original append-only store format.
        common = {"tool": "tool", "host": "host", "session": "session", "ts": "2026-10-01T00:00:00Z"}
        event = dict(common, request_id="native")
        self.assertEqual(ledger_store.event_id(event, 0), "46d5c5aba9f68a4306ca32fe0dff027a09510733")
        self.assertEqual(ledger_store.session_id(dict(common, file="source.jsonl")),
                         "5c7bbab39b3a04d26a24b54f85b21d0d64318910")
        self.assertEqual(ledger_store.prompt_id(dict(common, text="hello")),
                         "5c68b71d0d73a747e318aef8a8f0a3bb9188ed93")
        constructor = hashlib.new

        def legacy_constructor(algorithm, data):
            return constructor(algorithm, data)

        with patch.object(hashlib, "new", side_effect=legacy_constructor) as old:
            self.assertEqual(ledger_store.event_id(event, 0), "46d5c5aba9f68a4306ca32fe0dff027a09510733")
            self.assertEqual(old.call_count, 2)
            self.assertEqual(old.call_args_list[0].kwargs, {"usedforsecurity": False})

    def test_counter_schema_selection_and_uri_escaping(self):
        schemas = (
            ("CREATE TABLE threads(id, tokens_used, thread_source, source)",
             "INSERT INTO threads VALUES ('t', 10, 'subagent:review', 'cli')", "subagent"),
            ("CREATE TABLE threads(id, tokens_used, source)",
             "INSERT INTO threads VALUES ('t', 10, 'exec')", "exec"),
            ("CREATE TABLE threads(id, tokens_used)", "INSERT INTO threads VALUES ('t', 10)", None),
        )
        for index, (schema, insert, source) in enumerate(schemas):
            path = self.root / ("counter#%d.sqlite" % index)
            with closing(sqlite3.connect(path)) as db:
                db.execute(schema)
                db.execute(insert)
                db.commit()
            self.assertEqual(analyze_events._read_thread_counters(str(path)), {"t": (10, source)})
        missing = self.root / "absent.sqlite"
        with self.assertRaises(sqlite3.OperationalError):
            analyze_events._read_thread_counters(str(missing))
        self.assertFalse(missing.exists())

    def _populate(self, kind):
        path = str(self.root / kind)
        common = {"tool": "tool", "host": "host", "session": "session", "ts": "2026-10-01T00:00:00Z"}
        event = dict(common, date="2026-10-01", model="driver's choice", input_uncached=10,
                     cache_read=5, cache_write=0, output=4, reasoning=1, total=19)
        with closing(ledger_store.Store.open(kind, path)) as store:
            for table, records in (
                ("events", [event, dict(event, tool="other", model="different")]),
                ("sessions", [dict(common, first_ts=common["ts"], calls=1, detail="kept")]),
                ("prompts", [dict(common, text="synthetic prompt")]),
            ):
                source = self.root / (table + ".jsonl")
                source.write_text("".join(json.dumps(row) + "\n" for row in records), encoding="utf-8")
                ingest = getattr(store, "ingest_" + table + "_file")
                self.assertEqual(ingest(str(source)), (len(records), 0))
                self.assertEqual(ingest(str(source)), (0, len(records)))
            self.assertEqual(store.counts(), {"events": 2, "sessions": 1, "prompts": 1, "runs": 0})
            self.assertEqual(next(iter(store.iter_table("sessions")))["detail"], "kept")
            with self.assertRaises(KeyError):
                list(store.iter_table("events, sessions"))
        return path

    def test_all_presets_bind_filters_and_limits_on_each_backend(self):
        for kind in ("sqlite", "json", "csv"):
            with closing(ledger_query.open_db(kind, self._populate(kind))) as db:
                ledger_query.attach_accounts(db, None)
                filters = SimpleNamespace(since="2026-10-01", until="2026-10-01", tool="tool",
                                          model="driver's choice", account=None, billing=None, project=None)
                for name, (_, template) in ledger_query.PRESETS.items():
                    with self.subTest(kind=kind, preset=name):
                        table = "prompts" if "{pwhere}" in template else "sessions" if "{swhere}" in template else "events"
                        where, values = ledger_query.build_where(filters, table)
                        query = template.format(where=where, pwhere=where, swhere=where)
                        self.assertNotIn(filters.model, query)
                        original = list(values)
                        columns, rows = ledger_query.run_query(db, query, values, limit=1)
                        self.assertEqual(values, original)
                        self.assertEqual(len(rows), 1)
                        if "total" in columns:
                            self.assertEqual(rows[0][columns.index("total")], 19)
                args = ["other"]
                _, rows = ledger_query.run_query(db, "SELECT tool FROM events WHERE tool=?1;", args, limit=1)
                self.assertEqual(rows, [("other",)])
                self.assertEqual(args, ["other"])

    def test_free_sql_rejects_writes_and_other_databases(self):
        for kind in ("sqlite", "json", "csv"):
            with self.subTest(kind=kind), closing(ledger_query.open_db(kind, self._populate(kind))) as db:
                outside = self.root / "unrequested.sqlite"
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute("ATTACH DATABASE ? AS other", (str(outside),))
                self.assertFalse(outside.exists())
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute("PRAGMA query_only=OFF")
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute("UPDATE events SET total=0")
                self.assertEqual(db.execute("SELECT SUM(total) FROM events").fetchone(), (38,))
