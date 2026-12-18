"""Node graphs in the Project panel (icon in the list and in the grid), and dropping project items
and files on the graph. An OS drag cannot be scripted: the drag events are sent to the window with
the data a real one carries. Needs the installed plug-in (-Install node_graph)."""
import base64, os, struct
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
src = open(os.path.join(HERE, "test_ng_panel.py"), encoding="utf8").read().split("\nsequence(w")[0]
exec(compile(src.replace('"test_ng_panel.txt"', '"test_ng_project.txt"').replace('"ng_panel")', '"ng_project")'), "helpers", "exec"))
from PySide6.QtCore import QMimeData
from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
ASSETS = "C:/Program Files/Maxon Autograph 2027/resources/BuiltinAssets/"


def ui():
    return next(c for c in Autograph.CustomPanel.__subclasses__() if c.__name__ == "NodeGraphPanel").createMainItem.__globals__["_ui"]


def panel_content():
    return next(i for i in items() if i.metaObject().className().startswith("ProjectPanelContent"))


def create():
    e = proj.importFootage(ASSETS + "Car_Chase.mp4", False, None, True); K.append(e); e.getProjectItem().setDisplayName("Film")
    f = proj.createFolder(None, True); K.append(f); f.setDisplayName("Folder")
    c = proj.createComposition(f, True); K.append(c); c.getProjectItem().setDisplayName("In a folder"); S["deep"] = c
    c.setFormat(640, 360, 1.0); layer(c, "X", eff("Autograph.NoiseGenerator"))
    a = proj.importFootage(ASSETS + "Music.wav", False, None, True); K.append(a); a.getProjectItem().setDisplayName("Sound")
    backend().create(S["src"].getProjectItem().getUniqueName())
    S["graph"] = next(i for i, c in ((i, i.getMainEffectInstance()) for i in proj.getAllProjectItems()) if i.getDisplayName() == "Shot 010 Graph"); K.append(S["graph"])


def icons(kind="list"):
    """{item name: file name of its icon} as the panel shows them."""
    out = {}
    if kind == "list":
        for r in [i for i in items() if i.metaObject().className() == "ProjectPanelTreeViewDelegate"]:
            lab = [i for i in items_below(r) if i.metaObject().className().startswith("IconLabel")]
            text = [i for i in items_below(r) if isinstance(i.property("text"), str) and i.property("text")]
            img = [i for i in items_below(lab[0]) if "IconImage" in i.metaObject().className()] if lab else []
            if img and text and r.isVisible():
                out[text[0].property("text")] = img[0].property("source").toString().split("/")[-1]
    else:
        for c in [i for i in items() if i.metaObject().indexOfProperty("typeIcon") >= 0]:
            img = [i for i in items_below(c) if i.objectName() == "ngIcon"]
            out[c.property("name")] = img[0].property("source").toString().split("/")[-1] if img else "untouched"
    return out


def items_below(root):
    out, stack = [], list(root.childItems())
    while stack:
        it = stack.pop(0); K.append(it); out.append(it); stack[:0] = it.childItems()
    return out


def list_icons():
    got = icons(); check("only the graph has the icon", got.get("Shot 010 Graph") == "icon.svg" and list(got.values()).count("icon.svg") == 1, got)


def add_many():
    """Rows are used again for other items when the list changes."""
    for n in ("Aaa", "Bbb", "Ccc"):
        c = proj.createComposition(None, True); K.append(c); c.getProjectItem().setDisplayName(n)
    S["graph"].setDisplayName("Aab Graph")


def list_icons2():
    got = icons(); check("still right after items came in above", got.get("Aab Graph") == "icon.svg" and list(got.values()).count("icon.svg") == 1, got)
    S["graph"].setDisplayName("Shot 010 Graph")


def layout(grid):
    """As the Project panel's own view button does."""
    comp = QQmlComponent(Autograph.app.getQmlEngine())
    comp.setData(QByteArray(b"""import QtQuick
import com.leftangle.AppLib 1.0 as AppLib
QtObject { function go(c, grid) { c.projectPanel.layoutMode = grid ? AppLib.ProjectPanel.Grid : AppLib.ProjectPanel.Tree } }"""), QUrl("ng_layout.qml"))
    h = comp.create(); K.extend([comp, h])
    QMetaObject.invokeMethod(h, "go", Q_ARG("QVariant", panel_content()), Q_ARG("QVariant", grid))


def to_grid(): layout(True)


def grid_icons():
    got = icons("grid"); w("   grid", got)
    check("grid: only the graph has the icon", got.get("Shot 010 Graph") == "icon.svg" and list(got.values()).count("icon.svg") == 1)


def back(): layout(False)


