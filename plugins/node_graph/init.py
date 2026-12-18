"""Node Graph: composite the layers of a composition in a node graph.

Adds a "Node Graph" panel, a "Node Graph..." entry in the Timeline's new-layer menu, a menu
"Node Graph > New Node Graph Layer...", and an icon for node graphs in the Project panel. Autograph
runs this file at start-up because it is ``<scripts dir>/<folder>/init.py``.

Where to begin reading: ng_graph.py (how a graph is stored), ng_wires.py and ng_read.py (what nodes
and wires are in Autograph), ng_nodes.py (editing), ng_folder.py, ng_convert.py; then ng_backend.py,
which is what qml/Main.qml talks to.
"""
import os
import sys
import traceback

import Autograph
from PySide6.QtCore import QByteArray, QMetaObject, Q_ARG, QTimer, QUrl
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuick import QQuickItem  # noqa: F401  registers PySide's QQuickItem converters

PLUGIN_DIR = Autograph.app.getScriptDirPath()
if PLUGIN_DIR not in sys.path:
    sys.path.insert(0, PLUGIN_DIR)

import ng_backend  # noqa: E402
import ng_graph  # noqa: E402
import ng_native  # noqa: E402
from ng_log import log  # noqa: E402

PANEL_ID = "com.wolfnimations.nodegraph.NodeGraphPanel"
PANEL_LABEL = "Node Graph"
ICON = os.path.join(PLUGIN_DIR, "icon.svg")
TICK_MS = 1000
SEARCH_EVERY = 5        # ticks between two searches for Autograph's panels
PAUSE = 30              # ticks without a try after one that failed

_ERROR_QML = b"""
import QtQuick
Rectangle {
    property string message
    color: "#3a1d1d"
    Text {
        anchors.fill: parent; anchors.margins: 12
        color: "#ffb4b4"; wrapMode: Text.Wrap; font.family: "Consolas"
        text: "This panel failed to load:\\n\\n" + parent.message
    }
}
"""

# Everything Autograph or QML holds is referenced from these globals; otherwise Autograph
# crashes on quit.
_live_panels = []
_ui = {"backend": None, "components": [], "picker": None, "menu": None, "bridge": None, "timer": None,
       "ticks": 0, "pause": 0, "failure": ""}


def _backend():
    if _ui["backend"] is None:
        _ui["backend"] = ng_backend.Backend(_dragged_names)
        _ui["backend"].pickerWanted.connect(_ask_for_composition)
        _ui["backend"].graphMade.connect(_tick)      # its icon at once
    return _ui["backend"]


def _load(name, properties):
    """An object made from qml/<name>; raises with QML's own message when it cannot be made."""
    comp = QQmlComponent(Autograph.app.getQmlEngine(), QUrl.fromLocalFile(os.path.join(PLUGIN_DIR, "qml", name)))
    _ui["components"].append(comp)
    if comp.isError():
        raise RuntimeError(comp.errorString())
    obj = comp.createWithInitialProperties(properties)
    if obj is None:
        raise RuntimeError(comp.errorString() or "nothing was created")
    return obj


class NodeGraphPanel(Autograph.CustomPanel):
    def __init__(self):
        super().__init__()
        self._item = None

    def createMainItem(self):
        try:
            self._item = _load("Main.qml", {"backend": _backend()})
            _backend().set_panel_item(self._item)
        except Exception:
            msg = traceback.format_exc()
            log("createMainItem failed:\n" + msg)
            comp = QQmlComponent(Autograph.app.getQmlEngine())
            comp.setData(QByteArray(_ERROR_QML), QUrl("node_graph_error.qml"))
            _ui["components"].append(comp)
            self._item = comp.createWithInitialProperties({"message": msg})
        return self._item

    # Autograph keeps numbers and switches that are saved here, but returns texts as random bytes.
    def saveInWorkspace(self):
        return {"map": bool(_backend().mapOn)}

    def loadFromWorkspace(self, data):
        if isinstance(data, dict) and "map" in data:
            _backend().mapOn = bool(data["map"])


def _make_panel():
    panel = NodeGraphPanel()
    _live_panels.append(panel)
    return panel


def _ask_for_composition():
    """Open the window that asks which composition the new graph is made from."""
    try:
        if _ui["picker"] is None:
            _ui["picker"] = _load("Picker.qml", {"backend": _backend()})
        QMetaObject.invokeMethod(_ui["picker"], "ask")
    except Exception:
        log("the composition picker failed:\n" + traceback.format_exc())


def _tick():
    """Timer callback: what the plug-in adds to Autograph's own panels.

    - "Node Graph..." in the Timeline's new-layer menu. Plug-ins have no official way to do that;
      the menu is a QML object that takes more entries.
    - An icon of their own for node graphs in the Project panel.

    The panels are looked for again every few seconds, because a change of workspace makes new
    ones; which compositions are graphs is checked every time."""
    if _ui["pause"] > 0:
        _ui["pause"] -= 1
        return
    if _backend().busy:
        return
    try:
        project = Autograph.app.getActiveProject()
        if project is None or project.isClosingProject() or project.loadingSerialization:
            return
        if _ui["menu"] is None:
            _ui["menu"] = _load("LayerMenu.qml", {"backend": _backend()})
        views = []
        if _ui["ticks"] % SEARCH_EVERY == 0:
            found = ng_native.find_items(ng_native.part_of_interest)
            views = found.get("projectPanelTreeView", []) + found.get("projectPanelGridView", [])
            for button in found.get("newLayerButton", []):
                QMetaObject.invokeMethod(_ui["menu"], "extend", Q_ARG("QVariant", button))
        _ui["ticks"] += 1
        graphs, names = ng_graph.graph_names(project)
        ng_native.show_icons(_bridge(), views, graphs, names)
    except Exception as e:
        _ui["pause"] = PAUSE
        if str(e) != _ui["failure"]:
            _ui["failure"] = str(e)
            log("adding to Autograph's panels failed:\n" + traceback.format_exc())


def _bridge():
    if _ui["bridge"] is None:
        _ui["bridge"] = _load("ProjectBridge.qml", {"graphIcon": QUrl.fromLocalFile(ICON)})
    return _ui["bridge"]


def _dragged_names(text):
    return ng_native.dragged_names(_bridge(), text)


def _on_project_about_to_close(_project):
    if _ui["backend"] is not None:
        _ui["backend"].project_closing()


def _on_application_closing():
    _ui["timer"].stop()
    if _ui["backend"] is not None:
        _ui["backend"].shutdown()


if getattr(Autograph, "VERSION", 0) >= 20270100:
    Autograph.app.onProjectAboutToClose(_on_project_about_to_close)
    Autograph.app.onApplicationClosing(_on_application_closing)
    Autograph.app.registerPanelClass(_make_panel, PANEL_ID, PANEL_LABEL, ICON, True)
    Autograph.app.registerMenuItem(_ask_for_composition, "Node Graph/New Node Graph Layer...", ICON, "")
    _ui["timer"] = QTimer()
    _ui["timer"].setInterval(TICK_MS)
    _ui["timer"].timeout.connect(_tick)
    _ui["timer"].start()
    log("registered panel %s from %s" % (PANEL_ID, PLUGIN_DIR))
else:
    log("Node Graph needs Autograph 2027.1 or newer, which added the calls that duplicate compositions and link layers.")
