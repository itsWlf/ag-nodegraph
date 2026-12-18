"""Sharing: what takes it apart, what an undo brings back, and whether a layer's transform and a modifier's
mask can be copied by sharing and unsharing. Also: deleting a node whose modifier is shared, and undoing that."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
import ng_nodes as N
import ng_convert as C
import ng_wires as W
w = Log("probe_ng12.txt")
proj = Autograph.app.getActiveProject(); K.append(proj)
S = {}


def build():
    c = proj.createComposition(None, True); K.append(c); c.setFormat(640, 360, 1.0); c.param("duration").setValue(4.0, INV, 0, True)
    g, _h, _n = C.create_empty(proj, c); K.append(g); S["g"] = g; Q = lambda: N.Graph(g)
    S["a"], S["b"] = (Q().add_source("Autograph.%sGenerator" % k, 0, 0) for k in ("Circle", "Polygon"))
    S["s"] = Q().add_modifier_node("Autograph.BlurModifier", 0, 0); Q().connect([S["s"]], [S["a"]], "data")
    show(g, 0.5)


def parts(u): q = N.Graph(S["g"]).parts(u); K.append(q); return q


def modifier_moves():
    own = parts(S["s"]).mods[0][1]; m = parts(S["a"]).mods[0][1]; K.extend([own, m]); w("shared", W.shares(m, own))
    proj.beginUndoMacro("x"); parts(S["a"]).list.removeModifier(m, True); w("taken off", W.shares(m, own)); parts(S["b"]).list.addModifier(m, True); w("on the other", W.shares(m, own)); proj.endUndoMacro()
    proj.undo(); w("undone", W.shares(m, own), [x[1] is m for x in parts(S["a"]).mods])


def node_deleted():
    g = S["g"]; own = parts(S["s"]).mods[0][1]; m = parts(S["a"]).mods[0][1]; K.extend([own, m])
    N.Graph(g).remove([S["s"]]); w("deleted", len(parts(S["a"]).mods)); proj.undo()
    q = N.Graph(g); w("undone: shared", W.shares(m, own), q.shared(S["a"]), "same objects", q.own(S["s"]) is own, q.user_mods(S["a"])[0][1] is m)
    W.share(own, m, False); w("again", W.shares(m, own)); setv(own, "size", [11.0, 12.0]); w("values", m.param("size").getValues(0.0))
    proj.undo(); proj.undo(); w("two more undone", m.param("size").getValues(0.0), W.shares(m, own), len(parts(S["a"]).mods)); proj.undo(); w("the sharing undone", len(parts(S["a"]).mods), W.shares(m, own))
    for _ in range(4): proj.redo()
    w("all redone", len(parts(S["a"]).mods), W.shares(m, own), m.param("size").getValues(0.0), own.param("size").getValues(0.0))


def transforms():
    g = S["g"]; Q = lambda: N.Graph(g); t = Q().add_utility(N.TRANSFORM, 0, 0); t2 = Q().add_utility(N.TRANSFORM, 0, 0); Q().connect([t2], [t], "data")
    a = Q().layer(t).param("transform"); K.append(a)
    for n, v in (("position", 30.0), ("rotation", 20.0), ("amount", 0.5)):
        p = a.param(n); K.append(p); p.setValue(v, 0.0, 0, True); p.setValue(v * 2, 2.0, 0, True)
    l = W.new_layer(g, "Copy"); b = l.param("transform"); K.append(b)
    w("params", [(p.getUniqueName(), type(p).__name__) for p in a.getParams()])
    w("whole", safe(lambda: b.shareParamWith(a, -1, -1, False)), safe(lambda: b.unshare(-1)))
    rep(a, b)
    l = W.new_layer(g, "Copy2"); b = l.param("transform"); K.append(b)
    for p in a.getParams():
        q = b.param(p.getUniqueName()); K.extend([p, q]); w("   ", p.getUniqueName(), safe(lambda: q.shareParamWith(p, -1, -1, False)), safe(lambda: q.unshare(-1)))
    rep(a, b)


def rep(a, b):
    for n in ("position", "rotation", "amount"): w("   ", n, a.param(n).getValues(1.0), b.param(n).getValues(1.0), "keys", a.param(n).getCurve(0).getKeyFrameCount(), b.param(n).getCurve(0).getKeyFrameCount(), "shared", len(b.param(n).getSharedParams() or []))
    w("    modifiers", [m.getClassID() for m in a.getModifiersList(0).getModifiers()], [m.getClassID() for m in b.getModifiersList(0).getModifiers()])
    a.param("rotation").setValue(99.0, 1.0, 0, True); w("    apart", a.param("rotation").getValues(1.0), b.param("rotation").getValues(1.0)); proj.undo()


def masks():
    m = G.make_effect("Autograph.BlurModifier"); n = G.make_effect("Autograph.BlurModifier"); g = G.make_effect("Autograph.CircleGenerator"); setv(g, "radius", 77.0)
    N.Graph(S["g"]).put_modifier(S["b"], m); m.param("mask").setGeneratorEffect(g, 0, True)
    p, q = m.param("mask"), n.param("mask"); K.extend([p, q]); w("mask", safe(lambda: q.shareParamWith(p, -1, -1, False)), safe(lambda: q.unshare(-1)))
    x = q.getGeneratorEffect(0); K.append(x); w("   ", x, x is g, x and x.param("radius").getValues(0.0), p.getGeneratorEffect(0) is g)


sequence(w, [build, 500, modifier_moves, node_deleted, transforms, masks])