def data(names):
    """What a Project panel drag of these items carries."""
    N = __import__("ng_native"); br = ui()["bridge"]
    QMetaObject.invokeMethod(br, "addresses", Q_ARG("QVariant", panel_content().property("projectItemTreeModel")))
    at = {u: int(p.split("(0x")[1].rstrip(")").split(",")[0], 16) for p, u in json.loads(br.property("out"))}
    S["pairs"] = at
    by = {i.getDisplayName(): i.getUniqueName() for i in proj.getAllProjectItems()}
    return base64.b64encode(struct.pack(">i", len(names)) + b"".join(struct.pack(">Q", at[by[n]]) for n in names))


def drop(mime, dx=0.5, dy=0.85):
    v = find("ngView"); win = v.window(); p = v.mapToScene(QPointF(v.width() * dx, v.height() * dy))
    S["at"] = p; K.append(mime)
    for ev in (QDragEnterEvent(p.toPoint(), Qt.CopyAction | Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier),
               QDragMoveEvent(p.toPoint(), Qt.CopyAction | Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier),
               QDropEvent(p, Qt.CopyAction | Qt.MoveAction, mime, Qt.LeftButton, Qt.NoModifier)):
        K.append(ev); QCoreApplication.sendEvent(win, ev)
    return ev


def item_mime(names):
    m = QMimeData(); m.setData("ProjectPanelDragMimeTypeKey", QByteArray(data(names))); return m


def drop_items():
    S["t0"] = titles()
    ev = drop(item_mime(["Film", "In a folder"]))
    check("drop accepted as a copy", ev.isAccepted() and ev.dropAction() == Qt.CopyAction, ev.dropAction())
    w("   ", S["at"]); check("every item has an address", len(S["pairs"]) == len(proj.getAllProjectItems()) - 1, (len(S["pairs"]), len(proj.getAllProjectItems())))
    new = [t for t in titles() if t not in S["t0"]]
    check("film and composition are nodes", sorted(new) == ["Film", "In a folder"], new)
    v = find("ngView"); r = find("nodeGraphRoot"); n = find("ngNode_Film"); q = n.mapToScene(QPointF(75, 15))
    check("where it was dropped", abs(q.x() - S["at"].x()) < 40 and abs(q.y() - S["at"].y()) < 12, (q, S["at"]))


def undo_drop():
    proj.undo(); backend().refresh(); check("one undo removes both", titles() == S["t0"], titles()); proj.redo(); backend().refresh()


def drop_bad():
    S["t0"] = titles(); drop(item_mime(["Sound", "Folder", "Shot 010 Graph"]), 0.2)
    check("sound, folder and the graph itself are refused", titles() == S["t0"], find("ngNote").property("text"))
    m = QMimeData(); m.setData("ProjectPanelDragMimeTypeKey", QByteArray(base64.b64encode(struct.pack(">iQ", 1, 0x1234)))); drop(m, 0.2)
    check("an unknown address is refused", titles() == S["t0"], find("ngNote").property("text"))


def drop_files():
    n = len(proj.getAllProjectItems()); S["t0"] = titles()
    m = QMimeData(); m.setUrls([QUrl.fromLocalFile(ASSETS + f) for f in ("Forest.jpg", "Car_Chase.mp4", "20_people.csv")]); drop(m, 0.8, 0.6)
    new = [t for t in titles() if titles().count(t) > S["t0"].count(t)]
    check("files: the picture and the known film", "Forest.jpg" in new and "Film" in titles(), (new, find("ngNote").property("text")))
    check("the film was not imported twice", len(proj.getAllProjectItems()) == n + 1, [i.getDisplayName() for i in proj.getAllProjectItems()])


def drop_on_wire():
    """Onto the wire from the merge to the output: one more layer of the merge."""
    v = find("ngView"); a, b = centre(find("ngBottom_Merge")), top("Graph Out"); q = v.mapFromScene((a + b) / 2)
    S["t0"] = ws()
    drop(item_mime(["Film"]), q.x() / v.width(), q.y() / v.height())
    new = [x for x in ws() if x not in S["t0"]]
    check("dropped on a wire", new == ["Film>Graph Out.1"], (new, ws()))


def make_folder():
    backend().addNode("util:folder", 900, 500, "[]")


def drop_folder():
    """A node folder out of the Project panel is a node of that folder, not a layer with its picture."""
    drop(item_mime(["Node Folder"]), 0.15, 0.4); f = [n for n in graph()["nodes"] if n["title"] == "Node Folder"]; check("a dropped node folder is a folder node", [n["kind"] for n in f] == ["folder", "folder"] and [n["links"] for n in f] == [2, 2], [(n["kind"], n["links"]) for n in f]); settle(200); capture("3b_folder")()


sequence(w, [build, 500, open_panel, 1500, to_front, 1200, create, 2500, list_icons, capture("1_window", True), add_many, 1500, list_icons2, 500,
             to_grid, 1500, grid_icons, capture("2_grid", True), back, 800, enlarge, 1000, drop_items, undo_drop, drop_bad, drop_files, drop_on_wire, 300, capture("3_drops"), make_folder, 900, drop_folder, 500, small, 2500, capture("4_window", True), summary])
