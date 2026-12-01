from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "review_release.py"


class TestReleaseReview(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "release"
        self.root.mkdir()

    def write(self, relative, contents):
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents if isinstance(contents, bytes) else contents.encode("utf-8"))

    def scan(self, directory=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(directory or self.root)],
            capture_output=True, text=True, check=False,
        )

    def test_clean_hidden_text_and_top_level_git(self):
        self.write(".github/workflows/ci.yml", "name: CI\n")
        self.write(".git/objects/test", b"\xff\x00")
        self.write("guide.md", "Café • hello@example.com\n")
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Reviewed 2 files. Findings: 0.", result.stdout)

    def test_hidden_tree_and_nested_git_are_audited(self):
        self.write(".notes/.env.local", "hello\n")
        self.write("plugin/.git/config", "ok\n")
        self.write("plugin/.git/data", b"\xff")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        for item in (".notes/.env.local", "plugin/.git", "plugin/.git/data"):
            self.assertIn(item, result.stdout)

    def test_secret_private_key_email_phone_and_personal_path_are_redacted(self):
        # Build deliberately invalid fixtures in memory to exercise the matchers.
        token = "gh" + "p_" + "f" * 36
        email = "reader" + "@" + "fictional.localhost"
        phone = "+" + "1 (202) " + "555-0127"
        filepath = "/ho" + "me/private-fixture"
        private_key = "-----BEGIN " + "PRIVATE KEY-----"
        password = "api_" + "key=" + "madeup" * 4
        for i, sample in enumerate((token, email, phone, filepath, private_key, password)):
            self.write(f"docs/fixture{i}.md", sample)
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        for category in ("credential pattern", "email address", "phone number",
                         "personal filesystem path", "private key", "secret assignment"):
            self.assertIn(category, result.stdout)
        for sample in (token, email, phone, filepath, private_key, "madeup" * 4):
            self.assertNotIn(sample, result.stdout + result.stderr)

    def test_secret_in_filename_is_redacted(self):
        token = "gh" + "p_" + "x" * 36
        self.write("notes/" + token + ".txt", "harmless")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("notes/[redacted name]", result.stdout)
        self.assertNotIn(token, result.stdout + result.stderr)

    def test_unreadable_formats_and_size_limit_fail_closed(self):
        self.write("unknown", b"\x00" + b"ordinary")
        self.write("encoded", b"\xff")
        self.write("document.pdf", "%PDF-1.1")
        self.write("huge", b" " * (4 * 1024 * 1024 + 1))
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        for message in ("binary or control characters", "binary or invalid UTF-8",
                        "binary file type", "file exceeds review limit"):
            self.assertIn(message, result.stdout)

    def test_link_is_reported_without_traversing_target(self):
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "private-file.txt").write_text("some content", encoding="utf-8")
        try:
            (self.root / ".git").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Directory symlinks are unavailable on this system")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn(".git  [link or reparse point]", result.stdout)
        self.assertNotIn("private-file.txt", result.stdout)

    def test_hardlinks_are_reported(self):
        original = self.root.parent / "private.txt"
        original.write_text("test", encoding="utf-8")
        try:
            os.link(original, self.root / "linked.txt")
        except OSError:
            self.skipTest("Hard links are unavailable on this filesystem")
        result = self.scan()
        self.assertEqual(result.returncode, 1)
        self.assertIn("multiple hard links", result.stdout)

    def test_invalid_root_reports_no_absolute_path(self):
        self.write("file", "test")
        for invalid in (self.root / "file", self.root / "missing"):
            with self.subTest(invalid=invalid.name):
                result = self.scan(invalid)
                self.assertEqual(result.returncode, 1)
                self.assertNotIn(str(invalid), result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
