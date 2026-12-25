import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from contextparcel.__main__ import main
from contextparcel.core import ParcelError, collect, redact, MAX_FILE


@unittest.skipUnless(os.name == "posix", "secure POSIX backend required")
class ParcelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.root = self.parent / "root"
        self.root.mkdir()

    def put(self, rel, contents):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents if isinstance(contents, bytes) else contents.encode())
        return path

    def bundle(self, files, **kwargs):
        return collect(self.root, files, **kwargs)

    def cli(self, args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return main(args)

    def test_explicit_only(self):
        self.put("a.py", "print(1)\n")
        self.put("b.py", "unselected_content")
        text, meta = self.bundle(["a.py"])
        self.assertIn("print(1)", text)
        self.assertNotIn("unselected_content", text)
        self.assertEqual(meta["included"], 1)

    def test_allowlist(self):
        self.put("a.txt", "example")
        self.put("list.txt", "# comment\n\na.txt\n")
        text, meta = self.bundle([], allowlist="list.txt")
        self.assertIn("example", text)
        self.assertEqual(meta["included"], 1)

    def test_symlink_allowlist(self):
        target = self.parent / "list.txt"
        target.write_text("a.txt")
        (self.root / "list.txt").symlink_to(target)
        with self.assertRaises(ParcelError):
            self.bundle([], allowlist="list.txt")

    def test_unsafe_paths(self):
        text, meta = self.bundle(["../escape.py", "/etc/passwd", "C:\\fake.py", "./a.py", "a//b.py",
                                  ".env", ".config/x.md", "sub/../x.md"])
        self.assertEqual(meta["skipped"], 8)
        self.assertTrue(all("path" not in x for x in meta["files"]))
        self.assertNotIn("/etc/passwd", text)

    def test_block_sensitive_names(self):
        files = ["env.txt", "stuff/credentials.json", "cert.pem", "main.key", "foo/.git/x.txt"]
        for file in files:
            self.put(file, "SYNTHETIC_OMITTED")
        text, meta = self.bundle(files)
        self.assertEqual(meta["skipped"], len(files))
        self.assertNotIn("SYNTHETIC_OMITTED", text)

    def test_symlink_and_nested_symlink(self):
        outside = self.parent / "outside"
        outside.mkdir()
        (outside / "a.txt").write_text("outside_marker")
        (self.root / "link.txt").symlink_to(outside / "a.txt")
        (self.root / "linkdir").symlink_to(outside, target_is_directory=True)
        text, meta = self.bundle(["link.txt", "linkdir/a.txt"])
        self.assertEqual(meta["skipped"], 2)
        self.assertNotIn("outside_marker", text)

    def test_symlink_root(self):
        link = self.parent / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ParcelError):
            collect(link, ["x.py"])

    def test_hardlink(self):
        outside = self.parent / "outside.txt"
        outside.write_text("outside_marker")
        os.link(outside, self.root / "inside.txt")
        text, meta = self.bundle(["inside.txt"])
        self.assertEqual(meta["skipped"], 1)
        self.assertNotIn("outside_marker", text)

    def test_fifo_and_directory(self):
        os.mkfifo(self.root / "pipe.py")
        (self.root / "directory.py").mkdir()
        text, meta = self.bundle(["pipe.py", "directory.py"])
        self.assertEqual(meta["skipped"], 2)

    def test_binary(self):
        for name, value in (("bad.py", b"\x00hello"), ("utf8.md", b"\xffx"), ("picture.png", b"hidden")):
            self.put(name, value)
        text, meta = self.bundle(["bad.py", "utf8.md", "picture.png"])
        self.assertEqual(meta["skipped"], 3)
        self.assertNotIn("hidden", text)

    def test_control_code(self):
        self.put("unsafe.txt", "something \u202e")
        self.assertEqual(self.bundle(["unsafe.txt"])[1]["skipped"], 1)

    def test_mask_and_hash(self):
        raw = "normal = 1\r\n" + "api_" + "key = " + "DUMMY_VALUE_NO_SERVICE" + "\r\nend\r\n"
        self.put("main.ini", raw)
        text, meta = self.bundle(["main.ini"])
        clean, count = redact(raw.encode())
        self.assertEqual(count, 1)
        self.assertIn("[REDACTED", text)
        self.assertNotIn("DUMMY_VALUE_NO_SERVICE", text)
        self.assertNotIn("DUMMY_VALUE_NO_SERVICE", json.dumps(meta))
        self.assertEqual(meta["files"][0]["sha256"], hashlib.sha256(clean.encode()).hexdigest())

    def test_token_patterns(self):
        # Invented patterns, assembled to avoid accidentally resembling live keys.
        values = ["gh" + "p_" + "X" * 20, "sk-" + "X" * 24, "AK" + "IA" + "A" * 16,
                  "Bearer " + "fakeCredentialValue", "https://dummy:dummy@invalid.test/"]
        raw = "\n".join(values)
        clean, count = redact(raw.encode())
        self.assertEqual(count, len(values))
        self.assertTrue(all(v not in clean for v in values))

    def test_certificate_and_multiline_skip(self):
        for data in ("-----BEGIN " + "CERTIFICATE-----\nsynthetic\n", "token:\n  second line",
                     "password: |\n  second line", "client_secret = (\n  second line",
                     'token="unfinished\nsecond line'):
            with self.subTest(data=data), self.assertRaises(ParcelError):
                redact(data.encode())

    def test_indented_sensitive_continuation_skips_entire_file(self):
        for suffix in ("    SYNTHETIC-CONTINUATION", "\tSYNTHETIC-CONTINUATION",
                       "\n  \n    SYNTHETIC-CONTINUATION"):
            with self.subTest(suffix=suffix):
                self.put("normal.ini", "pass" + "word = DUMMY_FIRST\n" + suffix + "\nnext=1\n")
                text, meta = self.bundle(["normal.ini"])
                self.assertEqual(meta["skipped"], 1)
                self.assertEqual(meta["files"][0]["reason"], "possible-multiline-credential")
                self.assertNotIn("SYNTHETIC-CONTINUATION", text)
                self.assertNotIn("DUMMY_FIRST", text)
        self.put("normal.ini", "  pass" + "word = DUMMY_FIRST\n  next=1\n")
        text, meta = self.bundle(["normal.ini"])
        self.assertEqual(meta["included"], 1)
        self.assertIn("next=1", text)
        self.assertNotIn("DUMMY_FIRST", text)

    def test_cookie_headers_masked(self):
        lines = ["Cookie: sessionid=SYNTHETIC_SESSION_VALUE",
                 "Set-Cookie: id=SYNTHETIC_RESPONSE_VALUE; HttpOnly",
                 "cookie = SYNTHETIC_CONFIG_VALUE",
                 "Accept: text/plain"]
        self.put("http.txt", "\n".join(lines))
        text, meta = self.bundle(["http.txt"])
        self.assertEqual(meta["included"], 1)
        self.assertEqual(meta["files"][0]["redacted_lines"], 3)
        self.assertNotIn("SYNTHETIC_SESSION_VALUE", text)
        self.assertNotIn("SYNTHETIC_RESPONSE_VALUE", text)
        self.assertNotIn("SYNTHETIC_CONFIG_VALUE", text)
        self.assertIn("Accept: text/plain", text)

    def test_limit_file_and_bundle(self):
        self.put("big.md", "x" * 1500)
        self.put("small.md", "ok")
        _, meta = self.bundle(["big.md"], max_file=10)
        self.assertEqual(meta["files"][0]["reason"], "file-byte-limit")
        text, meta = self.bundle(["big.md", "small.md"], max_bundle=1024)
        self.assertEqual(meta["files"][0]["reason"], "bundle-byte-limit")
        self.assertEqual(meta["bundle_bytes"], len(text.encode()))
        self.assertEqual(meta["included"], 1)
        self.assertLessEqual(len(text.encode()), 1024)

    def test_duplicate_and_missing(self):
        self.put("a.py", "ok")
        _, meta = self.bundle(["a.py", "a.py", "absent.txt"])
        self.assertEqual(meta["included"], 1)
        self.assertEqual(meta["skipped"], 2)

    def test_bad_request_no_output(self):
        for files in ([], ["x"] * 129):
            with self.assertRaises(ParcelError):
                self.bundle(files)
        with self.assertRaises(ParcelError):
            self.bundle(["x"], max_file=MAX_FILE + 1)

    def test_markdown_is_indented(self):
        self.put("x.md", "~~~\n# injected title\n~~~\n")
        text, _ = self.bundle(["x.md"])
        self.assertIn("\n    # injected title\n", text)
        self.assertNotIn("\n# injected title\n", text)

    def test_cli_writes_and_never_replaces(self):
        self.put("x.py", "hello")
        dest = self.parent / "out"
        args = ["--root", str(self.root), "--file", "x.py", "--out", str(dest)]
        self.assertEqual(self.cli(args), 0)
        before = (dest / "context.md").read_bytes()
        self.assertEqual(self.cli(args), 2)
        self.assertEqual((dest / "context.md").read_bytes(), before)

    def test_html_report_is_opt_in_and_metadata_only(self):
        raw = "UNIQUE_RAW_TEXT_SHOULD_STAY_OUT_OF_HTML\n" + "api_" + "key = DUMMY_DEMO_MARKER\n"
        self.put("settings.ini", raw)
        self.put("secret.txt", "SENSITIVE_DEMO_MARKER")
        args = ["--root", str(self.root), "--file", "settings.ini", "--file", "secret.txt"]
        plain = self.parent / "plain"
        visual = self.parent / "visual"
        self.assertEqual(self.cli(args + ["--out", str(plain)]), 1)
        self.assertFalse((plain / "report.html").exists())
        self.assertEqual(self.cli(args + ["--out", str(visual), "--html"]), 1)
        html = (visual / "report.html").read_text()
        for marker in ("UNIQUE_RAW_TEXT_SHOULD_STAY_OUT_OF_HTML", "DUMMY_DEMO_MARKER", "SENSITIVE_DEMO_MARKER", "secret.txt", str(self.root)):
            self.assertNotIn(marker, html)
        self.assertIn("settings.ini", html)
        self.assertIn("Path withheld", html)
        self.assertIn("1 masked line(s)", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("<script", html)
        for name in ("context.md", "manifest.json"):
            self.assertEqual((plain / name).read_bytes(), (visual / name).read_bytes())
        self.assertEqual(self.cli(args + ["--out", str(visual), "--html"]), 2)
        self.assertEqual((visual / "report.html").read_text(), html)

    def test_partial_and_invalid_exit(self):
        dest = self.parent / "partial"
        args = ["--root", str(self.root), "--file", "absent.md", "--out", str(dest)]
        self.assertEqual(self.cli(args), 1)
        self.assertEqual(json.loads((dest / "manifest.json").read_text())["skipped"], 1)
        dest = self.parent / "no-output"
        self.assertEqual(self.cli(["--root", str(self.root), "--out", str(dest)]), 2)
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
