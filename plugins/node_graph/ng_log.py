"""log(): print() is shown nowhere inside Autograph, so lines go to Autograph.log and to
%LOCALAPPDATA%\\Maxon\\Autograph-node_graph.log, started fresh each session."""
import datetime
import os

from PySide6.QtCore import qWarning

LOG_FILE = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Maxon", "Autograph-node_graph.log")
try:
    open(LOG_FILE, "w", encoding="utf-8").close()
except OSError:
    LOG_FILE = None


def log(text):
    qWarning("[node_graph] %s" % text)
    if LOG_FILE:
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write("%s %s\n" % (datetime.datetime.now().strftime("%H:%M:%S"), text))
        except OSError:
            pass
