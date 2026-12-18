"""Node graph v3: which way of feeding different pictures into two layers that show the same
composition works. NG7 chooses the variant; every risky step logs first."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
V = os.environ.get("NG7", "a")
w = Log("ng7_%s.txt" % V); S = {}
proj = Autograph.app.getActiveProject(); K.append(proj)
RED, GRN = [1.0, 0.2, 0.1, 1.0], [0.1, 0.9, 0.3, 1.0]


def comp(name):
    c = proj.createComposition(None, True); K.append(c); c.setFormat(640, 360, 1.0)
    c.param("duration").setValue(4.0, INV, 0, True); c.getProjectItem().setDisplayName(name); return c


def circle(col, x):
    g = eff("Autograph.CircleGenerator"); setv(g, "color", col); setv(g, "radius", 70.0); g.param("offset").setValue(x, INV, 0, True); return g


def build():
    f = S["f"] = comp("Folder"); form = f.createAndAppendForm(-1, True); K.append(form)
    if V == "num":
        p = form.createAndAddParam("NumericParam", "Radius", True); K.append(p); p.setValue(50.0, INV, 0, True)
        g = circle(RED, 0.0); layer(f, "L", g); w("drive", safe(lambda: g.param("radius").setDriverParam(p, -1, -1, True)))
    else:
        p = form.createAndAddParam("ImageParam", "In", True); K.append(p)
        l = layer(f, "Folder In", None)
        if V == "nodrive": w("share", safe(lambda: l.param("source").shareParamWith(p, -1, -1, True)))
        elif V != "link": w("drive", safe(lambda: l.param("source").setDriverParam(p, -1, -1, True)))
        if V == "e": p.setGeneratorEffect(eff("Autograph.NoiseGenerator"), 0, True)
        if V == "link":      # a layer link of the composition instead of a picture
            q = form.createAndAddParam("LinkParam", "InLayer", True); K.append(q); S["link"] = q.getUniqueName()
            g = eff("Autograph.GetLayerImageGenerator"); setv(g, "layerSource", "LinkedLayer"); setv(g, "which", "SourceWithEffects")
            w("drive link", safe(lambda: g.param("layer").setDriverParam(q, -1, -1, True))); l.param("source").setGeneratorEffect(g, 0, True)
    S["p"] = p.getUniqueName()


def use():
    h = S["h"] = comp("Host")
    for i, (col, x) in enumerate(((RED, -150.0), (GRN, 150.0))):
        src = layer(h, "Src%d" % i, circle(col, x)); src.param("visible").setValue(False, INV, 0, True)
        l = layer(h, "Inst%d" % i, None); l.param("source").setGeneratorEffect(S["f"].getProjectItem(), 0, True)
        e = l.param("source").getGeneratorEffect(0); K.append(e); q = e.param(S["p"]); K.append(q)
        if V == "a" or V == "e":      # a generator of its own, no Layer Image
            q.unshare(-1); q.setGeneratorEffect(circle(col, x), 0, True)
        elif V == "b":                # Layer Image
            q.unshare(-1); q.setGeneratorEffect(G._ref(src), 0, True)
        elif V == "num":
            q.unshare(-1); q.setValue(40.0 + 50 * i, INV, 0, True); l.param("transform").param("position").setValue(x, INV, 0, True)
        elif V == "link":
            q = e.param(S["link"]); K.append(q); q.unshare(-1); w("link", safe(lambda: q.setLinkedLayer(src, True)))
        elif V.startswith("h"):       # a helper layer holds the Layer Image; the instance is linked to it
            o = S["o%d" % i] = layer(h, "Feed%d" % i, G._ref(src)); o.param("visible").setValue(False, INV, 0, True)
            q.unshare(-1); w("driver", safe(lambda: q.setDriverParam(o.param("source"), -1, -1, True)))
            if V == "h2":             # two pictures merged on the helper, one animated
                b = layer(h, "Extra%d" % i, circle([0.2, 0.4, 1.0, 1.0], x)); b.param("visible").setValue(False, INV, 0, True)
                pos = b.param("transform").param("position"); K.append(pos)
                for d in (0, 1): pos.setValue(0.0, 0.0, d, True); pos.setValue(80.0 if d else 0.0, 1.0, d, True)
                G._merge_in(o, b)
        elif V == "ft":               # Layer Image without Follow Time
            q.unshare(-1); g = G._ref(src); setv(g, "followTime", False); q.setGeneratorEffect(g, 0, True)
        elif V == "src":              # only its source
            q.unshare(-1); g = G._ref(src); setv(g, "which", "Source"); q.setGeneratorEffect(g, 0, True)
        elif V == "drv":              # linked to the other layer's source itself, no Layer Image at all
            q.unshare(-1); w("driver", safe(lambda: q.setDriverParam(src.param("source"), -1, -1, True)))
        elif V == "cmp":              # a composition of its own that shows the layer of this one
            c2 = comp("Feed%d" % i); layer(c2, "F", G._ref(src)); w("feed comp made")
            q.unshare(-1); q.setGeneratorEffect(c2.getProjectItem(), 0, True)
        elif V == "sw":               # inside a Switch
            q.unshare(-1); g = eff("Autograph.SwitchGenerator"); i0 = g.param("Inputs").createAndAddParam("", True); K.append(i0)
            i0.setGeneratorEffect(G._ref(src), 0, True); q.setGeneratorEffect(g, 0, True)
        elif V == "oth":              # the pictures come from layers of a third composition
            if "t" not in S: S["t"] = comp("Third")
            s2 = layer(S["t"], "T%d" % i, circle(col, x)); q.unshare(-1); q.setGeneratorEffect(G._ref(s2), 0, True)
        elif V == "nodrive":          # Folder In shows the parameter another way: a Layer Image is not involved, the source is shared
            q.unshare(-1); q.setGeneratorEffect(G._ref(src), 0, True)
        elif V == "crop":
            q.unshare(-1); g = G._ref(src); q.setGeneratorEffect(g, 0, True); setv(l.param("source"), "cropAndRasterize", True)
    w("made")


def view(): w("viewing"); show(S["h"], 1.0)
def cap(): w("rendered", shot(os.path.join(OUT, "ng7_%s.png" % V)))


def nest():
    """The folder inside another folder, used twice there."""
    f2 = S["f2"] = comp("Outer"); form = f2.createAndAppendForm(-1, True); K.append(form); p2 = form.createAndAddParam("ImageParam", "In", True); K.append(p2)
    i2 = layer(f2, "Folder In", None); i2.param("source").setDriverParam(p2, -1, -1, True); i2.param("visible").setValue(False, INV, 0, True)
    o = layer(f2, "Feed", G._ref(i2)); o.param("visible").setValue(False, INV, 0, True)
    n = layer(f2, "Inner", None); n.param("source").setGeneratorEffect(S["f"].getProjectItem(), 0, True)
    e = n.param("source").getGeneratorEffect(0); K.append(e); q = e.param(S["p"]); K.append(q); q.unshare(-1); q.setDriverParam(o.param("source"), -1, -1, True)
    h = S["h"]
    for i in (0, 1):
        l = h.getLayerByUniqueName([x for x in h.getLayers() if x.getDisplayName() == "Inst%d" % i][0].getUniqueName()); K.append(l)
        l.param("source").setGeneratorEffect(f2.getProjectItem(), 0, True)
        e = l.param("source").getGeneratorEffect(0); K.append(e); q = e.param(p2.getUniqueName()); K.append(q); q.unshare(-1); q.setDriverParam(S["o%d" % i].param("source"), -1, -1, True)
    w("nested")


def blur_in():
    l = S["f"].getLayers()[0]; b = eff("Autograph.BlurModifier"); l.param("source").getModifiersList(0).addModifier(b, True); b.param("size").setValue(40.0, INV, 0, True); b.param("size").setValue(40.0, INV, 1, True)


def cap2(n):
    def f(): w(n, shot(os.path.join(OUT, "ng7_%s_%s.png" % (V, n))))
    return f


def save():
    f = os.path.join(OUT, "ng7.agp"); proj.save(f, True); w("saved"); S.clear(); G.release(); proj.close(False); w("closed"); proj.open(f); w("opened")


def again():
    for it, c in G.compositions(proj):
        K.extend([it, c])
        if it.getDisplayName() == "Host": S["h"] = c
    for l in S["h"].getLayers():
        e = l.param("source").getGeneratorEffect(0); K.extend([l, e])
        if e.getClassID() == "Autograph.Composition":
            q = e.param("param0"); K.append(q); w(l.getDisplayName(), "driven by", safe(lambda: q.getDriverParam(0)[0].getParentEffect().getDisplayName()), "shared", len(q.getSharedParams(0)))
    view()


sequence(w, [build, 500, use, 500, view, 2500, cap] + ([blur_in, 1500, cap2("inner_edit"), nest, 2500, cap2("nested"), save, 3000, again, 2000, cap2("reopened")] if V in ("h", "h2") else []))
