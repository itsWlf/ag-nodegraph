"""Node graph v3: folders (one composition, different pictures fed in per layer that shows it),
modifiers shared between layers, a layer's clipboard into another composition, system modifiers."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
w = Log("ng5.txt"); S = {}
proj = Autograph.app.getActiveProject(); K.append(proj)
P = lambda n: os.path.join(OUT, "ng5_%s.png" % n)
RED, GRN = [1.0, 0.2, 0.1, 1.0], [0.1, 0.9, 0.3, 1.0]


def comp(name):
    c = proj.createComposition(None, True); K.append(c); c.setFormat(640, 360, 1.0)
    c.param("duration").setValue(4.0, INV, 0, True); c.getProjectItem().setDisplayName(name); return c


def build():
    f = S["f"] = comp("Folder")
    form = f.createAndAppendForm(-1, True); K.append(form); form.setDisplayName("Inputs")
    p = S["in"] = form.createAndAddParam("ImageParam", "In", True); K.append(p)
    w("image param", type(p).__name__, p.getUniqueName(), p.dataType, "project item effect same?", f.getProjectItem().getMainEffectInstance().param(p.getUniqueName()) is not None)
    l = S["fin"] = layer(f, "Folder In", None)
    w("drive source by param:", safe(lambda: l.param("source").setDriverParam(p, -1, -1, True)))
    w("driver now", safe(lambda: l.param("source").getDriverParam(0)[0].getUniqueName()), "gen", safe(lambda: l.param("source").getGeneratorEffect(0)))
    b = eff("Autograph.BlurModifier"); l.param("source").getModifiersList(0).addModifier(b, True)
    for i in (0, 1): b.param("size").setValue(40.0, INV, i, True)
    S["blur"] = b


def use():
    h = S["h"] = comp("Host")
    for i, (col, x) in enumerate(((RED, -150.0), (GRN, 150.0))):
        g = eff("Autograph.CircleGenerator"); setv(g, "color", col); setv(g, "radius", 70.0)
        src = layer(h, "Src%d" % i, g); src.param("transform").param("position").setValue(x, INV, 0, True); src.param("visible").setValue(False, INV, 0, True)
        l = layer(h, "Inst%d" % i, None); K.append(l)
        l.param("source").setGeneratorEffect(S["f"].getProjectItem(), 0, True)
        e = l.param("source").getGeneratorEffect(0); K.append(e)
        q = e.param(S["in"].getUniqueName()); K.append(q)
        w("instance", i, e.getClassID(), type(e).__name__, "has the param:", q is not None, "same effect as the main one:", e is S["f"], [x2.getUniqueName() for x2 in e.getForms()])
        if q is not None:
            w("  set:", safe(lambda: q.setGeneratorEffect(G._ref(src), 0, True)), "reads back", safe(lambda: q.getGeneratorEffect(0).param("layer").getLinkedLayer().getDisplayName()))
            w("  main one untouched:", safe(lambda: S["in"].getGeneratorEffect(0)))
        S["i%d" % i] = l


def view(c, t=1.0):
    def f(): show(S[c], t)
    f.__name__ = "view " + c; return f
def cap(n):
    def f(): w(n, shot(P(n)))
    f.__name__ = "cap " + n; return f


def edit_inside():
    S["blur"].param("size").setValue(0.0, INV, 0, True)


def share():
    h = S["s"] = comp("Share")
    g = eff("Autograph.GradientGenerator"); a = layer(h, "A", g); b = layer(h, "B", eff("Autograph.GridGenerator"))
    m = eff("Autograph.BlurModifier"); a.param("source").getModifiersList(0).addModifier(m, True)
    n = eff("Autograph.BlurModifier"); b.param("source").getModifiersList(0).addModifier(n, True)
    S["m"], S["n"] = m, n
    p, q = m.param("size"), n.param("size"); K.extend([p, q])
    p.setValue(7.0, INV, 0, True)
    w("share:", safe(lambda: q.shareParamWith(p, -1, -1, True)), "q now", q.getValues(0), "shared with", safe(lambda: [(x.getParentEffect().getUniqueName(), d) for x, d in q.getSharedParams(0)]))
    p.setValue(11.0, INV, 0, True); w("after a change of the first", q.getValues(0))
    q.setValue(13.0, INV, 0, True); w("after a change of the second, the first is", p.getValues(0))
    p.setValue(1.0, 0.0, 0, True); p.setValue(50.0, 2.0, 0, True); w("keyframes on the first, the second at 1 s", safe(lambda: q.getValues(1.0)))
    r1, r2 = m.param("filter"), n.param("filter"); K.extend([r1, r2])
    w("choice:", safe(lambda: r2.shareParamWith(r1, -1, -1, True)), safe(lambda: r1.setValue("Box", INV, 0, True)), r2.getValues(0))
    r1, r2 = m.param("enabled"), n.param("enabled"); K.extend([r1, r2])
    w("bool:", safe(lambda: r2.shareParamWith(r1, -1, -1, True)), safe(lambda: r1.setValue(False, INV, 0, True)), r2.getValues(0))
    r1, r2 = m.param("mask"), n.param("mask"); K.extend([r1, r2])
    w("image:", safe(lambda: r2.shareParamWith(r1, -1, -1, True)), safe(lambda: r1.setGeneratorEffect(eff("Autograph.CircleGenerator"), 0, True)), safe(lambda: r2.getGeneratorEffect(0).getClassID()))
    w("unshare:", safe(lambda: q.unshare(-1)), safe(lambda: q.getSharedParams(0)))
    fx = [c for c in ("Autograph.GradientColorizeModifier", "Autograph.ColorLookupModifier", "Autograph.GlslChannelMathModifier", "Autograph.ShadertoyModifier", "Autograph.HSVToolModifier", "Autograph.WarpModifier")]
    for c in fx:
        x, y = eff(c), eff(c)
        a.param("source").getModifiersList(0).addModifier(x, True); b.param("source").getModifiersList(0).addModifier(y, True)
        bad = []
        for u in x.getParams():
            K.append(u); v = y.param(u.getUniqueName()); K.append(v)
            r = safe(lambda: v.shareParamWith(u, -1, -1, True))
            if r is not None: bad.append((u.getUniqueName(), type(u).__name__, str(r)[:80]))
        w("  ", c, "not shareable:", bad)


def names():
    a = S["s"].getLayers()[0]; K.append(a)
    m = eff("Autograph.MergeModifier"); m.setUniqueName("ngMask"); a.param("source").getModifiersList(0).addModifier(m, True)
    m2 = eff("Autograph.MergeModifier"); m2.setUniqueName("ngMask"); a.param("source").getModifiersList(0).addModifier(m2, True)
    w("unique names in the list", [x.getUniqueName() for x in a.param("source").getModifiersList(0).getModifiers()])
    a.param("source").getModifiersList(0).removeModifier(m2, True)
    m.param("foreground").setGeneratorEffect(G._nothing(), 0, True); setv(m, "mode", "DestinationIn")


def clip():
    """Both layers of "Host" into "Share"."""
    tl = proj.getLastFocusedTimelinePanel(); K.append(tl)
    h = S["h"]; tl.activeComposition = h
    ls = [l for l in h.getLayers() if l.getDisplayName() in ("Src0", "Inst0")]; K.extend(ls)
    cb = tl.getClipboard([tl.getRow(l) for l in ls], []); K.append(cb); S["cbtext"] = cb.getText(); w("clipboard text", len(S["cbtext"]), S["cbtext"][:150].replace("\n", " "))
    before = len(h.getLayers())
    tl.setSelectedRows([]); tl.applyClipboardToSelection(cb)
    new = [l for l in h.getLayers()]; K.extend(new)
    w("same comp:", before, "->", [(l.getDisplayName(), l.getUniqueName()) for l in new])
    for l in new:
        if l.getDisplayName().startswith("Inst0"):
            e = l.param("source").getGeneratorEffect(0); K.append(e); q = e.param(S["in"].getUniqueName())
            w("   ", l.getUniqueName(), "shows", e.getProjectItem() and e.getProjectItem().getDisplayName(), "input linked to", safe(lambda: q.getGeneratorEffect(0).param("layer").getLinkedLayer().getUniqueName()))
    t = S["s"]; tl.activeComposition = t; tl.setSelectedRows([])
    cb2 = Autograph.TimelineClipboard(S["cbtext"]); K.append(cb2); tl.applyClipboardToSelection(cb2)
    new = t.getLayers(); K.extend(new); w("other comp:", [(l.getDisplayName(), l.getUniqueName()) for l in new])
    for l in new:
        if l.getDisplayName().startswith("Inst0"):
            e = l.param("source").getGeneratorEffect(0); K.append(e); q = e.param(S["in"].getUniqueName())
            w("   shows", e.getProjectItem() and e.getProjectItem().getDisplayName(), "input linked to", safe(lambda: q.getGeneratorEffect(0).param("layer").getLinkedLayer().getUniqueName()))


def inspector():
    tl = proj.getLastFocusedTimelinePanel(); tl.activeComposition = S["s"]
    tl.setSelectedRows([tl.getRow(S["m"])]); w("selected a modifier's row:", [(type(r.model[0]).__name__, safe(lambda: r.model[0].getUniqueName()), r.model[1]) for r in tl.getSelectedRows()])


def save():
    f = os.path.join(OUT, "ng5.agp"); proj.save(f, True); S.clear(); G.release(); proj.close(False); proj.open(f)


def reread():
    for it, c in G.compositions(proj):
        K.extend([it, c]); S[{"Host": "h", "Share": "s", "Folder": "f"}[it.getDisplayName()]] = c
    a = S["s"].getLayers(); K.extend(a)
    for l in a:
        ms = l.param("source").getModifiersList(0).getModifiers(); K.extend(ms)
        w(l.getDisplayName(), [(m.getUniqueName(), m.getDisplayName()) for m in ms][:3], [len(safe(lambda: m.param("filter").getSharedParams(0)) or []) for m in ms[:1] if m.param("filter")])


def cmp(): w("inner edit changes both:", diff(P("two"), P("two_edit")), "reopened:", diff(P("two_edit"), P("re")))


sequence(w, [build, 500, use, 500, view("h"), 1200, cap("two"), edit_inside, 1200, cap("two_edit"), share, 500, names, view("s"), 1200, cap("blank"), inspector, 800, clip, 800, save, 3000, reread, view("h"), 1500, cap("re"), cmp])
