import os
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from importlib.util import find_spec
from pathlib import Path

from bukostudio import memory


@unittest.skipUnless(find_spec("mcp"), "install the optional mcp extra for the stdio tests")
class StdioTests(unittest.IsolatedAsyncioTestCase):
    async def test_reads_one_live_memory_over_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "map room"
            memory.initialize(directory, title="Map Room", purpose="Sketch walking routes.")
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "bukostudio.mcp_server", str(directory)],
                env={"PYTHONPATH": str(Path(memory.__file__).resolve().parents[1])},
            )
            files_before = {
                path: path.read_bytes() for path in directory.rglob("*") if path.is_file()
            }
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(
                    reader, writer, read_timeout_seconds=timedelta(seconds=20)
                ) as client:
                    await client.initialize()
                    listing = await client.list_tools()
                    self.assertEqual([tool.name for tool in listing.tools], ["project_context"])
                    tool = listing.tools[0]
                    self.assertTrue(tool.annotations.readOnlyHint)
                    self.assertFalse(tool.annotations.openWorldHint)
                    self.assertEqual(set(tool.inputSchema["properties"]), {"budget", "decisions"})

                    result = await client.call_tool("project_context", arguments={})
                    self.assertFalse(result.isError)
                    self.assertEqual(result.content[0].text, memory.render_context(directory))
                    self.assertIn("Sketch walking routes.", result.content[0].text)
                    invalid = await client.call_tool("project_context", arguments={"budget": 511})
                    self.assertTrue(invalid.isError)
                    invalid = await client.call_tool("project_context", arguments={"decisions": 21})
                    self.assertTrue(invalid.isError)
                    self.assertEqual(
                        {path: path.read_bytes() for path in directory.rglob("*") if path.is_file()},
                        files_before,
                    )

                    note = directory / "Project.md"
                    revised = note.read_text(encoding="utf-8").replace(
                        "Sketch walking routes.", "Survey quiet roads."
                    )
                    note.write_text(revised, encoding="utf-8")
                    updated = await client.call_tool(
                        "project_context", arguments={"budget": 512, "decisions": 0}
                    )
                    self.assertFalse(updated.isError)
                    self.assertEqual(
                        updated.content[0].text, memory.render_context(directory, budget=512, decisions=0)
                    )
                    self.assertIn("Survey quiet roads.", updated.content[0].text)

    def test_rejects_an_uninitialized_directory_at_startup(self):
        with tempfile.TemporaryDirectory() as temp:
            result = subprocess.run(
                [sys.executable, "-m", "bukostudio.mcp_server", temp],
                input=b"",
                capture_output=True,
                timeout=20,
                env={**os.environ, "PYTHONPATH": str(Path(memory.__file__).resolve().parents[1])},
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"Cannot open project memory", result.stderr)
            self.assertEqual(list(Path(temp).iterdir()), [])
