# Node Graph for Autograph

A panel for Maxon Autograph 2027.1 that lets you composite in a node graph. Layers, generators and modifiers are nodes, and you wire them together top to bottom.

A graph is an ordinary composition underneath, so Autograph renders, saves and undoes it like any other. You can turn an existing composition into a graph, or start with an empty one.

This is an unofficial project. It is not affiliated with or endorsed by Maxon.

It is in active development. Read "Known limits" before relying on it, and keep a copy of important projects.

![A small graph: three layers merged, then a Graph Out](readme_assets/panel.png)

## Requirements

- Maxon Autograph 2027.1 or newer, on Windows 11. Older versions lack scripting calls the plug-in is built on; installed there, it adds no panel and says so in its log. macOS has not been tried.
- Nothing else to install: the plug-in uses the Python and PySide6 that ship with Autograph.
- A Timeline and a Project panel somewhere in the workspace (a hidden tab is enough). Copy and paste go through the Timeline, drops from the Project panel are read from it.

## Install

1. Download this repository (**Code > Download ZIP**) or clone it.
2. Copy the folder `plugins/node_graph` into Autograph's start-up scripts folder, `Documents\Maxon\Autograph\Python`. Create the `Python` folder if it is not there. The result must be `Documents\Maxon\Autograph\Python\node_graph\init.py`.
3. Restart Autograph.
4. Open the panel with **Panels > Node Graph**.

To update, replace the folder with the new one and restart Autograph. To uninstall, delete the folder.

## Getting started

- **New graph:** the plus in the panel's bar, **Node Graph > New Node Graph Layer...** in the main menu, or "Node Graph..." in the Timeline's new-layer menu. Choose an empty graph, or a composition to take apart into nodes. The composition you choose is copied; the original stays as it is.
- **Add nodes:** the Generator, Modifier and Utility buttons, a right-click on the board, or drag footage and compositions in from the Project panel or from Explorer.
- **Graph Out** is what the graph shows. A graph can have several; click the icon of one to make it the output.

![The panel docked below the viewer](readme_assets/window.png)

## What you can do

**Nodes**

- A layer node carries its modifiers as tags. A modifier can also be a node of its own in the wire.
- A Merge node takes any number of pictures. A Transform node moves every node that follows it.
- The left side of a node takes a mask, a Transform to follow, or a modifier node to share values with. Modifiers that need a second picture (a displacement map, a matte) get a port for it.
- Selecting a node brings its settings into the Inspector: the layer's, or the modifier's for a modifier node.
- Hover a node for its buttons: eye, solo, add a modifier. Click its icon to give it a colour, also for several selected nodes.
- A map of the whole graph in the corner; it can be switched off.

**Wires**

- Drag from a port or from the arrows beside a node. With several nodes selected, all of them are wired, in the order you selected them.
- Hold Shift while you drag a wire and move over several nodes: the wire runs through them in that order.
- Double-click a wire to take it off.
- Every port says what it is for when you hover it, and so does a label while you drag a wire.

**Drags**

| Drag | Does |
|---|---|
| Ctrl + drag | Duplicates the selected nodes |
| Alt + drag | Takes the nodes out of their wires; the wire closes behind them. Dropped on another wire, they go in there |
| Drag a tag | Moves the modifier to another node, or onto the board as a node of its own |
| Ctrl + drag a tag | Copies it instead |

**Modifier tags**

- Ctrl or Shift + click selects several, on any number of nodes. Delete, cut, copy and drags then work on all of them.
- Middle-click switches a modifier off and on.
- When a node is full, the mouse wheel scrolls its tags.

**Node folders**

- A node folder is a graph inside a node, with one input and one output. Its button opens it; a breadcrumb leads back.
- Select several nodes, right-click and choose "Group into Node Folder" to make one from them. One undo takes it apart again.
- A folder can be used several times, in any graph. Every use shows the same inside with its own input, so a change inside shows everywhere.
- Dragging a folder in from the Project panel makes another linked use of it.
- Another node graph used as a node has a button that opens it.

**Edit**

- Ctrl+X, Ctrl+C, Ctrl+V and Delete for nodes and for selected tags; the same in the right-click menu.
- Everything is one undo step in Autograph's own undo history.
- You can still edit a graph's composition in the Timeline or the Inspector. The panel follows, and mends what a deletion or an undo there left behind.

## Known limits

- 3D layers, cameras and lights are left out when a composition is taken apart; the panel says so.
- Grouping is refused when the selection takes pictures from several nodes outside, or is used outside in several places. The panel names the nodes to select as well.
- A node folder cuts its picture to the composition's frame, going in and coming out, like any composition.
- A folder inside a folder that is used several times does not get the outer folder's pictures.
- A value link that crosses a folder's border ignores the time offset of a retimed layer. A modifier shared across the border becomes an independent copy. The panel tells you when either happens.
- A chain in which each Merge shows the previous picture plus a modified copy of it gets slow to edit: each level about doubles the time (3 s at five levels, 40 s at eight). That time is spent inside Autograph.
- Adjustment layers: a blur differs in a rim along the picture's border. Preserve Underlying Transparency is only kept with the Normal blend mode.
- Undoing a new folder leaves its compositions in the project; the next new folder reuses them.
- The first time a graph made by an older version is shown, its layers are put in wiring order. That step is not in the undo history.
- Not tried: image sequences, audio, graphs of more than about 50 nodes, third-party effects as nodes.

## For developers

The repository also holds what is needed to work on the plug-in:

| Path | What |
|---|---|
| `plugins/node_graph/` | The plug-in: Python modules and QML |
| `docs/node-graph.md` | How it is built, what was found out about Autograph on the way, and what is open |
| `docs/` otherwise, `AGENTS.md` | Notes on building Autograph plug-ins in general, for people and coding agents |
| `probes/test_ng_*.py` | End-to-end tests that run inside Autograph |
| `tools/` | Scripts that install the plug-in and run a script in a fresh Autograph |

Install from a clone, and run the tests (PowerShell, with Autograph closed):

```
powershell -ExecutionPolicy Bypass -File tools\install-plugin.ps1 -Name node_graph
powershell -ExecutionPolicy Bypass -File tools\run-in-autograph.ps1 -Script probes\test_ng_panel.py -Install node_graph -TimeoutSec 240
```

Results are written to `probes\out` and end in `ALL OK`. The tests start their own Autograph with empty caches of their own and refuse to run while Autograph is open. "Tests" in [docs/node-graph.md](docs/node-graph.md) has the rest.

Autograph 2027.1 often crashes on quit after a script made a layer, with no plug-in loaded, so a crash at the very end of a test run is not a fault of the plug-in ([docs/autograph-2027.1.md](docs/autograph-2027.1.md)).

## License

MIT, see [LICENSE](LICENSE).
