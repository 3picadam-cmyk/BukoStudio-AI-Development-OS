# Branches and memory maps

Use a branch when two lines of work need different next steps. A designer can resume touch interaction while another contributor tests the keyboard. Both can navigate from the same project overview.

## Create a branch and resume it

```sh
buko-memory init field-notes --title "Field notes" --purpose "Prepare an offline workshop."
buko-memory branch field-notes input --title "Input" --purpose "Track navigation behavior."
buko-memory branch field-notes input/keys --title "Keyboard" --purpose "Handle simultaneous keys."
buko-memory decision field-notes --branch input/keys --title "Use held-key state" --reason "A release clears only the corresponding direction."
buko-memory handoff field-notes --branch input/keys --done "Recorded single-key cases." --next "Test diagonal movement."
buko-memory context field-notes --branch input/keys
buko-memory check field-notes --branch input/keys
```

Create parents first. Branch keys use lowercase ASCII letters, digits and interior hyphens, up to 40 characters per key and eight levels. The display title and note text accept Unicode. The child is an ordinary version 1 memory at `Branches/input/Branches/keys`. Its overview links back to its parent. Existing memories acquire a branches folder only when their first child is created.

Root commands continue to select the root. A branch brief or validity check selects only that memory. The map walks marked children in the reserved `Branches` folders. Root and branch briefs never follow links between notes. To give an MCP client just the keyboard memory, configure its existing server launcher with the keyboard memory directory as its startup argument. [MCP setup](mcp.md)

## Explore the map

```sh
buko-memory map field-notes --output field-notes.html
buko-memory map field-notes --format canvas --output field-notes/Workstreams.canvas
```

Open the HTML in a browser. Search for a title or branch key, collapse a subtree, or expand the whole map. The standalone file contains branch titles, keys and relative source paths. Decision text and handoff bodies stay in their files.

For the Canvas command above, open `field-notes` as the Obsidian vault. Each file card opens its actual overview, including any content you put in it. If the memory lives under a larger vault, pass its root explicitly.

```sh
buko-memory map "Studio Notes/Field notes" --format canvas --vault-root "Studio Notes" --output "Studio Notes/Field notes map.canvas"
```

Maps are snapshots. Re-export after adding branches or changing titles. Choose a fresh output filename to keep existing files or manual Canvas arrangements. With no output filename the command prints the export to standard output.

The Canvas export uses stable node IDs and a left-to-right layout, with one edge for each parent-child relationship. [JSON Canvas 1.0](https://jsoncanvas.org/spec/1.0/)
