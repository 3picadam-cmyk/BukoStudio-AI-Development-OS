# Architecture

The command line and MCP adapter call the same reader in `bukostudio.memory`. Filesystem state is the source of truth. Creating a brief requires no model inference, cache, database or background service.

```text
CLI init / decision / handoff ──► project directory ◄── Markdown editor
                                         │
                                 shared context reader
                                    ┌────┴────┐
                               CLI stdout   MCP stdio
```

## On-disk format

```text
map-room/
  .buko-memory
  Project.md
  Handoffs/
    20260110T143000000000Z-8e16afa74121.md
  Decisions/
    20260109T101500000000Z-321aef81c312.md
```

The marker contains `bukostudio-memory-v1`. `init` creates a new directory and writes the marker last. A handoff or decision uses a UTC timestamp with microseconds and a 12-digit hexadecimal suffix. The suffix breaks ties when writers share a timestamp. The ordering reflects the writers' clocks.

The writer reserves a unique temporary filename in the destination directory, writes the note, closes it and publishes it with an atomic rename. Readers ignore temporary files. Parallel writers create separate records. A killed process can leave an ignored `.writing-` file. A failure during initial setup can leave a directory without a marker. Inspect such a directory before retrying with a fresh name.

## What enters a brief

1. Verify the marker, overview and the two collection directories.
2. Read `Project.md` and select the newest handoff and up to the requested number of decisions by filename. Other Markdown files, attachments, hidden application settings and link targets are outside the reader's selection.
3. Label each section with its relative source path. Reserve room for those labels and short excerpts. When necessary, remove the oldest decisions to make room.
4. Share the remaining character budget across sections. Reallocate unused space from short notes to longer ones. Preserve source attribution on clipped sections.

The default is 6,000 Unicode characters and three decisions. A brief accepts 512–50,000 characters and zero to twenty decisions. Every input note must be non-empty UTF-8 text of at most 128 KiB. A UTF-8 BOM and Windows line endings are accepted. `check` reads every matching note. Both entry points reject symlinks, Windows reparse points and hard-linked files in the managed entries they use.

Selection is local to one project. Reading context lists the filenames in each included collection and reads only the selected bodies. Checking a project reads all its managed bodies. Manual edits are visible at the next read. Multiple simultaneous edits can appear across different notes in a single brief. Each published record is individually complete.

## Extension points

Branches nest version 1 memories inside an optional `Branches` collection. CLI branch selection checks each directory and marker on the way down. Maps traverse that collection to build a tree and export either a self-contained HTML view or a JSON Canvas document. Maps and handoff briefs have independent selection rules. [Branch format and exports](branches.md)

Any client that can launch a command can consume `buko-memory context` as UTF-8 Markdown. A stdio MCP client can call `project_context` with a budget and decision count. Its launch configuration fixes the project directory. [MCP integration](mcp.md)

The format marker makes incompatible on-disk changes explicit. Proposals that change filenames, ordering, byte limits or shareable content should include an example using an existing version 1 memory.
