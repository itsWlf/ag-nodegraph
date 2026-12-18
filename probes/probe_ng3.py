"""Node graph: what can make a Merge follow a layer's in/out points; a layer flagged as
adjustment seen through a Layer Image; undo of a duplicated composition inside a macro."""
import os, sys
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "plugins", "node_graph")]
from ng_common import *
import ng_graph as G
w = Log("ng3.txt"); S = {}
proj = Autograph.app.getActiveProject(); K.append(proj)
T = Autograph.Application.EffectType
names = lambda: [i.getDisplayName() for i in proj.getAllProjectItems()]


def build():
    w("numeric modifiers", list(Autograph.app.getModifiersClassID(T.Numeric)))
    w("bool modifiers", list(Autograph.app.getModifiersClassID(T.Boolean)), "bool generators", list(Autograph.app.getGeneratorsClassID(T.Boolean)))
    c = proj.createComposition(None, True); K.append(c); S["c"] = c
    c.setFormat(640, 360, 1.0); c.param("duration").setValue(4.0, INV, 0, True); c.getProjectItem().setDisplayName("V")
    S["bg"] = layer(c, "BG", eff("Autograph.GradientGenerator"))
    S["d"] = layer(c, "D", eff("Autograph.PolygonGenerator"))


def build2():
    c, d = S["c"], S["d"]
    av = d.param("animatedVisibility"); K.append(av)
    av.getCurve(0).removeKeyFramesInRange(-1.0, 1000.0, True)
    av.setValue(True, 0.0, 0, True); av.setValue(False, 1.2, 0, True)
    conv = G._Converter(c)
    for i, how in enumerate(("enabled_driver", "mix_driver", "math")):
        n = conv.join("M", "SourceOver", S["bg"], d); K.append(n); m = G.modifier_of(n); K.append(m); S[how] = n
        if how == "enabled_driver":
            p = m.param("enabled"); w("canset", safe(lambda: p.setDriverParam(av, -1, -1, True)))
        elif how == "mix_driver":
            p = m.param("mix_with_source"); w(how, safe(lambda: p.setDriverParam(av, -1, -1, True)))
        else:
            p = m.param("mix_with_source")
            x = eff("Autograph.MathOpModifier"); w("math params", [(q.getUniqueName(), type(q).__name__) for q in x.getParams()])
            p.getModifiersList(0).addModifier(x, True)
            w("op", safe(lambda: setv(x, "op", "Multiply")), safe(lambda: choices(x.param("op"))))
            w("other", safe(lambda: x.param("other").setDriverParam(av, -1, -1, True)))
        K.append(p); S[how + "_p"] = p


def values():
    for how in ("enabled_driver", "mix_driver", "math"):
        p = S[how + "_p"]
        w(how, [safe(lambda: p.getValues(t)) for t in (0.4, 1.5)], "driver", safe(lambda: p.getDriverParam(0)[0].getUniqueName()))


def see(how):
    def f():
        for k in ("bg", "d", "enabled_driver", "mix_driver", "math"):
            setv(S[k], "visible", k == how)
        show(S["c"], 1.5)
    f.__name__ = "see " + how; return f


def cap(how):
    def f(): shot(os.path.join(OUT, "ng3_%s.png" % how))
    return f


def cmp():
    for h in ("enabled_driver", "mix_driver", "math"):
        w(h, "differs from BG alone by", diff(os.path.join(OUT, "ng3_bg.png"), os.path.join(OUT, "ng3_%s.png" % h)))


def undo():
    it = S["c"].getProjectItem()
    w("start", names())
    proj.beginUndoMacro("dup only"); K.extend(proj.duplicateProjectItems([it], None, True)); proj.endUndoMacro()
    w("dup", names()); proj.undo(); w("A undo: dup alone in a macro", names())
    proj.beginUndoMacro("dup+rename"); d = proj.duplicateProjectItems([it], None, True); K.extend(d); d[0].setDisplayName("R"); proj.endUndoMacro()
    proj.undo(); w("B undo: and renamed", names())
    proj.beginUndoMacro("dup+layer"); d = proj.duplicateProjectItems([it], None, True); K.extend(d)
    e = d[0].getMainEffectInstance(); K.append(e); layer(e, "X", None); proj.endUndoMacro()
    proj.undo(); w("C undo: and a layer added", names())
    proj.beginUndoMacro("dup+host"); d = proj.duplicateProjectItems([it], None, True); K.extend(d)
    l = Autograph.Layer2D(d[0]); K.append(l); S["c"].addLayer(l, True); proj.endUndoMacro()
    proj.undo(); w("D undo: and shown by a layer", names())
    proj.beginUndoMacro("dup+form"); d = proj.duplicateProjectItems([it], None, True); K.extend(d)
    e = d[0].getMainEffectInstance(); K.append(e); G.store(e, {"v": 1, "nodes": {}}); proj.endUndoMacro()
    proj.undo(); w("E undo: and data stored", names())
    g, _, _ = G.create(proj, it, None); K.append(g); w("create", names())
    proj.undo(); w("F undo: create()", names())
    S["n"] = 0


def undo_later():
    w("a moment later", names())
    proj.undo(); w("one more undo", names())


sequence(w, [build, 500, build2, 500, values, see("bg"), 1000, cap("bg")] + sum(([see(h), 1000, cap(h)] for h in ("enabled_driver", "mix_driver", "math")), []) + [cmp, undo, 800, undo_later])
