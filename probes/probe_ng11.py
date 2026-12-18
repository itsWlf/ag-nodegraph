"""Can layers be moved from one composition into another inside one undo step, with the links between
them? And what does a copy of a modifier (ng_wires.copy_of) keep?"""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
import ng_nodes as N
import ng_folder as F
import ng_convert as C
import ng_wires as W
w = Log("probe_ng11.txt")
OUTD = os.path.join(OUT, "ng11"); shutil.rmtree(OUTD, ignore_errors=True); os.makedirs(OUTD)
proj = Autograph.app.getActiveProject(); K.append(proj)
S = {}


def keep_(x): K.append(x); return x


def build():
    c = proj.createComposition(None, True); K.append(c); c.setFormat(640, 360, 1.0); c.param("duration").setValue(4.0, INV, 0, True)
    g, _h, _n = C.create_empty(proj, c); K.append(g); S["g"] = g; Q = lambda: N.Graph(g)
    out = Q().out()
    a, b, p, q = (Q().add_source("Autograph.%sGenerator" % k, 0, 0) for k in ("Gradient", "Circle", "Polygon", "Circle"))
    Q().layer(b).param("transform").param("position").setValue(-100.0, 0.0, 0, True); Q().layer(b).param("transform").param("position").setValue(100.0, 2.0, 0, True)
    f = Q().add_modifier_node("Autograph.BlurModifier", 0, 100, b); setv(Q().own(f), "size", [30.0, 30.0])
    m = Q().add_utility(N.MERGED, 0, 200); Q().connect([a, f], [m], "0")
    Q().connect([p], [m], "data")                                   # a mask
    t = Q().add_utility(N.TRANSFORM, 0, 0); Q().connect([t], [b], "data")
    Q().layer(t).param("transform").param("position").setValue(40.0, INV, 1, True)
    s = Q().add_modifier_node("Autograph.InvertEffect", 0, 0); Q().connect([s], [a], "data")
    Q().connect([m], [out], "0")
    S.update(a=a, b=b, p=p, f=f, m=m, t=t, s=s, out=out, q=q)
    S["in"] = F.make(g); K.append(S["in"])
    show(g, 0.5)


def state(tag):
    g, c = S["g"], S["in"]
    w(tag, "outer", [l.getUniqueName() for l in g.getLayers()])
    w(tag, "inner", [l.getUniqueName() for l in c.getLayers()])
    for k in "abpfmts":
        l = g.getLayerByUniqueName(S[k]) or c.getLayerByUniqueName(S[k])
        K.append(l)
        if l is None:
            w("   ", k, "nowhere"); continue
        q = W.Parts(l.param("source"), k not in "abp"); name = lambda x: x.getUniqueName() if x is not None else None
        drv = [safe(lambda: m.param("parent").getDriverParam(0)[0].getParentEffect().getUniqueName()) for m in W.mods_of(l.param("transform")).getModifiers()]
        w("   ", k, S[k], "direct", q.direct, name(q.first), "stack", [name(x[2]) for x in q.stack], "mask", q.mask and name(q.mask[2]), "parent", drv, "mods", [m.getUniqueName() for _i, m in q.mods])
    own = W.Parts((g.getLayerByUniqueName(S["s"]) or c.getLayerByUniqueName(S["s"])).param("source")).mods[0][1]
    la = (g.getLayerByUniqueName(S["a"]) or c.getLayerByUniqueName(S["a"])); sh = W.Parts(la.param("source"), False).mods
    w("    shared", [W.shares(m, own) for _i, m in sh])


def pic(n):
    def f(): w("shot", n, shot(os.path.join(OUTD, n + ".png")))
    f.__name__ = "shot " + n; return f


def move():
    g, c = S["g"], S["in"]; state("before")
    S["moved"] = [keep_(g.getLayerByUniqueName(S[k])) for k in "abpfmts"]
    proj.beginUndoMacro("Move")
    try:
        for l in S["moved"]: g.removeLayer(l, True)
        w("   names while loose", [l.getUniqueName() for l in S["moved"]])
        for l in S["moved"]: c.addLayer(l, True)
    finally:
        proj.endUndoMacro()
    state("moved")


