# Autograph plugin development

Notes for building plugins for Maxon Autograph, a motion design and compositing application, on Windows.

**About this folder.** It holds one plug-in, **Node Graph** (`plugins/node_graph`): compositing in a node graph, for Autograph 2027.1. What it does is in [README.md](README.md); how it is built, what was found out about Autograph on the way and what is still open is in [docs/node-graph.md](docs/node-graph.md). Read that note before changing the plug-in. The other notes were copied on 2026-12-15 from the Autograph 4D project, where they were learned by building six panels.

| Path | What |
|---|---|
| `plugins/node_graph/` | The plug-in. Python modules `ng_*.py`, the interface in `qml/` |
| `docs/` | The notes, one topic per file; the list below says when to read which |
| `tools/` | Install a plugin, smoke-test a panel, run any script in a fresh Autograph, read a crash dump |
| `probes/test_ng_*.py`, `ng_common.py` | The end-to-end tests, run inside Autograph; `ng_common.py` holds what they share |
| `probes/probe_ng*.py` | Measurements and the records of how Autograph was found to behave |
| `probes/probe_api.py`, `probe_qmldump.py` | Make the API dump and the QML sources (below) again |
| `readme_assets/` | The pictures of the README: captures made by `test_ng_panel.py` |

**Not in the repository** (`.gitignore`). On the author's machine these exist; in a fresh clone they do not:

| Path | What | How to get it |
|---|---|---|
| `probes/out/api_dump.txt` | The whole `Autograph` Python API of 2027.1.0 with docstrings. Grep it before guessing | `tools\run-in-autograph.ps1 -Script probes\probe_api.py` |
| `probes/out/qml_src/`, `qrc_files.txt` | Autograph's own QML sources and every built-in resource, including the icons | `tools\run-in-autograph.ps1 -Script probes\probe_qmldump.py` |
| `probes/out/plugins_dump.txt`, `qm_strings.txt` | The built-in effects; the interface texts | Not needed for Node Graph; made by probes of the Autograph 4D project |
| `probes/out/` otherwise | What tests and probes write: results, captures, test projects | Run the test |
| `plugins/panel_template/`, `plugins/widget_gallery/` | The smallest complete panel, and a larger example with every control | Only needed for a *new* plugin: the steps under "Making a new panel plugin" use them. `plugins/node_graph` shows the same things in use |
| `mockups/` | The user's two design pictures, which the look and behaviour follow | Ask the user; `readme_assets/` shows the result |

The dumps hold Maxon's own material: for reference on one machine, not for publishing. Never commit them.

## Continuing work on Node Graph

1. Read [docs/node-graph.md](docs/node-graph.md) whole. "How a graph is stored" and "Findings" explain choices that look odd and are not: most are there because the plain way crashed or froze Autograph.
2. Make the API dump if it is missing (table above).
3. Change sources in `plugins/node_graph` only. Run the test that covers the change, one at a time, always with `-Install node_graph`:

   ```
   tools\run-in-autograph.ps1 -Script probes\test_ng_graph.py   -Install node_graph -TimeoutSec 420
   tools\run-in-autograph.ps1 -Script probes\test_ng_panel.py   -Install node_graph -TimeoutSec 240
   tools\run-in-autograph.ps1 -Script probes\test_ng_project.py -Install node_graph -TimeoutSec 240
   ```

   A result in `probes\out\test_ng_*.txt` has to end in `ALL OK`. The whole of `test_ng_graph.py` takes longer than one run allows: do it in parts with `$env:NG_SCENES`, as "Tests" in the note says. State on 2026-12-18: 510, 122 and 16 checks, all right.
4. Look at the captures in `probes\out\ng_panel` after a change to the interface. The tests send mouse and key events by script; how a drag feels under a real hand only the user can say, so ask them to try it.
5. Write down what you find in `docs/node-graph.md`, with an evidence label (below), and keep "Known limits" there and in the README true.
6. Commit when the user asks.

Open, in the order in which they would help most: a group with several inputs or outputs (now refused); the time offset of a retimed layer in a link across a folder's border; a folder inside a folder that is used several times; image sequences, audio and third-party effects, which were never tried.

**The worked example is not copied.** Where a note names `plugins/autograph_4d`, a `probes/test_*.py` other than those here, or a probe or dump that is not here, it means the Autograph 4D project: on the author's machine the folder `Autograph 4D` beside this one, for everybody https://github.com/itsWlf/autograph-4d (the plugin and its tests). Read there, do not change anything there. `CLAUDE.md`, `designs/` and `documentation/` in the notes are that project's too, and "the user" is the same person, a motion designer.

Autograph has two extension routes:

- **Python + QML** for dockable panels, menu items, start-up scripts and project automation.
- **OFX (C++)** for image effects. An OFX plugin adds a modifier with host-drawn parameters; panels and other interface elements belong to the Python route.

Target Autograph 2027 unless the task says otherwise.

## Making a new panel plugin

The steps below make a separate plugin from the template. (Adding a panel to Autograph 4D itself is
[docs/building-panels.md](docs/building-panels.md); its parts on tree lists, drag and drop, keys,
menus and native panels as engines are useful for any plugin.)

