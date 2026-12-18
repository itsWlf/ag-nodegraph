"""Node graph: does a node that is switched off let the picture through; a 3D layer in the source;
the picture after save and reopen, seen through the host layer."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
w = Log("ng4.txt"); S = {}
proj = Autograph.app.getActiveProject(); K.append(proj)
P = lambda n: os.path.join(OUT, "ng4_%s.png" % n)


def build():
    c = proj.createComposition(None, True); K.append(c); S["c"] = c
    c.setFormat(640, 360, 1.0); c.param("duration").setValue(4.0, INV, 0, True); c.getProjectItem().setDisplayName("V")
    layer(c, "BG", eff("Autograph.GradientGenerator"))
    d = layer(c, "D", eff("Autograph.PolygonGenerator")); m = eff("Autograph.InvertEffect"); d.param("source").getModifiersList(0).addModifier(m, True)
    t = layer(c, "Tilted", eff("Autograph.CircleGenerator")); setv(t, "enable3D", True)
    h = proj.createComposition(None, True); K.append(h); S["h"] = h; h.getProjectItem().setDisplayName("Host")
    h.setFormat(640, 360, 1.0); h.param("duration").setValue(4.0, INV, 0, True)
    g, host, notes = G.create(proj, c.getProjectItem(), h); K.append(g); S["g"] = g
    w("notes", notes, [n["title"] for n in G.read(g)["nodes"]])


def see(): show(S["h"], 1.0)
def cap(n):
    def f(): w(n, shot(P(n)))
    return f
def off(): G.toggle(S["g"], next(n["id"] for n in G.read(S["g"])["nodes"] if n["title"] == "Invert"))
def cmp(): w("node off changes the picture by", diff(P("on"), P("off")), "; on again", diff(P("on"), P("on2")))
def save():
    f = os.path.join(OUT, "ng4.agp"); proj.save(f, True); G.release(); S.clear(); proj.close(False); proj.open(f)
def again():
    for i, e in G.compositions(proj):
        K.extend([i, e])
        if i.getDisplayName() == "Host": S["h"] = e
    show(S["h"], 1.0)
def cmp2(): w("after reopen differs by", diff(P("on"), P("re")))


sequence(w, [build, 500, see, 1200, cap("on"), off, 1200, cap("off"), off, 1200, cap("on2"), cmp, save, 3000, again, 1500, cap("re"), cmp2])
