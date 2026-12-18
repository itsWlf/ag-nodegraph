"""Node graph: can a project item get another icon? The panel's model (setData), the delegates'
binding, and what Autograph's composition icon looks like."""
import os, sys
sys.path.insert(0, os.path.dirname(os.environ["AG_PROBE_OUT"]))
from ng_common import *
from PySide6.QtCore import QAbstractItemModel, QFile, QIODevice, QModelIndex, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem
w = Log("ng_icon.txt")
proj = Autograph.app.getActiveProject(); K.append(proj)


def items(root=None):
    out, stack = [], [root] if root else [x.property("contentItem") for x in QGuiApplication.topLevelWindows() if x.property("contentItem")]
    while stack:
        it = stack.pop(); K.append(it); out.append(it); stack.extend(it.childItems())
    return out


def build():
    for n in ("One", "Two"):
        c = proj.createComposition(None, True); K.append(c); c.getProjectItem().setDisplayName(n)
    for n in ("Composition", "Layer"):
        f = QFile(":/com/leftangle/AppLib/Icons/Medias_Types/%s.svg" % n); f.open(QIODevice.ReadOnly); w(n, bytes(f.readAll()).decode()); f.close()


def model():
    for c in [i for i in items() if i.metaObject().className().startswith("ProjectPanelContent")]:
        m = c.property("projectItemTreeModel"); K.append(m)
        roles = {bytes(v).decode(): k for k, v in m.roleNames().items()}
        ix = m.index(0, 0, QModelIndex()); r = roles["thumbnailSource"]
        w("content visible", c.isVisible(), "roles", roles)
        w("icon", m.data(ix, r), "setData", safe(lambda: m.setData(ix, QUrl("file:///x.svg"), r)), "then", m.data(ix, r))
        for i in items(c):
            cn = i.metaObject().className()
            if any(t in cn for t in ("TreeView", "TableView", "GridView", "ProjectPanelTree", "GridCell", "IconLabel")):
                p = i.parentItem()
                w("  ", cn, i.objectName(), "visible", i.isVisible(), "parent", p.metaObject().className() if p else None, "children", len(i.childItems()))


sequence(w, [build, 1500, model])