This path was followed end to end on 2026-11-25: the template opened in Autograph 2027.0.0, its button called Python, and Autograph quit with exit code 0.

1. **Copy the template.** Copy `plugins/panel_template` to `plugins/<name>` (lowercase with underscores). In the copy, rename `pt_backend.py` to `<prefix>_backend.py` and update its import in `init.py`, set `PANEL_ID` and `PANEL_LABEL` in `init.py`, and replace the "Panel Template" heading in `qml/Main.qml`.
2. **Read the rules.** Read "Gotchas" in [docs/python-panels.md](docs/python-panels.md) before editing `init.py`. The template already obeys them; each one that is broken crashes Autograph or hides your errors.
3. **Build.** Put the interface in `qml/Main.qml` and the Python logic in the backend class. Give every item you want to check an `objectName`. For controls, read [docs/qml-uicore-controls.md](docs/qml-uicore-controls.md); for your own widgets, [docs/custom-widgets.md](docs/custom-widgets.md); for project edits, [docs/scripting-api.md](docs/scripting-api.md). `plugins/widget_gallery` has a working example of each control and of QML reloading.
4. **Run it in Autograph.** The script installs the plugin, opens its panel, clicks and reads the named items, and quits:

   ```
   powershell -ExecutionPolicy Bypass -File tools\run-smoke-test.ps1 -Name <name> -PanelLabel "<PANEL_LABEL>" -Click <objectNames> -Read <objectNames>
   ```

   It refuses to start while Autograph is open. That instance is the user's: ask them to close it, and leave it running until they do.
