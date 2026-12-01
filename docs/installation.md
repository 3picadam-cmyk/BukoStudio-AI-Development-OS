# Installation

Download or clone the source and open a terminal in the directory containing `pyproject.toml`. The commands below install from that directory. Use Python 3.10 or later.

## Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\buko-memory.exe context examples/map-room
```

You can use this full executable path in every example. If your shell permits activation, `.\.venv\Scripts\Activate.ps1` also makes `buko-memory` available by name.

## macOS and Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
buko-memory context examples/map-room
```

## Verify the installation

```sh
buko-memory --help
buko-memory check examples/map-room
```

The second command should print `OK: 1 handoff(s), 1 decision(s).` Run it from the checkout so the relative path points to the sample. Once installed, the command accepts an absolute path to a memory from any working directory.

The base distribution uses the Python standard library at runtime. Building from source may download the build backend. To install offline, prepare a wheel on a connected machine and transfer it to the target, then run `python -m pip install --no-index path/to/the-wheel.whl` using its actual filename.

For MCP, install the extra into the same environment with `python -m pip install ".[mcp]"`. [MCP setup](mcp.md)

To remove the installed CLI, run `python -m pip uninstall bukostudio-ai-development-os`. Project memories are ordinary folders and remain available in your editor.
