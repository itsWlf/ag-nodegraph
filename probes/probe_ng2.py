"""Node graph: can a layer's modifiers become layers of their own, wired by Layer Image + Merge,
and does the picture stay the same?"""
import os, sys
sys.path.insert(0, os.path.dirname(os.environ["AG_PROBE_OUT"]))
from ng_common import *
w = Log("ng2.txt")
S = {}
P = lambda n: os.path.join(OUT, "ng2_%s.png" % n)
proj = Autograph.app.getActiveProject(); K.append(proj)


def build():
    comp = proj.createComposition(None, True); K.append(comp)
    comp.setFormat(640, 360, 1.0)
    comp.param("duration").setValue(4.0, INV, 0, True)
    comp.getProjectItem().setDisplayName("Src")
    c = eff("Autograph.ConstantGenerator"); bg = layer(comp, "BG", c); setv(c, "color", [0.05, 0.1, 0.4, 1.0])
    c = eff("Autograph.CircleGenerator"); d = layer(comp, "Disc", c); setv(c, "color", [1.0, 0.3, 0.1, 1.0]); setv(c, "radius", 90.0)
    d.param("transformBeforeModifiers").setValue(True, INV, 0, True)
    pos = d.param("transform").param("position"); K.append(pos)
    pos.setValue(-160.0, 0.0, 0, True); pos.setValue(0.0, 2.0, 0, True); pos.setValue(30.0, 0.0, 1, True); pos.setValue(30.0, 2.0, 1, True)
    b = eff("Autograph.BlurModifier"); d.param("source").getModifiersList(0).addModifier(b, True)
    for i in (0, 1):
        b.param("size").setValue(0.0, 0.0, i, True); b.param("size").setValue(40.0, 2.0, i, True)
    h = eff("Autograph.HueShiftModifier"); d.param("source").getModifiersList(0).addModifier(h, True)
    w("hue params", [(p.getUniqueName(), safe(lambda: p.getValues(0))) for p in h.getParams()])
    safe(lambda: setv(h, "hue_rotation", 90.0))
    c = eff("Autograph.PolygonGenerator"); q = layer(comp, "Poly", c); setv(c, "color", [0.2, 0.9, 0.4, 1.0])
    setv(q, "blendMode", "Screen"); setv(q, "opacity", 0.7)
    q.param("transform").param("position").setValue(120.0, INV, 0, True)
    S["src"] = comp


def dup():
    items = proj.duplicateProjectItems([S["src"].getProjectItem()], None, True); K.extend(items)
    g = items[0].getMainEffectInstance(); K.append(g)
    w("dup", type(g).__name__, items[0].getDisplayName(), [l.getDisplayName() for l in g.getLayers()])
    S["g"] = g


def ref(which_layer, which="SourceWithEffects"):
    e = eff("Autograph.GetLayerImageGenerator")
    setv(e, "layerSource", "LinkedLayer"); setv(e, "which", which)
    e.param("layer").setLinkedLayer(which_layer, True)
    return e


def split():
    g = S["g"]
    bg, disc, poly = g.getLayers(); K.extend([bg, disc, poly])
    ml = disc.param("source").getModifiersList(0); K.append(ml)
    prev, nodes = disc, [bg, disc, poly]
    for m in list(ml.getModifiers()):
        K.append(m)
        w("moving", m.getDisplayName())
        ml.removeModifier(m, True)
        n = layer(g, m.getDisplayName(), None)
        # the link must exist after both layers are in the composition
        e = ref(prev); n.param("source").setGeneratorEffect(e, 0, True)
        n.param("source").getModifiersList(0).addModifier(m, True)
        w("  now in list:", [x.getDisplayName() for x in n.param("source").getModifiersList(0).getModifiers()],
          "size", safe(lambda: m.param("size").getValues(1.0)), "linked", safe(lambda: e.param("layer").getLinkedLayer().getDisplayName()))
        prev = n; nodes.append(n)
    w("disc mods left", ml.getNumModifiers())

    def merge(name, under, over, mode, mix):
        n = layer(g, name, ref(under))
        m = eff("Autograph.MergeModifier")
        n.param("source").getModifiersList(0).addModifier(m, True)
        m.param("foreground").setGeneratorEffect(ref(over), 0, True)
        setv(m, "mode", mode); setv(m, "mix_with_source", mix)
        nodes.append(n)
        return n
    a = merge("Merge1", bg, prev, "SourceOver", 1.0)
    b = merge("Merge2", a, poly, "Screen", 0.7)
    out = layer(g, "Output", ref(b)); S["out"] = out
    S["nodes"] = nodes


def hide():
    for n in S["nodes"]:
        n.param("visible").setValue(False, INV, 0, True)


def cross():
    """A Layer Image that names a layer of another composition."""
    g = S["g"]
    e = eff("Autograph.GetLayerImageGenerator")
    l = layer(g, "Cross", e)
    setv(e, "layerSource", "LinkedLayer"); setv(e, "which", "SourceWithEffects")
    other = S["src"].getLayers()[2]; K.append(other)
    w("setLinkedLayer across:", safe(lambda: e.param("layer").setLinkedLayer(other, True)))
    w("linked:", safe(lambda: e.param("layer").getLinkedLayer().getDisplayName()))
    S["cross"] = l


def uncross():
    S["g"].removeLayer(S["cross"], True)


def store():
    g = S["g"]
    f = g.createAndAppendForm(-1, True); K.append(f)
    f.setDisplayName("Node Graph")
    p = f.createAndAddParam("TextFieldParam", "graph", True); K.append(p)
    w("text param", type(p).__name__, p.getUniqueName(), f.getUniqueName())
    w("set", safe(lambda: p.setValue('{"pos": [1, 2], "n": "ä"}', INV, 0, True)), safe(lambda: p.getValues(0)))
    path = os.path.join(OUT, "ng2.agp")
    w("save", safe(lambda: proj.save(path, True)), [x for x in os.listdir(OUT) if x.startswith("ng2.ag")])


def reopen():
    proj.close(False)
    proj.open(os.path.join(OUT, "ng2.agp"))


def reread():
    for it in proj.getAllProjectItems():
        K.append(it)
        e = it.getMainEffectInstance(); K.append(e)
        if isinstance(e, Autograph.Composition):
            w(it.getDisplayName(), [(f.getDisplayName(), [(p.getUniqueName(), safe(lambda: p.getValues(0))) for p in f.getParamList()][:3]) for f in e.getForms()][-1:],
              [l.getDisplayName() for l in e.getLayers()])


def cap(name):
    def f():
        w(name, shot(P(name)))
    f.__name__ = "capture " + name
    return f


def view(key, t):
    def f():
        show(S[key], t)
    f.__name__ = "view %s at %s" % (key, t)
    return f


def compare():
    w("t0 diff", diff(P("src0"), P("g0")), " t1 diff", diff(P("src1"), P("g1")), " dup vs src", diff(P("src1"), P("dup1")), "control src0/src1", diff(P("src0"), P("src1")))


sequence(w, [build, 500, view("src", 0), 1500, cap("src0"), view("src", 1), 1500, cap("src1"), dup, view("g", 1), 1500, cap("dup1"),
             split, hide, 500, view("g", 0), 1500, cap("g0"), view("g", 1), 1500, cap("g1"), compare,
             cross, 1500, cap("cross"), uncross, store, 1000, reopen, 3000, reread])
