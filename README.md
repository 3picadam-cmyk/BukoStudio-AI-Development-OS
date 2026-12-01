# BukoStudio AI Development OS

Pick up a coding session where it ended. Keep a project's purpose, decisions and handoffs in an Obsidian folder, then give your next collaborator a short Markdown brief that identifies the source file for each excerpt.

This is a Python CLI with an optional read-only Model Context Protocol (MCP) server. It works with a text editor, without an Obsidian plugin, model account or database. The CLI runs offline after installation.

## Try a handoff

With Python 3.10 or later, run these commands from a local checkout in an activated virtual environment.

```sh
python -m pip install .
buko-memory context examples/map-room
```

The sample is a fictional offline map editor. The brief includes the decision to bundle a local tile set, the completed keyboard navigation work and the next step of testing diagonal movement. The headings identify the exact files that supplied each passage.

Start your own memory in a new folder. Its parent can be an existing Obsidian vault.

```sh
buko-memory init demo-memory --title "Trail Map" --purpose "Build a map that opens offline."
buko-memory decision demo-memory --title "Bundle the trail index" --reason "The search panel must work in airplane mode."
buko-memory handoff demo-memory --done "Added prefix search." --next "Test accented trail names."
buko-memory context demo-memory --decisions 1 --budget 1600
buko-memory check demo-memory
```

Open `Project.md` to edit the overview. Handoffs and decisions are separate Markdown files so collaborators can review, diff and link to individual entries. At the next session, `context` selects the overview, the newest handoff and recent decisions. You choose the maximum number of characters to share.

## Follow a branch

Map Room has two workstreams, Navigation and Offline Workshop. Keyboard movement is a child of Navigation. Open the [interactive memory map](examples/map-room/Memory-map.html) locally to search or collapse branches, or open the example directory as an Obsidian vault and select [Memory.canvas](examples/map-room/Memory.canvas). Each Canvas card points to an editable project note.

```sh
buko-memory context examples/map-room --branch navigation/keyboard
buko-memory branch demo-memory research --title "Research" --purpose "Track field observations."
buko-memory map demo-memory --format html --output research-map.html
```

A branch has its own overview, decisions and handoffs. A context request selects one branch and keeps its siblings outside the brief. [Branch and map guide](docs/branches.md)

## Work with a coding agent

Paste the brief into the client you use, or point a local MCP client at one initialized project. The MCP tool reads that project's current brief on request. The repository includes a Claude Code reviewer definition and a skill for drafting the next handoff from evidence already in a conversation. [Connect an MCP client](docs/mcp.md) · [Use the agent and skill](integrations/claude/README.md)

## Guides

| If you want to… | Start here |
| --- | --- |
| Install on Windows, macOS or Linux | [Installation](docs/installation.md) |
| Use an existing vault or automate a handoff | [Usage and examples](docs/usage.md) |
| Understand file selection, limits and recovery | [Architecture](docs/architecture.md) |
| Run tests or propose a change | [Contributing](CONTRIBUTING.md) |
| Review data handling or report a vulnerability | [Security](SECURITY.md) |

The project is licensed under the [MIT License](LICENSE). The optional SDK and development tools carry their own licenses. [Dependency and license notes](docs/licenses.md)
