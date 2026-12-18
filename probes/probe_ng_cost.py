"""Node graph: what one look of the panel at the project costs, and where the time goes. A project
with many compositions, a graph of about 60 nodes, and one with linked folders. Run with
-Install node_graph."""
import cProfile, gc, io, os, pstats, sys, time
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
src = open(os.path.join(HERE, "test_ng_panel.py"), encoding="utf8").read().split("\nsequence(w")[0]
exec(compile(src.replace('"test_ng_panel.txt"', '"ng_cost.txt"').replace('"ng_panel")', '"ng_cost")'), "helpers", "exec"))


def many():
    build()
    for i in range(60):
        c = proj.createComposition(None, False); K.append(c); c.getProjectItem().setDisplayName("Comp %d" % i)
        for k in range(4): layer(c, "L%d" % k, eff("Autograph.CircleGenerator"))
    c = S["src"]
    for i in range(22):
        d = layer(c, "L%d" % i, eff("Autograph.CircleGenerator")); d.param("transform").param("position").setValue(-300.0 + 30 * i, INV, 0, True)
        for cid in ("Autograph.BlurModifier", "Autograph.HueShiftModifier", "Autograph.SaturationModifier"): d.param("source").getModifiersList(0).addModifier(eff(cid), True)
        if i % 3 == 0: d.param("mask").setGeneratorEffect(eff("Autograph.CircleGenerator"), 0, True)


def make():
    p = cProfile.Profile(); p.enable(); t = time.perf_counter(); backend().create(S["src"].getProjectItem().getUniqueName()); p.disable(); w("made in %.0f ms" % ((time.perf_counter() - t) * 1000))
    s = io.StringIO(); pstats.Stats(p, stream=s).sort_stats("tottime").print_stats(14); w(s.getvalue())


def made_big():
    g = graph(); S["big"] = g["id"]; w("nodes", len(g["nodes"]), "wires", len(g["wires"]), "json", len(backend().property("graph")))


def folders():
    b = backend(); b.create(""); S["fold"] = graph()["id"]
    for i in range(8): b.addNode("src:Autograph.CircleGenerator", 220 * i, 0, "[]")
    ids = [n["id"] for n in graph()["nodes"] if n["kind"] == "layer"]
    b.addNode("util:folder", 0, 110, json.dumps([ids[0]]))


def folders2():
    b = backend(); f = next(n["id"] for n in graph()["nodes"] if n["kind"] == "folder"); b.copyNodes(json.dumps([f]), False)
    for i in range(7): b.paste(220 * (i + 1), 110, "[]")


def timed(fn, n=8):
    xs = []
    for _ in range(n):
        t = time.perf_counter(); fn(); xs.append((time.perf_counter() - t) * 1000)
    xs.sort(); return "median %.1f ms, worst %.1f" % (xs[len(xs) // 2], xs[-1])


def cost(key):
    def f():
        b = backend(); b.show(S[key]); b.refresh(); mods = type(b).refresh.__globals__; G = mods["G"]; N = sys.modules["ng_nodes"]
        comp = b._graph_now().comp; K.append(comp); w("==", key, len(graph()["nodes"]), "nodes")
        w("  refresh      ", timed(b.refresh), "with this script's own objects,", len(gc.get_objects()))
        gc.collect(); gc.freeze()       # the test keeps far more objects than the plug-in; they would be counted as its cost
        w("  refresh      ", timed(b.refresh))
        w("  Graph.read   ", timed(lambda: N.Graph(comp).read()))
        w("  compositions ", timed(lambda: [G.is_graph(c) for _i, c in G.compositions(proj)]))
        w("  load data    ", timed(lambda: G.load(comp)))
        its = proj.getAllProjectItems(); K.append(its); w("  project items", len(its), timed(lambda: proj.getAllProjectItems()), "| effects", timed(lambda: [i.getMainEffectInstance() for i in its]), "| forms", timed(lambda: [c.getForms() for _i, c in G.compositions(proj)]), "| names", timed(lambda: [f.getDisplayName() for _i, c in G.compositions(proj) for f in c.getForms()]))
        p = cProfile.Profile(); p.enable(); b.refresh(); p.disable(); s = io.StringIO(); pstats.Stats(p, stream=s).sort_stats("tottime").print_stats(16); w(s.getvalue())
        rows = [n["id"] for n in graph()["nodes"] if n["kind"] == "layer"]; g = N.Graph(comp)
        w("  move one     ", timed(lambda: b.moveNodes(json.dumps({rows[0]: [0, 0]}))), "| upstream of the output", timed(lambda: N.Graph(comp).upstream(N.Graph(comp).out())), "| readers", timed(lambda: N.Graph(comp).readers(rows[0])))
    f.__name__ = "cost " + key; return f


sequence(w, [many, 500, open_panel, 1500, to_front, 1000, make, 1500, made_big, cost("big"), 500, folders, 1500, folders2, 1500, cost("fold"), summary])
