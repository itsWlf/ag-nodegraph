"""Dump the Autograph Python API (names + docstrings) and the qrc resource listing."""
import inspect
import os
import traceback

import Autograph
from PySide6.QtCore import QCoreApplication, QDirIterator, QTimer

OUT = os.environ.get("AG_PROBE_OUT") or os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)


def doc(o, limit=700):
    try:
        d = (o.__doc__ or "").strip()
    except Exception as e:
        d = "<doc error %s>" % e
    return d[:limit].replace("\n", "\n        ")


def dump_api():
    lines = []
    seen = set()

    def dump_class(qual, cls, depth=0):
        if id(cls) in seen or depth > 3:
            return
        seen.add(id(cls))
        try:
            bases = ", ".join(b.__name__ for b in cls.__bases__)
        except Exception:
            bases = "?"
        lines.append("\nclass %s(%s)" % (qual, bases))
        d = doc(cls, 300)
        if d:
            lines.append("    doc: " + d)
        for name in sorted(cls.__dict__.keys()):
            if name.startswith("__") and name not in ("__init__",):
                continue
            try:
                m = cls.__dict__[name]
            except Exception as e:
                lines.append("    %s <error %s>" % (name, e))
                continue
            if inspect.isclass(m):
                dump_class(qual + "." + name, m, depth + 1)
                continue
            kind = type(m).__name__
            if kind == "property":
                d = doc(m.fget) if getattr(m, "fget", None) else doc(m)
                lines.append("    [prop] %s : %s" % (name, d))
            else:
                d = doc(m)
                if d:
                    lines.append("    [%s] %s : %s" % (kind, name, d))
                else:
                    try:
                        lines.append("    [%s] %s = %r" % (kind, name, m))
                    except Exception:
                        lines.append("    [%s] %s" % (kind, name))

    lines.append("Autograph %s" % Autograph.VERSION_STRING)
    for name in sorted(dir(Autograph)):
        if name.startswith("__"):
            continue
        try:
            o = getattr(Autograph, name)
        except Exception as e:
            lines.append("%s <error %s>" % (name, e))
            continue
        if inspect.isclass(o):
            dump_class("Autograph." + name, o)
        elif callable(o):
            lines.append("\nfunction Autograph.%s : %s" % (name, doc(o)))
        else:
            lines.append("\nAutograph.%s = %r  (%s)" % (name, o, type(o).__name__))
            if name == "app":
                lines.append("    type: %s" % type(o).__name__)
    with open(os.path.join(OUT, "api_dump.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def dump_qrc():
    out = []
    it = QDirIterator(":/", QDirIterator.Subdirectories)
    while it.hasNext():
        p = it.next()
        if p.startswith(":/qt-project.org") or p.startswith(":/qt/"):
            continue
        out.append(p)
    out.sort()
    with open(os.path.join(OUT, "qrc_files.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main():
    for fn in (dump_api, dump_qrc):
        try:
            fn()
        except Exception:
            with open(os.path.join(OUT, "probe_api_errors.txt"), "a", encoding="utf-8") as f:
                f.write(traceback.format_exc())
    QTimer.singleShot(500, QCoreApplication.quit)


QTimer.singleShot(4000, main)
