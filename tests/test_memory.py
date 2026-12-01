import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from bukostudio import memory


class ProjectMemoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.project = self.parent / "map room"
        memory.initialize(self.project, "Map Room", "An offline map editor.")

    def test_existing_folder_and_siblings_survive_init(self):
        note = self.parent / "unrelated.md"
        note.write_text("personal", encoding="utf-8")
        with self.assertRaises(memory.MemoryError):
            memory.initialize(self.parent, "No", "No")
        self.assertEqual(note.read_text(encoding="utf-8"), "personal")
        with self.assertRaises(memory.MemoryError):
            memory.initialize(self.project, "No", "No")
        self.assertIn("Map Room", (self.project / "Project.md").read_text(encoding="utf-8"))

    def test_failed_init_is_retryable(self):
        folder = self.parent / "fail once"
        real_open = Path.open

        def fail_marker(path, *args, **kwargs):
            if path.name == memory.MARKER:
                raise OSError("disk unavailable")
            return real_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail_marker), self.assertRaises(OSError):
            memory.initialize(folder, "Snapshot", "Recoverable")
        self.assertFalse(folder.exists())
        memory.initialize(folder, "Snapshot", "Recoverable")

    def test_selection_has_relative_sources_and_ignores_unmanaged_files(self):
        (self.project / "Decisions" / "personal.md").write_text("adjacent text", encoding="utf-8")
        (self.project / "Project.md").write_text("# Edited in Obsidian\n\n[[Unmanaged]]", encoding="utf-8-sig")
        (self.project / "Unmanaged.md").write_text("do not import me", encoding="utf-8")
        before = memory.add_handoff(self.project, "previous work", "old task")
        after = memory.add_handoff(self.project, "finished tiles", "check legends", "waiting for review")
        first = memory.add_decision(self.project, "First choice", "first reason")
        last = memory.add_decision(self.project, "Newest choice", "last reason")
        brief = memory.render_context(self.project, decisions=1)
        for expected in ("Edited in Obsidian", after.as_posix(), last.as_posix(), "check legends", "waiting for review"):
            self.assertIn(expected, brief)
        for excluded in (before.as_posix(), first.as_posix(), "old task", "first reason", "adjacent text",
                         "do not import me", str(self.parent)):
            self.assertNotIn(excluded, brief)
        self.assertEqual(memory.check(self.project), {"Handoffs": 2, "Decisions": 2})
        self.assertNotIn("Newest choice", memory.render_context(self.project, decisions=0))

    def test_budget_keeps_newest_notes_and_matches_character_count(self):
        memory.add_handoff(self.project, "ç🌿" * 400, "Confirm the legend")
        for i in range(20):
            memory.add_decision(self.project, f"Option {i:02}", "A reason. " * 30)
        for size in (512, 513, 1024, 3000, 50000):
            brief = memory.render_context(self.project, budget=size, decisions=20)
            self.assertLessEqual(len(brief), size)
            self.assertTrue(brief.endswith("\n"))
            self.assertIn("Project.md", brief)
            self.assertIn("Handoffs/", brief)
            self.assertIn("Option 19", brief)
        small = memory.render_context(self.project, budget=512, decisions=20)
        self.assertIn("omitted", small)
        self.assertNotIn("Option 00", small)
        with self.assertRaises(memory.MemoryError):
            memory.render_context(self.project, budget=511)
        with self.assertRaises(memory.MemoryError):
            memory.render_context(self.project, decisions=21)

    def test_invalid_text_and_marker(self):
        for text in ("  ", "a\0b", "ü" * (memory.NOTE_LIMIT // 2)):
            with self.assertRaises(memory.MemoryError):
                memory.add_decision(self.project, "Test", text)
        self.assertEqual(memory.check(self.project)["Decisions"], 0)
        (self.project / memory.MARKER).write_text("future-format", encoding="utf-8")
        with self.assertRaises(memory.MemoryError):
            memory.render_context(self.project)

    def test_check_catches_damaged_older_record(self):
        path = self.project / memory.add_handoff(self.project, "older", "old")
        memory.add_handoff(self.project, "fresh", "test")
        path.write_bytes(b"\xff")
        self.assertIn("fresh", memory.render_context(self.project))
        with self.assertRaisesRegex(memory.MemoryError, "UTF-8"):
            memory.check(self.project)
        path.write_bytes(b"x" * (memory.NOTE_LIMIT + 1))
        with self.assertRaisesRegex(memory.MemoryError, "exceeds"):
            memory.check(self.project)

    def test_parallel_writers_leave_complete_records(self):
        def record(i):
            return memory.add_decision(self.project, f"Choice {i}", "One complete record.")

        with ThreadPoolExecutor(max_workers=8) as pool:
            paths = list(pool.map(record, range(32)))
        self.assertEqual(len(set(paths)), 32)
        self.assertEqual(memory.check(self.project)["Decisions"], 32)
        self.assertTrue(all("One complete record." in (self.project / p).read_text(encoding="utf-8") for p in paths))

    def test_failed_publish_cleans_up_pending_write(self):
        with patch.object(os, "replace", side_effect=PermissionError("locked")), self.assertRaises(PermissionError):
            memory.add_decision(self.project, "Try", "Once")
        self.assertEqual(list((self.project / "Decisions").iterdir()), [])

    def test_linked_notes_rejected(self):
        path = self.project / "Project.md"
        alias = self.parent / "alias.md"
        try:
            os.link(path, alias)
        except OSError as error:
            self.skipTest(f"Hard links unavailable: {type(error).__name__}")
        with self.assertRaises(memory.MemoryError):
            memory.render_context(self.project)

    def test_redirected_collection_rejected(self):
        folder = self.project / "Handoffs"
        folder.rmdir()
        try:
            folder.symlink_to(self.parent, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"Directory links unavailable: {type(error).__name__}")
        with self.assertRaises(memory.MemoryError):
            memory.add_handoff(self.project, "Done", "Next")

    def test_cli_normal_entry_points(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-m", "bukostudio", *args], capture_output=True)

        project = str(self.parent / "cli demo")
        self.assertEqual(run("init", project, "--title", "Ağaç", "--purpose", "A tree map").returncode, 0)
        self.assertEqual(run("decision", project, "--title", "Tiles", "--reason", "Offline use").returncode, 0)
        self.assertEqual(run("handoff", project, "--done", "Mapped", "--next", "Review").returncode, 0)
        self.assertEqual(run("check", project).stdout, b"OK: 1 handoff(s), 1 decision(s).\r\n" if os.name == "nt"
                         else b"OK: 1 handoff(s), 1 decision(s).\n")
        brief = run("context", project)
        self.assertEqual(brief.returncode, 0)
        self.assertIn("Ağaç", brief.stdout.decode("utf-8"))
        invalid = run("context", project, "--budget", "12")
        self.assertNotEqual(invalid.returncode, 0)
        self.assertFalse(invalid.stdout)
        self.assertNotIn(b"Traceback", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
