"""Node graph v3: folders fed through a helper composition ("feed") for each node that shows them."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
w = Log("ng8.txt"); S = {}
proj = Autograph.app.getActiveProject(); K.append(proj)
RED, GRN, BLU = [1.0, 0.2, 0.1, 1.0], [0.1, 0.9, 0.3, 1.0], [0.2, 0.4, 1.0, 1.0]
items = lambda: sorted(i.getDisplayName() for i in proj.getAllProjectItems())


def comp(name):
    c = proj.createComposition(None, True); K.append(c); c.setFormat(640, 360, 1.0)
    c.param("duration").setValue(4.0, INV, 0, True); c.getProjectItem().setDisplayName(name); return c


def hide(l): l.param("visible").setValue(False, INV, 0, True); return l
def circle(col, x, r=60.0):
    g = eff("Autograph.CircleGenerator"); setv(g, "color", col); setv(g, "radius", r); g.param("offset").setValue(x, INV, 0, True); return g


def folder(name):
    """Folder In > Blur > Output, each a layer, wired as nodes are."""
    f = comp(name); form = f.createAndAppendForm(-1, True); K.append(form); p = form.createAndAddParam("ImageParam", "In", True); K.append(p)
    i = hide(layer(f, "Folder In", None)); i.param("source").setDriverParam(p, -1, -1, True)
    m = hide(layer(f, "Mid", G._ref(i)))
    layer(f, "Output", G._ref(m)); return f


def instance(c, name, f, feeds):
    l = layer(c, name, None); l.param("source").setGeneratorEffect(f.getProjectItem(), 0, True)
    fc = comp("Feed " + name); fl = layer(fc, "In", G._ref(feeds[0]))
    for x in feeds[1:]: G._merge_in(fl, x)
    e = l.param("source").getGeneratorEffect(0); K.append(e); q = e.param("param0"); K.append(q)
    q.unshare(-1); q.setGeneratorEffect(fc.getProjectItem(), 0, True); return l


def build():
    S["f"] = folder("Folder"); h = S["h"] = comp("Host")
    a, b, c = (hide(layer(h, n, circle(col, x, r))) for n, col, x, r in (("A", RED, -160.0, 60.0), ("B", GRN, 160.0, 60.0), ("C", BLU, 120.0, 30.0)))
    c.param("transform").param("position").setValue(0.0, 0.0, 1, True); c.param("transform").param("position").setValue(90.0, 1.0, 1, True)
    S["i0"] = instance(h, "I0", S["f"], [a]); S["i1"] = instance(h, "I1", S["f"], [b, c]); w("built")


def view(): w("viewing"); show(S["h"], 1.0)
def cap(n):
    def f(): w(n, shot(os.path.join(OUT, "ng8_%s.png" % n)))
    return f


def inner():
    m = next(l for l in S["f"].getLayers() if l.getDisplayName() == "Mid"); K.append(m)
    b = eff("Autograph.BlurModifier"); m.param("source").getModifiersList(0).addModifier(b, True)
    for i in (0, 1): b.param("size").setValue(50.0, INV, i, True)


def nested():
    """Outer holds one instance of Folder behind its own input; Host shows Outer twice."""
    o = S["o"] = comp("Outer"); form = o.createAndAppendForm(-1, True); K.append(form); p = form.createAndAddParam("ImageParam", "In", True); K.append(p)
    i = hide(layer(o, "Folder In", None)); i.param("source").setDriverParam(p, -1, -1, True)
    n = hide(instance(o, "Inner", S["f"], [i])); layer(o, "Output", G._ref(n))
    h = S["h"]
    for k in ("i0", "i1"):
        old = S[k].param("source").getGeneratorEffect(0); K.append(old); feed = old.param("param0").getGeneratorEffect(0).getProjectItem(); K.append(feed)
        S[k].param("source").setGeneratorEffect(o.getProjectItem(), 0, True)
        e = S[k].param("source").getGeneratorEffect(0); K.append(e); q = e.param("param0"); K.append(q); q.unshare(-1); q.setGeneratorEffect(feed, 0, True)
    w("nested")


def undo():
    n = items(); proj.beginUndoMacro("x")
    f = folder("U"); instance(S["h"], "IU", f, [S["h"].getLayers()[0]]); proj.endUndoMacro(); w("made", len(items()) - len(n)); proj.undo(); w("left after undo", [x for x in items() if x not in n]); proj.redo(); w("redo", [x for x in items() if x not in n]); proj.undo()


def copy():
    tl = proj.getLastFocusedTimelinePanel(); K.append(tl); tl.activeComposition = S["h"]
    cb = tl.getClipboard([tl.getRow(S["i0"])], []); K.append(cb); tl.setSelectedRows([]); tl.applyClipboardToSelection(cb)
    for l in S["h"].getLayers():
        e = l.param("source").getGeneratorEffect(0); K.extend([l, e])
        if e.getClassID() == "Autograph.Composition":
            q = e.param("param0"); K.append(q); g = q.getGeneratorEffect(0); w("  ", l.getDisplayName(), l.getUniqueName(), "shows", e.getProjectItem().getDisplayName(), "fed by", g and g.getProjectItem() and g.getProjectItem().getDisplayName(), "shared", len(q.getSharedParams(0)))


def save():
    f = os.path.join(OUT, "ng8.agp"); proj.save(f, True); w("saved"); S.clear(); G.release(); proj.close(False); w("closed"); proj.open(f); w("opened")


def again():
    for it, c in G.compositions(proj):
        K.extend([it, c])
        if it.getDisplayName() == "Host": S["h"] = c
    view()


sequence(w, [build, 500, view, 2000, cap("1_two"), inner, 2000, cap("2_inner"), nested, 2500, cap("3_nested"), undo, 500, copy, 500, view, 1500, cap("4_copied"), save, 3000, again, 2500, cap("5_reopened")])