5. **Check the result.** The plugin is done when all of these hold:
   - the `Exit:` line says `"finished" with exit code: 0`;
   - `"errors"` in the printed report is empty and `"finished"` is true;
   - the Autograph.log lines printed for the plugin hold only your own log messages;
   - the `-Read` texts are the values you expect;
   - you have opened `%TEMP%\widget_gallery_smoke\panel_after.png` and it shows the intended interface. A dark red panel with a traceback means `createMainItem` failed.
   Run from this folder on 2026-12-15 (Autograph 2027.1.0, the user's own panel layout), the template opened, its button called Python and Autograph quit with exit code 0, but both PNGs failed: "the item is not visible in its window". Not looked into; the likely cause is the panel opening as a tab behind another one. The Autograph 4D tests click the panel's tab to bring it to the front (`to_front` in its `probes/test_panel.py`) and run with the factory layout (its `tools/run-all-factory.ps1`).
6. **Hand over.** The plugin stays installed. Tell the user to restart Autograph and choose **Panels > \<PANEL_LABEL\>**. The smoke test proves the panel loads and its logic runs; how a control feels under a real mouse is something only the user can check, so ask them to try anything they drag or type into. To remove it: `tools\install-plugin.ps1 -Name <name> -Uninstall`.

## Rules learned the hard way

Crashes and lost data first. Details are in the docs; "Gotchas" in [docs/python-panels.md](docs/python-panels.md) has the rest.

- **Keep everything Autograph holds referenced from module globals**: panel instances, the panel factory, callbacks (module-level functions, no lambdas), and every layer, effect or Param a script makes. A collected object that Autograph still uses crashes it, often only on quit.
- **Never return a text value from `saveInWorkspace` / `saveInProject`.** It comes back as random bytes and can end Autograph when the workspace is loaded. Numbers, booleans, lists and dict keys survive. For any state with text in it, copy the method of `plugins/autograph_4d/ap_store.py` (JSON, compressed, stored as a list of whole numbers).
- **A native function that returns an object to your QML hands it to the QML engine to delete.** Do not keep such an object; see "Who owns an item that a function hands to QML" in [docs/sources-panel.md](docs/sources-panel.md).
- `Project.getPanels()` crashes Autograph on quit while another plugin's panel is open whose factory kept no reference to it. Avoid it where another route exists.
- Do not read the modifier list of a multi-dimensional Param just to look at it: reading fixes how many lists it has.
- Do not read the `plugin` role of Autograph's plug-in model from JavaScript: crash on quit.
- Removing or re-making a parent link on a 3D layer, or switching a linked layer between 2D and 3D, can crash. Read "3D layers and parenting" in [docs/outliner.md](docs/outliner.md) first.
- Multiply every pixel size in QML by `UICore.Theme.guiScaleFactor`.
- Autograph 2027.1 crashes on quit after a script made a layer, with no plugin loaded ([docs/autograph-2027.1.md](docs/autograph-2027.1.md)), so there an `Exit: crashed` line alone does not prove a fault of yours.

Working with Autograph on this machine:

- **Never touch a running Autograph**; it is the user's and may hold unsaved work. The scripts refuse to start while one is open: ask the user to close it.
- Run one test at a time. A script that edits a project calls `project.close(False)` before quitting, or Autograph waits forever on a save prompt.
- A locked screen makes captures empty and synthetic clicks fail. Check for `LogonUI` in the process list before looking for a bug.
- A script started with `--exe_script` has no `__file__`; take paths from `AG_PROBE_OUT` (set by `tools/run-in-autograph.ps1`).
- For an open API question: write a small probe, run it with `tools\run-in-autograph.ps1 -Script probes\<name>.py`, read its output in `probes\out`. Write a line to the log before each risky step, so that a crash shows where it happened.
- Do not let a test write the user's own files (settings, presets, workspaces). Copy the folder first and compare afterwards when it cannot be avoided.
- Plugin sources are edited in `plugins/<name>`, never in the installed copy under `Documents\Maxon\Autograph\Python`: installing replaces that folder. Other plugins of the user are installed there too; leave them alone, and give your modules a prefix of their own.

## Docs

Read the one that matches the task before writing code.

- [docs/environment.md](docs/environment.md): locating or launching anything Autograph-related on a Windows install (install folders, bundled Python, script folder, logs).
- [docs/python-panels.md](docs/python-panels.md): how a panel, menu item or start-up script works, the crash-on-quit gotchas, reloading, where errors appear, and saving panel state.
- [docs/custom-widgets.md](docs/custom-widgets.md): putting your own widgets in a panel (QML components, Python-drawn QML items).
- [docs/qml-uicore-controls.md](docs/qml-uicore-controls.md): using Autograph's own styled QML controls (`com.leftangle.UICore`) or its theme colours in panel QML.
- [docs/testing-in-autograph.md](docs/testing-in-autograph.md): running Python inside Autograph, taking screenshots, or checking a panel without a human (`--exe_script`, screenshots, driving the UI from a script), or when the smoke test in step 4 is not enough.
- [docs/scripting-api.md](docs/scripting-api.md): code that reads or edits compositions, layers, params, keyframes or effects.
- [docs/ofx.md](docs/ofx.md): building or installing an image effect.
- [docs/attributes-panel.md](docs/attributes-panel.md): changing `plugins/autograph_4d`, or writing any panel that reads the selection or edits Params, generators or modifiers.
- [docs/render-queue.md](docs/render-queue.md): changing the Render Queue panel, or anything that builds render entries, reads export settings or starts a render.
- [docs/building-panels.md](docs/building-panels.md): adding a panel to `plugins/autograph_4d`, the shared flat row model, the four kinds of tree list (scene-derived, panel-owned folders, Param tree, Autograph's embedded tree view), drag and drop, menus, native panels as engines.
- [docs/tool-panel.md](docs/tool-panel.md): changing the Tool Settings panel, or anything that needs the viewer's tools, a tool's option controls, or aligning / distributing layers.
- [docs/sources-panel.md](docs/sources-panel.md): changing the Sources panel, or anything that lists, moves, duplicates, selects or drags project items, or that changes the Panels menu.
- [docs/presets-panel.md](docs/presets-panel.md): changing the Presets panel or the preset stores, reading Autograph's Generators / Modifiers menus, making effects or layers from presets, one panel acting on another (`ap_live`), or testing several panels at once.
- [docs/release-0.1.0.md](docs/release-0.1.0.md): what the published GitHub release (folder `plugins/autograph_4d`) changed against the earlier local `plugins/attributes_panel`, and why; read it before relying on older notes about saved panel state or drags from the Project panel.
- [docs/review-prep.md](docs/review-prep.md): before cleaning up or reviewing `plugins/autograph_4d`: what the review pass of 2026-12-06 changed, and the findings it left open.
- [docs/autograph-2027.1.md](docs/autograph-2027.1.md): moving a plugin to Autograph 2027.1, or wondering whether a call exists there: what broke, the new API calls and what they replace, the built-in assets, and a crash on quit that is Autograph's own.
- [docs/autograph-2026.md](docs/autograph-2026.md): anyone asks for Autograph 2026 support, or something has to run in 2026 (what it lacks, what was decided, how to start it).
- [docs/curve-editor-and-shortcuts.md](docs/curve-editor-and-shortcuts.md): borrowing one of Autograph's own QML views (the curve editor) for a panel of yours, and what a plugin can do with Autograph's keyboard shortcuts.
- [docs/node-graph.md](docs/node-graph.md): changing `plugins/node_graph`, or wiring layers with Layer Image and Merge, moving or sharing modifiers, feeding different pictures into several layers that show one composition, pasting layers by script or moving them into another composition, finding links between values, adding to the Timeline's new-layer menu, or changing icons in the Project panel.
- [docs/outliner.md](docs/outliner.md): changing the Outliner panel, or anything that reads or edits layer timing (strips), parenting, the timeline's time or selection, or a viewer's composition.

## Evidence labels

Every factual claim in `docs/` carries one of these labels, with a date or version where it applies:

- **tested**: run inside Autograph on the authors' test machine (Windows 11), with the result seen.
- **observed**: seen on disk or in a log on that machine.
- **documented**: stated in Maxon's documentation for the version named.
- **inferred**: a reasoned guess awaiting a test.

When you test a claim, upgrade its label in place and add the date. When a test contradicts a claim, replace the claim.

## Adding docs

One topic per file in `docs/`, plus one line in the list above saying when to read it. Record what took effort to find: the gotcha, the working recipe, the reason behind a choice. For anything Maxon's docs or the install already state, link to it.
