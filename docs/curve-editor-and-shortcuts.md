# Research: the curve editor in the Outliner, and Autograph's shortcuts from a plugin

Internal note of the Autograph 4D project, not published: keep it out of a public repository. Autograph 2027.1.0, 12 December 2026.
Probes: `probes/probe_curveeditor.py`, `probes/probe_shortcuts.py`; their dumps and captures are
`probes/out/curveeditor_dump.txt`, `probes/out/curveeditor_*.png`, `probes/out/shortcuts_dump.txt`,
`probes/out/keybind_settings_example.json`. Everything below was seen in a run unless it says
"not tried".

## 1. The curve editor

**Answer: yes, Autograph's own curve editor can be shown inside the Outliner, and a first version
is built** (toggle button in the Outliner's top bar). It is the Timeline panel's curve editor,
borrowed; it is not a second one and not a redraw of ours.

### What Autograph has

- The Timeline panel's QML (`CompositionPanelContent.qml`) holds two "modules" in a stack:
  `timelineModule` (the strips) and `curveEditorModule` (`CurveEditorModule.qml`: a small
  dope sheet for the ruler, the `CurveEditor` item, a time scroll bar). Which one shows is
  `compositionPanel.activeModuleType` (0 = strips, 1 = curves; QML names
  `AppLib.CompositionPanel.TimelineModuleType` / `CurveEditorModuleType`).
- `compositionPanel.curveEditorModule` is that item; it has `fitViewToSelection()` and
  `selectAllKeyFrames()`. Its toolbar (previous / next keyframe, constrain, Value Graph / Retime
  Graph) is a separate item, `curveEditorModule.contextualToolbar`, which Autograph puts into
  the Timeline panel's own header while curve mode is on.
- The Python API has nothing for any of this. The composition panel is reached as the Outliner
  already does for its menus: the Timeline's QML item, then its `compositionPanel` property.

### Three routes tried

| Route | Result |
|---|---|
| A. Set `activeModuleType = 1` on the Timeline panel | Works (the Timeline itself shows curves). Nothing appears in the Outliner. |
| B. Make a second `AppLib_D.CurveEditorModule` of our own with `compPanel` = the Timeline's | **Autograph ends at once**, at creation. Do not try again without a new idea. |
| C. Give the Timeline's own `curveEditorModule` item another visual parent (ours), size it, hand it back later | **Works.** Curves are drawn in our item, the mouse works in it (it is the real editor), and after handing back the Timeline is as before. |

### What route C needs (each line was a failed capture first)

1. **The Timeline panel must be in curve mode while the module is borrowed.** With the Timeline
   left on its strips, the borrowed editor shows the grid, the box around the keyframes and
   "7 keyframe(s) selected", but draws no curve.
2. **Switching the mode resizes the module** to the Timeline's own area (seen: 707 x 450 inside
   our 996 x 456 holder). Setting the size again afterwards holds (checked one second later and
   after selection changes). The pane sets it again whenever it changes.
3. **It draws the curves of the parameter rows selected in the Timeline.** A selected layer row
   alone shows nothing. Layer rows and parameter rows can be selected together
   (`tl.setSelectedRows([tl.getRow(layer), tl.getRow(param, dim), ...])`), so the layer stays
   selected for the Outliner, the Inspector and Attributes while its curves show. The rows do
   not have to be unfolded in the Timeline. A parameter row's `row.model[0]` is None (the
   layer's is the layer).
4. Handing back: set the item's parent to the stack it came from, then the old mode. The stack
   hides it again by itself.
5. The toolbar item can be re-parented too while the Timeline is on its strips (it has no parent
   then, 194 x 24); while curve mode is on it sits in the Timeline's header and taking it from
   there gave it a size of 0 x 0. Not used in the first version.

### What is built (not committed)

- `plugins/autograph_4d/qml/components/OlCurvePane.qml`: the holder. Takes the module when the
  mode goes on, gives it back when it goes off, when the pane is destroyed, or when somebody
  else switches the Timeline back to its strips (then the Outliner leaves curve mode too).
- `ol_backend.py`: `curveMode`, `setCurveMode`, `_curve_rows` (the keyframed values of the
  selected layers, one Timeline row per dimension that has keyframes; Visible is left out),
  `_curve_upkeep` (selects the rows again when the Timeline's selection changed under it, at
  most every fourth poll), `curvePick` (a click on a key row's name: only that curve; Ctrl adds
  or removes; the same click again shows all).
