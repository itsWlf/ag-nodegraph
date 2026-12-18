"""Node graph: how long one mouse move of a drag takes until the window has drawn it, what the
press and the drop cost, pan and zoom; and whether the popups close on a click outside.
Needs the installed plug-in (-Install node_graph). Borrows the helpers of test_ng_panel.py."""
import os, time
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
src = open(os.path.join(HERE, "test_ng_panel.py"), encoding="utf8").read().split("\nsequence(w")[0]
exec(compile(src.replace('"test_ng_panel.txt"', '"ng_drag.txt"').replace('"ng_panel")', '"ng_drag")'), "helpers", "exec"))
from PySide6.QtGui import QWheelEvent
from PySide6.QtCore import QPoint
FR = {"n": 0}


def on_frame():
    FR["n"] += 1


def build_big():
    build()
    c = S["src"]
    for i in range(8):
        d = layer(c, "L%d" % i, eff("Autograph.CircleGenerator"))
        d.param("transform").param("position").setValue(-300.0 + 80 * i, INV, 0, True)
        for cid in ("Autograph.BlurModifier", "Autograph.HueShiftModifier", "Autograph.SaturationModifier"):
            d.param("source").getModifiersList(0).addModifier(eff(cid), True)


def create():
    win = find("nodeGraphRoot").window(); S["win"] = win; K.append(win)
    win.frameSwapped.connect(on_frame, Qt.QueuedConnection)
    backend().create(S["src"].getProjectItem().getUniqueName())
    w("   nodes", len(graph().get("nodes", [])), "window", win.width(), win.height(), "dpr", win.devicePixelRatio())


def settle():
    """Until a frame that was asked for now is on the screen; milliseconds."""
    t, n = time.perf_counter(), FR["n"]
    S["win"].requestUpdate()
    while FR["n"] == n and time.perf_counter() - t < 2:
        QCoreApplication.processEvents()
    return (time.perf_counter() - t) * 1000


def stats(label, xs):
    xs = sorted(xs)
    w("   %-28s median %.1f ms, 90%% %.1f, worst %.1f" % (label, xs[len(xs) // 2], xs[int(len(xs) * .9)], xs[-1]))
    S[label] = xs[len(xs) // 2]


def timed(fn):
    t = time.perf_counter(); fn(); a = (time.perf_counter() - t) * 1000
    return a, a + settle()


def idle():
    stats("a frame with nothing to do", [settle() for _ in range(30)])


def dragging():
    win, n = S["win"], find("ngNode_Logo"); a = n.mapToScene(QPointF(n.width() * 0.75, 14))
    w("   press   %.1f ms, drawn after %.1f" % timed(lambda: mouse(win, QEvent.MouseButtonPress, a)))
    ev, fr = [], []
    for i in range(60):
        p = a + QPointF(2.0 * i + 5, 1.0 * i)
        x, y = timed(lambda: mouse(win, QEvent.MouseMove, p, Qt.NoButton)); ev.append(x); fr.append(y)
    w("   release %.1f ms, drawn after %.1f" % timed(lambda: mouse(win, QEvent.MouseButtonRelease, p, Qt.LeftButton, Qt.NoButton)))
    stats("move: handling the event", ev); stats("move: until it is drawn", fr)


def clicking():
    """What a click costs: the first one opens the graph in the Timeline."""
    b = backend(); comp = b._graph_now().comp; tl = proj.getLastFocusedTimelinePanel(); K.extend([comp, tl])
    w("   timeline in the graph already", tl.activeComposition == comp)
    for name in ("L3", "Sun", "Logo", "Merge"):
        n = find("ngNode_" + name); p = n.mapToScene(QPointF(n.width() * 0.75, 14))
        w("   click %-8s %.1f ms, drawn after %.1f" % ((name,) + timed(lambda: click(p))), "")
        t = time.perf_counter()
        while time.perf_counter() - t < 0.3: QCoreApplication.processEvents()
        w("      the Inspector after %.0f ms" % ((time.perf_counter() - t) * 1000), [r.model[0].getDisplayName() for r in tl.getSelectedRows()])
    t = time.perf_counter(); b.refresh(); w("   refresh %.1f ms" % ((time.perf_counter() - t) * 1000))
    t = time.perf_counter(); b._graph_now().move({}); w("   storing a move %.1f ms" % ((time.perf_counter() - t) * 1000))


def ticking():
    """What init.py's timer costs: every second, and every fifth time with the search."""
    u = next(c for c in Autograph.CustomPanel.__subclasses__() if c.__name__ == "NodeGraphPanel").createMainItem.__globals__
    for label, n in (("tick with the search", 0), ("plain tick", 1)):
        xs = []
        for _ in range(5):
            u["_ui"]["ticks"] = n; t = time.perf_counter(); u["_tick"](); xs.append((time.perf_counter() - t) * 1000)
        stats(label, xs)


def panning():
    win, v = S["win"], find("ngView"); a = v.mapToScene(QPointF(8, 8)); fr = []
    mouse(win, QEvent.MouseButtonPress, a, Qt.MiddleButton, Qt.MiddleButton)
    for i in range(40):
        p = a + QPointF(i, i)
        fr.append(timed(lambda: mouse(win, QEvent.MouseMove, p, Qt.NoButton, Qt.MiddleButton))[1])
    mouse(win, QEvent.MouseButtonRelease, p, Qt.MiddleButton, Qt.NoButton)
    stats("pan: until it is drawn", fr); fr = []
    for i in range(20):
        e = QWheelEvent(a, QPointF(win.mapToGlobal(a.toPoint())), QPoint(), QPoint(0, 60 if i < 10 else -60), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        fr.append(timed(lambda: QCoreApplication.sendEvent(win, e))[1])
    stats("zoom: until it is drawn", fr)


def visible_list():
    return [i for i in items() if i.objectName() == "ngSearch" and i.isVisible()]


def open_graphs(): QMetaObject.invokeMethod(find("ngGraphs"), "click")
def opened(): check("popup open", len(visible_list()) == 1, len(visible_list()))
def click_board(): v = find("ngView"); click(v.mapToScene(QPointF(v.width() - 30, v.height() - 30)))
def click_other():
    """Outside the panel: the middle of the menu bar's empty part."""
    win = S["win"]; p = QPointF(win.width() * 0.5, 12)
    mouse(win, QEvent.MouseButtonPress, p); mouse(win, QEvent.MouseButtonRelease, p, Qt.LeftButton, Qt.NoButton)
def closed(): check("popup closed by the click", not visible_list())
def open_picker(): backend().askForComposition()
def leave_picker():
    win = next(x for x in QGuiApplication.topLevelWindows() if x.objectName() == "ngPicker"); S["p"] = win; K.append(win)
    w("   picker visible", win.isVisible(), "active", win.isActive())
    S["win"].requestActivate()
def picker_gone(): check("picker closed when the main window is clicked", not S["p"].isVisible(), "active: %s" % S["p"].isActive())


sequence(w, [build_big, 500, open_panel, 1500, to_front, 1200, enlarge, 1000, create, 2500, capture("a"), idle, dragging, 500, panning, 500, ticking, clicking, 500, capture("b"),
             open_graphs, 500, opened, click_board, 500, closed, small, 800, open_graphs, 500, opened, click_other, 500, closed,
             open_picker, 1000, leave_picker, 1000, picker_gone, summary])
