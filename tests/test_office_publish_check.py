"""Synthetic Office XML and archive boundary tests for ledger.py publish-check."""

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ledger  # noqa: E402


def document(*runs):
    body = "".join("<w:r><w:t>%s</w:t></w:r>" % run for run in runs)
    return '<w:document xmlns:w="urn:example:word"><w:p>%s</w:p></w:document>' % body


class OfficePublishCheckTests(unittest.TestCase):
    def check_parts(self, main=None, extra=None, terms=()):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.docx"
            with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                if main is not None:
                    archive.writestr("word/document.xml", main)
                for name, data in (extra or {}).items():
                    archive.writestr(name, data)
            return [kind for _, kind, _ in ledger.publish_check(str(path), extra_terms=terms)]

    def test_clean_document_and_split_identity(self):
        self.assertEqual(self.check_parts(document("Usage &amp; cost")), [])
        self.assertIn("e-mail address", self.check_parts(document("contact&#64;", "team.example")))
        self.assertIn("e-mail address", self.check_parts(document("contact&#64;", "nonexample.com")))

    def test_secondary_parts(self):
        for name, content in {
            "word/header1.xml": document("private", "host"),
            "docProps/core.xml": "<creator>privatehost</creator>",
            "word/_rels/document.xml.rels": '<Relationship Target="privatehost"/>',
        }.items():
            with self.subTest(part=name):
                kinds = self.check_parts(document("public"), {name: content}, terms=["privatehost"])
                self.assertIn("host name or operator term", kinds)

    def test_rejects_declarations_including_wide_xml(self):
        for dtd in (
            "<!DOCTYPE w:document>",
            '<!DOCTYPE w:document [<!ENTITY marker "synthetic">]>',
            '<!DOCTYPE w:document SYSTEM "urn:example:unused">',
        ):
            for encoding in ("utf-8", "utf-16"):
                with self.subTest(dtd=dtd, encoding=encoding):
                    self.assertEqual(self.check_parts((dtd + document("public")).encode(encoding)),
                                     ["unscannable document"])

    def test_malformed_missing_blank_and_ambiguous_parts(self):
        for main, extra in (
            ("<broken>", {}),
            (None, {"word/header.xml": document("public")}),
            (document(" "), {}),
            (document("public"), {"word/header.xml": "<broken>"}),
            (document("public"), {"Word/Document.xml": document("different")}),
        ):
            with self.subTest(main=main, extra=extra):
                self.assertEqual(self.check_parts(main, extra), ["unscannable document"])

    def test_count_depth_and_byte_limits_fail_closed(self):
        for limit, maximum in (("DOCX_MAX_MEMBERS", 1), ("DOCX_MAX_XML_DEPTH", 2),
                               ("DOCX_MAX_XML_BYTES", 256), ("DOCX_MAX_BYTES", 1)):
            with self.subTest(limit=limit), patch.object(ledger, limit, maximum):
                kinds = self.check_parts(document("public" * 100), {"word/header.xml": document("text")})
                self.assertEqual(kinds, ["unscannable document"])

    def test_combined_expanded_limit(self):
        part = document("public" * 300)
        with patch.object(ledger, "DOCX_MAX_BYTES", len(part) + 1):
            self.assertEqual(self.check_parts(part), [])
            self.assertEqual(self.check_parts(part, {"word/header.xml": part}), ["unscannable document"])


class PackagePrivacyTests(unittest.TestCase):
    def test_private_account_files_are_flagged_without_opening(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("auth.json", "labels.claims.json"):
                target = Path(directory) / name
                target.write_text("{}", encoding="utf-8")
                with self.subTest(name=name), patch("builtins.open", side_effect=AssertionError("unexpected read")):
                    self.assertEqual(ledger.publish_check(str(target))[0][1], "private account input")
                    with self.assertRaises(SystemExit):
                        ledger._check_accounts_path({"accounts_path": str(target)})
            alias = Path(directory) / "accounts.json"
            with patch.object(ledger.os.path, "realpath", return_value=str(target)):
                self.assertEqual(ledger.publish_check(str(alias))[0][1], "private account input")

    def test_rules_examples_and_normal_reports_are_scanned(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("accounts.json", "claims.example.json", "token-volume.md"):
                target = Path(directory) / name
                target.write_text("privatehost", encoding="utf-8")
                with self.subTest(name=name):
                    findings = ledger.publish_check(str(target), extra_terms=["privatehost"])
                    self.assertEqual([kind for _, kind, _ in findings], ["host name or operator term"])

    def test_archive_does_not_open_embedded_private_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "package.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("nested/labels.claims.json", "[]")
            with patch.object(zipfile.ZipFile, "open", side_effect=AssertionError("unexpected member read")):
                self.assertEqual(ledger.publish_check(str(path))[0][1], "private account input")


if __name__ == "__main__":
    unittest.main()
