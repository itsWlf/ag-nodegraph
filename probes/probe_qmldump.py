"""Probe: write Autograph's own QML sources to <out>/qml_src (run it after an Autograph update;
move the old folder away first to keep it for a diff), and list the generator class IDs.
Output: probes/out/qml_src/, probes/out/qmldump.txt"""
import os
import traceback

import Autograph
from PySide6.QtCore import QCoreApplication, QDirIterator, QFile, QIODevice, QTimer

OUT = os.environ.get("AG_PROBE_OUT") or "."
LOG = os.path.join(OUT, "qmldump.txt")
open(LOG, "w").close()
K = []


def w(text=""):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(str(text) + chr(10))


def s_dump():
    base = os.path.join(OUT, "qml_src")
    n = 0
    for root in (":/com/leftangle/AppLib", ":/com/leftangle/UICore", ":/com/leftangle/AppHelper"):
        it = QDirIterator(root, QDirIterator.Subdirectories)
        while it.hasNext():
            path = it.next()
            if path.endswith((".qml", "qmldir", ".js")):
                f = QFile(path)
                if f.open(QIODevice.ReadOnly):
                    data = bytes(f.readAll())
                    f.close()
                    dest = os.path.join(base, path[2:].replace("/", os.sep))
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with open(dest, "wb") as o:
                        o.write(data)
                    n += 1
    w("qml files written: %d" % n)
    w("application dir: %s" % QCoreApplication.applicationDirPath())
    for t in Autograph.Application.EffectType.__members__.values():
        try:
            w("generators %s: %s" % (t.name, Autograph.app.getGeneratorsClassID(t)))
        except Exception as e:
            w("generators %s: ? %s" % (t.name, e))


def s_finish():
    try:
        Autograph.app.getActiveProject().close(False)
    except Exception:
        w(traceback.format_exc())
    QTimer.singleShot(800, QCoreApplication.quit)


STEPS = [(4000, s_dump), (500, s_finish)]


def run(i=0):
    if i >= len(STEPS):
        return
    delay, fn = STEPS[i]

    def go():
        try:
            fn()
        except Exception:
            w("%s: %s" % (fn.__name__, traceback.format_exc()))
        run(i + 1)
    QTimer.singleShot(delay, go)


run()
