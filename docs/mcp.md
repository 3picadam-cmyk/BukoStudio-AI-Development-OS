# Read a project memory from Claude Code

The optional MCP server lets a client call `project_context` to read the same Markdown handoff as `buko-memory context`. You select one initialized memory when starting the process. Each call reads that memory again, so saved edits appear on the next call. The adapter communicates through standard input and output. When you use a hosted model, the client may send the returned text to its provider.

## Try it with a sample project

From the checkout, activate the virtual environment you use for this project and install the optional SDK. Create a sample memory and preview what a client will receive.

```sh
python -m pip install ".[mcp]"
buko-memory init map-room --title "Map Room" --purpose "An offline map editor."
buko-memory context map-room
```

## Register the server

Run one of these commands from the checkout. The examples assume the virtual environment is named `.venv`. Both record the absolute executable and memory paths so Claude Code can launch the server in a later session.

**macOS or Linux**

```sh
claude mcp add --transport stdio --scope local buko-memory -- "$PWD/.venv/bin/buko-memory-mcp" "$PWD/map-room"
```

**Windows PowerShell**

```powershell
$server = (Resolve-Path .venv\Scripts\buko-memory-mcp.exe).Path
$memory = (Resolve-Path map-room).Path
claude mcp add --transport stdio --scope local buko-memory -- $server $memory
```

Open Claude Code in the same project. Check the connection with `/mcp`, then ask “Use the buko-memory project_context tool to summarize Map Room.” Local scope keeps the registration specific to your account and the current project. To remove it, run `claude mcp remove --scope local buko-memory`. [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp)

## Tool arguments

| Argument | Default | Accepted range | Effect |
| --- | ---: | ---: | --- |
| `budget` | 6000 | 512–50000 | Maximum characters of returned Markdown |
| `decisions` | 3 | 0–20 | Maximum recent decisions to include |

For a shorter handoff, call `project_context` with `{"budget": 1800, "decisions": 1}`. The tool's input schema contains only these two arguments. To switch projects, change the configured startup directory and reconnect.

Other stdio clients can launch the installed `buko-memory-mcp` executable with the absolute memory directory as its only argument. The adapter supports version 1.30 through the end of the official Python SDK's 1.x line. [MCP Python SDK v1 documentation](https://py.sdk.modelcontextprotocol.io/v1/)