def wire():
    """Inside: the merge on the Folder Out; outside: the composition on the Graph Out."""
    g, c = S["g"], S["in"]
    outl = next(l for l in c.getLayers() if l.getDisplayName() == "Folder Out"); K.append(outl)
    m = c.getLayerByUniqueName(S["m"]) or g.getLayerByUniqueName(S["m"]); K.append(m)
    proj.beginUndoMacro("Wire")
    outl.param("source").setGeneratorEffect(W.ref(m), 0, True)
    o = g.getLayerByUniqueName(S["out"]); K.append(o); o.param("source").setGeneratorEffect(c.getProjectItem(), 0, True)
    proj.endUndoMacro()


def undo2(): proj.undo(); proj.undo(); state("undone")
def redo2(): proj.redo(); proj.redo(); state("redone")


def cmp():
    for a, b in (("p0", "p1"), ("p0", "p2"), ("p0", "p3")):
        w(a, b, diff(os.path.join(OUTD, a + ".png"), os.path.join(OUTD, b + ".png")))


def copies():
    g = S["g"]; Q = lambda: N.Graph(g); a = Q().add_source("Autograph.CircleGenerator", 0, 0); b = Q().add_source("Autograph.NoiseGenerator", 0, 0)
    for cid in ("DisplaceModifier", "BlurModifier", "ColorCurvesModifier", "Transform2DModifier", "DropShadowModifier"):
        n = len(Q().user_mods(a))
        try: Q().add_modifier([a], "Autograph." + cid)
        except Exception as e: w("no", cid, e); continue
        if len(Q().user_mods(a)) == n: w("no", cid)
    for _i, m in Q().user_mods(a):
        K.append(m); cls = m.getClassID(); ins = W.image_inputs(m); w(cls, ins)
        vals = []
        for p in m.getParams():
            K.append(p)
            if type(p).__name__ == "NumericParam" or (hasattr(p, "getValues") and isinstance((safe(lambda: p.getValues(0.0)) or [""])[0], float)):
                safe(lambda: p.setValue(0.25, 0.0, 0, True)); safe(lambda: p.setValue(0.75, 2.0, 0, True)); vals.append(p.getUniqueName())
        if ins[1]: m.param(ins[1][0]).setGeneratorEffect(W.ref(Q().layer(b)), 0, True)
        if ins[0]: m.param("mask").setGeneratorEffect(G.make_effect("Autograph.CircleGenerator"), 0, True)
        x = eff("Autograph.MathOpModifier")
        if vals: safe(lambda: m.param(vals[0]).getModifiersList(0).addModifier(x, True))
        c = W.copy_of(m); K.append(c)
        for n in vals: w("   ", n, "keys", m.param(n).getCurve(0).getKeyFrameCount(), c.param(n).getCurve(0).getKeyFrameCount(), "at 1", m.param(n).getValues(1.0), c.param(n).getValues(1.0), "mods", m.param(n).getModifiersList(0).getNumModifiers(), c.param(n).getModifiersList(0).getNumModifiers())
        for n in ins[1]: w("    image", n, W.linked(m.param(n)), W.linked(c.param(n)), m.param(n).getGeneratorEffect(0) is c.param(n).getGeneratorEffect(0))
        if ins[0]: w("    mask", m.param("mask").getGeneratorEffect(0), c.param("mask").getGeneratorEffect(0))
        w("    still shared", W.shares(m, c), "name", m.getDisplayName(), c.getDisplayName())
    # the Timeline's own copy of a modifier
    tl = proj.getLastFocusedTimelinePanel(); K.append(tl); ms = [m for _i, m in Q().user_mods(a)][:2]; K.extend(ms)
    cb = tl.getClipboard([tl.getRow(m) for m in ms], []); K.append(cb); t = cb.getText(); w("clipboard", len(t), t[:600])
    tl.setSelectedRows([tl.getRow(Q().layer(b))]); w("stack before", [m.getDisplayName() for _i, m in Q().user_mods(b)]); tl.applyClipboardToSelection(Autograph.TimelineClipboard(t)); w("after", [m.getDisplayName() for _i, m in Q().user_mods(b)])
    proj.undo(); w("one undo", [m.getDisplayName() for _i, m in Q().user_mods(b)])


sequence(w, [build, 1500, pic("p0"), move, 600, wire, 1500, pic("p1"), undo2, 1500, pic("p2"), redo2, 1500, pic("p3"), cmp, copies])