- `Outliner.qml`: the button `olCurves` right of the viewer link, the pane over the strip side
  (ruler to zoom bar; the editor has its own ruler, playhead and scroll bar), key row names
  clickable in curve mode.
- Test: `probes/test_outliner.py` `s_curves1..3` (three checks: shown and sized, rows selected
  and picked, given back). Outliner test 183 checks, passes, clean exit, three runs. Capture
  `probes/out/outliner/04_curves.png`.

### Second round, same day

- **Toolbar** (the user: "a bar with the missing buttons above the Curve editor ... at the same
  height and size as the other buttons"): our own buttons in the Outliner's header, which work
  the items of Autograph's toolbar (`curveEditorModule.contextualToolbar`, children by
  objectName). `goToPrev` / `goToNext` have no QML handler, Autograph listens to their signal:
  calling `button.clicked()` from QML works (the time moved to the next keyframe in the test).
  The graph kind is the dropdown `graphMode`'s `currentEntryID` ("valueGraph" / "retimeGraph"),
  settable. Constrain is `compositionPanel.settings.curveEditorXYConstrain`, settable (a user
  setting: the test puts it back). All of this works while the toolbar item sits in the hidden
  Timeline's header.
- **Curve values** (FCurveParam: Color Curves' channels, Remap Curve, Color Correct's Shadows /
  Highlights). The Inspector's button calls `param.revealCurveInGraphEditor()` on the QML-side
  Param. Reaching that Param through the Inspector's node tree failed for a value on a
  **modifier**: `getChildNodeByPathElement` finds a generator by its name but not a modifier
  (unique name and display name both tried; the node offers nothing to list its children).
  **Not needed:** selecting the value's row in the Timeline (`tl.getRow(param, 0)`) with the
  Timeline in curve mode shows the curve, with the small time ruler above it, exactly as the
  Inspector's button does. That is what the Attributes button does (`ap_backend.openCurveEditor`),
  through the Outliner when one shows (`ol_backend.showCurveEditor`, which also stops the
  Outliner from selecting its own rows over it), else by switching the Timeline itself
  (`OlNativeMenu.showCurves`).
- The up / down buttons of the render order were removed from the Outliner at the user's word.
- The module is now always handed back with the Timeline on its strips.

### Limits and open points of this first version

- **Needs the Timeline panel in the workspace** (hidden tab is fine), like the rest of the
  Outliner. Two Outliners cannot both show it; nor can the Outliner and a visible Timeline.
  A visible Timeline shows an empty area while the Outliner has its editor.
- The mode is not saved: Autograph starts with the strips.
- The editor's time zoom and scroll are its own, not the Outliner's.
- The toolbar is ours (second round); what Retime Graph shows for a layer without time
  remapping was not looked at.
- With curve mode on, the Timeline's selection holds parameter rows. The Attributes panel reads
  a selected parameter row as its owning effect, so a keyframed value of a generator or modifier
  may add that effect to what Attributes shows. Not looked at on screen.
- A parameter row picked by hand in the real Timeline is replaced by the Outliner's choice at
  the next upkeep.
- Not tried: a real mouse in the borrowed editor inside the Outliner (the probe's captures show
  it drawing; dragging a keyframe there was not scripted), undo of edits made there, a
  workspace switch or a project close while the mode is on, the audio part, UI scales other
  than 100 %.

## 2. Shortcuts in Autograph's Preferences

**Answer: a plugin can re-bind Autograph's existing shortcuts (two ways), but cannot add entries
of its own to the Preferences list.** So a shortcuts editor panel can edit Autograph's commands
for real; our panels' own commands (Alt + G) have to stay in our own table, which the same
editor can show next to them.

### What Autograph has

- A registry of shortcuts, a tree: categories ("Global", "Layer stack", ...) and commands. A
  command's ID is its path, e.g. `["layerStack", "frameKeyframes"]`. The Preferences list has
  175 rows.
- In QML: `UICore.ShortcutInstance { shortcutID: [...]; target: item; activationFlags: Hover |
  Focus | Global; onActivated: ... }` binds a piece of UI to a registered command. Its
  `shortcut` is the registry's node: `label`, `nativeText` / `portableText` (the key),
  `categories`, `readOnly`, `isCategory`, `description`, `autoRepeat`, `activateOnRelease`.
  All read-only from QML: there is no setter for the key.
