# Contributing

Changes that make it easier to resume real work are welcome. A report about confusing output is valuable when it includes the command, the expected next action and a small example memory built from fictional notes.

## Run the tests

From a source checkout, create and activate a virtual environment as described in the [installation guide](docs/installation.md).

```sh
python -m pip install -e ".[mcp]"
python -B -m unittest discover -s tests -v
buko-memory check examples/map-room
```

For core-only development, `python -m pip install -e .` is sufficient. The SDK integration tests skip when the optional dependency is absent. With the extra installed, those tests launch a real server process and connect over stdio.

## Propose a change

Explain the problem in terms of a reproducible developer workflow. Include a small regression test for behavior changes, plus a documentation update when a command, output or file format changes. Preserve relative source labels and the documented budget across CLI and MCP calls.

Use synthetic examples in fixtures and issue reports. Include the origin and license of any proposed external material. By contributing code or documentation, you agree to provide it under the project's MIT license.

Before preparing a release, run `python -B scripts/review_release.py PATH_TO_CLEAN_RELEASE_TREE` on the exact files to be shared. The script inspects hidden files too, so point it at a clean export separate from your development environment. Review the resulting file list as well.
