# Using project memory

## Set up one project in a vault

Suppose `Studio Notes` is an existing Obsidian vault in the current directory. Create a fresh project within it.

```sh
buko-memory init "Studio Notes/Trail Map" --title "Trail Map" --purpose "Make trail maps usable offline."
```

Open `Trail Map/Project.md` in Obsidian. Add stable facts a new contributor would need, such as the test command or the supported map format. Links to other notes remain ordinary Markdown or wikilink text. The reader includes only designated notes from this project.

For an existing set of project notes, create a new memory directory and copy the few passages you want collaborators to see into its overview. Keep the original vault layout. `init` requires a new directory so it cannot overwrite an existing folder.

## Record a decision and close a session

```sh
buko-memory decision "Studio Notes/Trail Map" --title "Bundle the trail index" --reason "Route lookup must work without connectivity."
buko-memory handoff "Studio Notes/Trail Map" --done "Added prefix search and a passing offline test." --next "Test accented trail names." --blocker "Waiting for the bilingual fixture."
```

Each command prints the relative path of the new note. Omit `--blocker` when work can proceed. Edit the generated file to add a long rationale or extra evidence. Keep its generated filename so it continues to participate in selection. Running the command again records another entry.

## Resume or share

```sh
buko-memory context "Studio Notes/Trail Map" --budget 2400 --decisions 2
```

The first section identifies the overview. The next identifies the latest handoff, followed by decisions in reverse filename timestamp order. A `…` marks a clipped passage. If the budget would leave too little space for the selected notes, the brief drops the oldest decisions and says so. Read the cited note for the full text. The character budget includes the headings and final newline.

```sh
buko-memory context examples/map-room --decisions 0
buko-memory check examples/map-room
```

The first command prepares a brief focused on the next session. The second checks all managed notes, including old entries outside the brief. A successful check reports how many handoffs and decisions it read.

## Automate a handoff

A build job can validate a checked-in, shareable example and export a brief. This Python snippet uses the installed CLI and preserves its UTF-8 output across shells.

```python
from pathlib import Path
import subprocess

project = "examples/map-room"
subprocess.run(["buko-memory", "check", project], check=True)
brief = subprocess.check_output(["buko-memory", "context", project, "--budget", "1800"])
Path("handoff.md").write_bytes(brief)
```

Write exports outside the managed memory. Review the selected text before providing a brief to another person or a hosted model. The CLI exits with status 0 on success, 1 on a memory or filesystem error and 2 on invalid command syntax.
