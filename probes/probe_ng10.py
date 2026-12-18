"""Does Autograph itself sometimes cache a wrong picture? One composition and its graph, not edited
any more, rendered again and again after Application.clearCaches(). Only with both cache paths in a
temporary folder (AG_MAIN_DISK_CACHE_PATH, AG_MEDIA_DISK_CACHE_PATH), because it empties them."""
import os
assert "scratchpad" in os.environ.get("AG_MAIN_DISK_CACHE_PATH", "") and "scratchpad" in os.environ.get("AG_MEDIA_DISK_CACHE_PATH", "")
HERE = os.path.dirname(os.environ["AG_PROBE_OUT"])
src = open(os.path.join(HERE, "test_ng_graph.py"), encoding="utf8").read().split("\nsteps = []")[0]
exec(compile(src.replace('"test_ng_graph.txt"', '"ng10.txt"').replace('"ng")', '"ng10")'), "helpers", "exec"))
REF, count = os.path.join(OUTD, "ref.png"), {}
w("caches in", Autograph.app.getCacheSettings())


def build():
    c = base("S"); sc_edge(c); S["src"] = c
    g, _h, _n = C.create(proj, c.getProjectItem(), None); K.append(g); S["graph"] = g
    show(c, 1.0)


def ref(): shot(REF)
def clear(): Autograph.app.clearCaches()


def take(key, i):
    def f():
        p = os.path.join(OUTD, "%s%d.png" % (key, i)); shot(p); d = diff(p, REF); n = count.setdefault(key, [0, 0]); n[0] += 1; n[1] += d[0] >= 0.05
        if d[0] >= 0.05: w("DIFFERENT", key, i, d)
    f.__name__ = "shot"; return f


def rounds():
    """New copies each time: a plain duplicate, a graph, and a graph whose modifiers were all touched before it was shown."""
    out = []
    for i in range(45):
        for kind in ("dup", "graph", "touched"):
            def make(i=i, kind=kind):
                if os.environ.get("NG_NEW"):        # a new original too, shown first
                    c = base("S%d" % len(K)); sc_edge(c); S["src"] = c
                it = S["src"].getProjectItem()
                if kind == "dup":
                    x = proj.duplicateProjectItems([it], None, False)[0]; K.append(x); x = x.getMainEffectInstance()
                else:
                    x, _h, _n = C.create(proj, it, None)
                K.append(x); S["now"] = x
                if kind == "touched": touch(x)
                show(x, 1.0)
            def fix(i=i, kind=kind):
                if S.get("wrong"): touch(S["now"])
            def after(i=i, kind=kind):
                if S.get("wrong"):
                    p = os.path.join(OUTD, "fixed.png"); shot(p); w("   after setting the same values again", diff(p, REF))
            def see(i=i, kind=kind, f=take(kind, i)):
                n = count.get(kind, [0, 0])[1]; f(); S["wrong"] = count[kind][1] > n
            out += [make, 800, see, fix, lambda: None, after]
    return out


def touch(comp):
    for l in comp.getLayers():
        for m in l.param("source").getModifiersList(0).getModifiers():
            K.append(m); p = m.param("enabled")
            if p is not None: p.setValue(p.getValues(0.0)[0], INV, 0, False)


if os.environ.get("NG_STILL"):
    st = [build, 1500, ref]
    for key in ("graph", "src"):
        def v(key=key): show(S[key], 1.0)
        st += [v, 1000]
        for i in range(50): st += [clear, 700, take(key, i)]
else:
    st = [build, 1500, ref] + rounds()


def end(): w("shown, different:", count)


sequence(w, st + [end], 60)
