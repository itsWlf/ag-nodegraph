"""Node graph, first questions: Merge / Layer Image params, rendering from a script."""
import os, sys, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.environ["AG_PROBE_OUT"])))
from ng_common import *
from PySide6.QtCore import QTimer
w = Log("ng1.txt")


def main():
    proj = Autograph.app.getActiveProject()
    K.append(proj)
    comp = proj.createComposition(None, True)
    K.append(comp)
    comp.setFormat(640, 360, 1.0)
    w("comp", comp.getDisplayName(), comp.getFormat(), comp.duration, comp.framerate, "custom:", comp.supportsCustomParams())
    item = comp.getProjectItem(); K.append(item)
    item.setDisplayName("Src")
    for cid in ("Autograph.MergeModifier", "Autograph.GetLayerImageGenerator", "Autograph.ConstantGenerator",
                "Autograph.CircleGenerator", "Autograph.BlurModifier", "Autograph.Transform2DModifier", "Autograph.SwitchGenerator"):
        e = eff(cid)
        w("=====", cid, e.getDisplayName(), e.getClassID())
        dump_params(w, e, 0, 1)
    l = layer(comp, "BG", eff("Autograph.ConstantGenerator"))
    w("===== Layer2D"); dump_params(w, l, 0, 2)
    w("render:", safe(lambda: render(comp, os.path.join(OUT, "ng1_a.png"))))
    w("grid", grid(os.path.join(OUT, "ng1_a.png")))


def run():
    try:
        main()
    except Exception:
        w(traceback.format_exc())
    finish(w)

QTimer.singleShot(4000, run)
