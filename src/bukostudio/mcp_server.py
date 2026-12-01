"""Expose the context of one local project memory over MCP stdio."""

import argparse
from pathlib import Path
from typing import Annotated

from .memory import MemoryError, render_context


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="an initialized project memory")
    args = parser.parse_args(argv)

    try:
        from mcp.server.fastmcp import FastMCP
        from mcp.types import ToolAnnotations
        from pydantic import Field
    except ModuleNotFoundError as exc:
        if exc.name != "mcp":
            raise
        parser.exit(2, 'Install the MCP extra from the checkout: python -m pip install ".[mcp]"\n')

    try:
        selected = args.directory.absolute()
        # Pin ancestor aliases once, preserving the final entry for the core's link check.
        directory = selected.parent.resolve(strict=True) / selected.name
        render_context(directory, budget=6000, decisions=3)
    except (MemoryError, OSError) as exc:
        parser.exit(2, f"Cannot open project memory: {exc}\n")

    server = FastMCP("BukoStudio Project Memory")

    @server.tool(
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
        structured_output=False,
    )
    def project_context(
        budget: Annotated[int, Field(strict=True, ge=512, le=50000)] = 6000,
        decisions: Annotated[int, Field(strict=True, ge=0, le=20)] = 3,
    ) -> str:
        """Read the current project handoff within a character budget and decision limit."""
        try:
            return render_context(directory, budget=budget, decisions=decisions)
        except (MemoryError, OSError):
            raise ValueError("Cannot read the configured project memory. Check it locally.") from None

    server.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