- `UICore.Globals.shortcutRegistry` exists but offers one function, `getShortcutFirstSequence`.
- The Preferences page (`SettingsPanelContent.qml`, Keyboard Shortcuts tab) works through
  `shortcutsEditorController`: `selectedShortcut`, `recording` (settable), `startedSequence`,
  `setShortcutFilterText(text)`, `resetSelectedShortcut()`, `resetAllShortcuts()`. Its list is
  a `UICore.TableView` named `shortcutsTable` whose rows are QML items (`rowsPlaceholder`
  children with `selected`, `rows`, `depth`); there is no item model to read.
- The Python API: only `Application.registerMenuItem(callback, hierarchy, icon, keySequence)`.

### The user's changes are a small JSON file

`Documents\Maxon\Autograph\Settings\com.leftangle.AppLib.AutographKeybindSettings.json`. It
does not exist until a shortcut is changed, and holds only the changed ones:

```json
{ "Reg": { "Props": { "shortcutUserValues": [
    { "grouping": "layerStack/frameKeyframes", "userSequences": ["Ctrl+Alt+Shift+F8"] }
] } } }
```

`grouping` is the ID joined with "/", the sequences are Qt's portable text. It was written when
Autograph quit, not at the moment of the change.

### Ways to change a shortcut, as tried

| Way | Result |
|---|---|
| Set the key on the node from QML | No such property. |
| Drive the Preferences page: open its popup (`__TitleBar_openSettingsButton.popup.open()`), show the tab (`settings.settingsCurrentTab = 2`), click the row (synthetic mouse), `controller.recording = true`, send the key to the window | **Works, live**: "Frame Keyframes" went from F to Ctrl+Alt+Shift+F8 at once, and the file above was written at quit. Needs the popup open (it can be closed again right after). |
| Write the JSON file | The format is known (above). Read at start, so it needs a restart. **Not tried: that a hand-written file is taken at the next start** (only seen: Autograph's own file, and that a file with an unknown entry is left alone). |
| `resetSelectedShortcut()` right after the recording | Did nothing in the probe (the key stayed). Not looked into; maybe it needs a later moment. |

### Adding entries of our own: not possible

- A `ShortcutInstance` with an ID that is not registered (`["autograph4d", "groupUnderNull"]`)
  has `shortcut` = null: it registers nothing.
- An entry with such an ID written into the keybind file makes no command either (the file was
  left as it was).
- `registerMenuItem(..., keySequence)` does not appear in the Preferences list. Not tried:
  whether its key fires, and whether it wins over a panel that has the keyboard. It is fixed at
  registration, so re-binding it would mean reading our own file at start-up and a restart.

### The user's decision (12 December)

"The future shortcuts panel checks the shortcuts autograph has set and loads them in next to the
shortcuts the plugin uses. The shortcuts the plugin uses will be saved in the plugin preferences.
Where presets are also stored. But I will make a design for the shortcuts panel soon." So:
Autograph's shortcuts are read and listed, the plugin's own are kept in the plugin's file in
`%LOCALAPPDATA%\Maxon` (as `ap_shortcuts.py` does today). Wait for the design before building.
Whether the panel should also change Autograph's shortcuts was not said.

### What this means for a shortcuts editor panel

- **Listing Autograph's commands with their keys**: possible, by reading the rows of the
  Preferences table (needs the popup opened once, hidden as fast as possible), or per command
  through a `ShortcutInstance` when the ID is known (no popup needed, but the IDs must be
  collected first; the table gives labels, not IDs, except through `selectedShortcut.categories`
  after selecting each row).
- **Changing them**: live through the controller (popup opens for a moment), or by writing the
  JSON file and asking for a restart. Both write the user's real settings: an editor must show
  what it changes and keep a way back (`resetSelectedShortcut` has to be made to work first).
- **Our own commands** (`ap_shortcuts.py`, today only "Group Under Null"): stay in
  `%LOCALAPPDATA%\Maxon\Autograph-autograph_4d-shortcuts.json`; the editor writes that file,
  which is read when it changes, so no restart.
- **Conflicts**: our lists claim their keys before Autograph's shortcuts
  (`Keys.onShortcutOverride`), so a panel key wins while that panel has the keyboard. An editor
  should warn when one of our keys is also one of Autograph's (`getShortcutFirstSequence` or
  the table's texts give Autograph's side).

### Care taken, and one slip

The write test changed "Frame Keyframes" in the real settings, and the reset in the probe did
not take it back. The keybind file that Autograph wrote because of it (there was none before)
was moved out to `probes/out/keybind_settings_example.json`, so the shortcut is F again; the
Settings folder was compared against a copy made before the test (only Autograph's own
effect-usage counter differs). `probe_shortcuts.py` only writes with `AG_SC_WRITE=1`: copy the
Settings folder first and compare afterwards.
