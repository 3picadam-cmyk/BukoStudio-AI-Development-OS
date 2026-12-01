import json
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bukostudio import branches, memory


class BranchTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.vault = Path(directory.name)
        self.root = self.vault / "Map Room"
        memory.initialize(self.root, "Map Room", "Resume a map workshop.")

    def add(self, address):
        return branches.create(self.root, address, address, "An independent workstream.")

    def test_nested_memory_isolated_from_sibling_and_root(self):
        parent = self.add("navigation")
        child = self.add("navigation/keys")
        sibling = self.add("navigation/touch")
        memory.add_handoff(child, "Handled key release", "Test diagonal motion")
        memory.add_decision(sibling, "Touch-only draft", "sibling-only phrase")
        self.assertEqual(branches.select(self.root, "navigation/keys"), child)
        self.assertIn("Test diagonal motion", memory.render_context(child))
        self.assertNotIn("sibling-only phrase", memory.render_context(child))
        for other in (parent, self.root):
            self.assertNotIn("Test diagonal motion", memory.render_context(other))
        self.assertEqual((child / "../../Project.md").resolve(), (parent / "Project.md").resolve())

    def test_legacy_memory_without_branches_maps_as_single_node(self):
        graph = json.loads(branches.render_map(self.root, "canvas"))
        self.assertEqual(graph["nodes"][0]["file"], "Project.md")
        self.assertEqual(graph["edges"], [])
        self.assertFalse((self.root / "Branches").exists())

    def test_invalid_addresses_and_existing_branches(self):
        for bad in ("", "../secret", "x//y", "x\\y", "C:/x", "nul", "COM1", "-x", "a:" , "a" * 41, "/".join(["a"] * 9)):
            with self.subTest(bad=bad), self.assertRaises(memory.MemoryError):
                self.add(bad)
        self.assertFalse((self.root / "Branches").exists())
        with self.assertRaises(memory.MemoryError):
            self.add("missing/child")
        path = self.add("kept")
        with self.assertRaises(memory.MemoryError):
            self.add("kept")
        self.assertTrue((path / "Project.md").is_file())

    def test_maps_use_actual_vault_paths_and_stable_unique_edges(self):
        for key in ("b", "a", "a/child"):
            self.add(key)
        raw = branches.render_map(self.root, "canvas", self.vault)
        self.assertEqual(raw, branches.render_map(self.root, "canvas", self.vault))
        graph = json.loads(raw)
        nodes = {n["id"]: n for n in graph["nodes"]}
        self.assertEqual(len(nodes), 4)
        self.assertEqual(len(graph["edges"]), 3)
        for node in nodes.values():
            self.assertTrue((self.vault / node["file"]).is_file())
        for edge in graph["edges"]:
            self.assertLess(nodes[edge["fromNode"]]["x"], nodes[edge["toNode"]]["x"])
        with self.assertRaises(memory.MemoryError):
            branches.render_map(self.root, "canvas", self.root / "elsewhere")

    def test_html_escapes_titles_and_excludes_note_bodies(self):
        child = branches.create(self.root, "markup", '<b>Test & review</b>', "Private purpose")
        memory.add_decision(child, "Private decision", "Private reason")
        html = branches.render_map(self.root, "html")
        self.assertIn("&lt;b&gt;Test &amp; review&lt;/b&gt;", html)
        self.assertNotIn("Private purpose", html)
        self.assertNotIn("Private reason", html)
        self.assertIn("Branches/markup/Project.md", html)

    def test_linked_collections_blocked_during_discovery_and_selection(self):
        external = self.vault / "external"
        external.mkdir()
        try:
            (self.root / "Branches").symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("Directory symlinks unavailable")
        for action in (lambda: self.add("x"), lambda: branches.select(self.root, "x"),
                       lambda: branches.render_map(self.root, "html")):
            with self.assertRaises(memory.MemoryError):
                action()
        self.assertEqual(list(external.iterdir()), [])

    def test_competing_creates_preserve_one_complete_branch(self):
        def create_once(_):
            try:
                self.add("shared")
                return True
            except memory.MemoryError:
                return False
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(create_once, range(8))), 1)
        self.assertEqual(memory.check(branches.select(self.root, "shared"))["Decisions"], 0)

    def test_installed_cli_workflow(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", "-m", "bukostudio", *args], capture_output=True)
        self.assertEqual(run("branch", self.root, "keyboard", "--title", "Keys", "--purpose", "Input").returncode, 0)
        self.assertEqual(run("decision", self.root, "--branch", "keyboard", "--title", "Arrow keys", "--reason", "Reach").returncode, 0)
        self.assertIn(b"Arrow keys", run("context", self.root, "--branch", "keyboard").stdout)
        self.assertIn(b"1 decision", run("check", self.root, "--branch", "keyboard").stdout)
        output = self.vault / "map.canvas"
        self.assertEqual(run("map", self.root, "--format", "canvas", "--vault-root", self.vault, "--output", output).returncode, 0)
        self.assertEqual(len(json.loads(output.read_bytes())["nodes"]), 2)
        self.assertNotEqual(run("map", self.root, "--output", output).returncode, 0)
