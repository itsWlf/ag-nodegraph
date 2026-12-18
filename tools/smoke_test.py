"""Smoke test for the Widget Gallery panel, run inside Autograph with --exe_script.

    tools\\run-smoke-test.ps1        (launches Autograph, waits, prints the report)

It opens the panel the way a user does (clicks Panels > Widget Gallery in the menu bar),
screenshots every tab with Project.screenCapturePanel(), presses a few buttons that call into
Python, checks the "Reload QML" button picks up edits on disk, writes report.json and PNGs to
%TEMP%\\widget_gallery_smoke (or $env:WG_SMOKE_OUT), then quits Autograph.

Driving the UI this way pokes at undocumented internals (the menu bar's QML items), so it is
a test tool, not an example of plugin code.
"""
import json
import os
import shutil
import tempfile
import traceback

import Autograph
from PySide6.QtCore import QCoreApplication, QMetaObject, QTimer, Q_ARG
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickItem  # noqa: F401  (converters for QQuickItem*)

PANEL_LABEL = os.environ.get("WG_SMOKE_PANEL", "Widget Gallery")
OUT = os.environ.get("WG_SMOKE_OUT") or os.path.join(tempfile.gettempdir(), "widget_gallery_smoke")
QUIT = os.environ.get("WG_SMOKE_QUIT", "1") == "1"
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)

report = {"steps": [], "errors": []}
_keep = []  # PySide wrappers must stay alive while walking, or id() values get reused


def note(key, value):
    report[key] = value
    _flush()


def step(text):
    report["steps"].append(text)
    _flush()


def _flush():
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)


def all_items():
    out = []
    for win in QGuiApplication.topLevelWindows():
        root = win.property("contentItem")
        if root is None:
            continue
        stack = [root]
        while stack:
            it = stack.pop()
            _keep.append(it)
            out.append(it)
            try:
                stack.extend(it.childItems())
            except Exception:
                pass
    return out


def find(object_name=None, text=None, menu_bar=None):
    """menu_bar=True: only menu bar buttons; False: never menu bar buttons."""
    for it in all_items():
        if object_name is not None and it.objectName() == object_name:
            return it
        if text is not None:
            try:
                if it.property("text") != text or not it.isVisible():
                    continue
                c = clickable(it)
                is_bar = c is not None and c.metaObject().className().startswith("MenuBarButton")
                if menu_bar is None or menu_bar == is_bar:
                    return it
            except Exception:
                pass
    return None


def clickable(it):
    while it is not None:
        if it.metaObject().indexOfMethod("click()") >= 0:
            return it
        it = it.parentItem()
    return None


def click(it):
    return QMetaObject.invokeMethod(clickable(it), "click")


def project_panel(label=PANEL_LABEL):
    for p in Autograph.app.getActiveProject().getPanels():
        if p.displayName == label:
            return p
    return None


def capture(name, label=PANEL_LABEL):
    panel = project_panel(label)
    cap = Autograph.app.getActiveProject().screenCapturePanel(panel)
    cap.waitUntilCaptured(10.0)
    if cap.getStatus() == Autograph.ScreenCaptureResult.Status.Success:
        cap.writeToFile(os.path.join(OUT, name))
        step("captured " + name)
    else:
        report["errors"].append("capture %s failed: %s" % (name, cap.getErrorString()))


# --- the steps, run one after another on the event loop --------------------------------

_already_open = False


def s_open_menu():
    global _already_open
    note("panels_before", [p.displayName for p in Autograph.app.getActiveProject().getPanels()])
    # The Panels menu entry is a toggle. If the saved workspace already holds the panel,
    # clicking the entry would close it, so leave the menu alone.
    if project_panel() is not None:
        _already_open = True
        step("panel already open from the saved workspace; not using the menu")
        return
    btn = find(text="Panels", menu_bar=True)
    if btn is None:
        raise RuntimeError("Panels menu button not found")
    click(btn)
    step("clicked Panels menu")


def s_click_entry():
    if _already_open:
        return
    texts = sorted({it.property("text") for it in all_items()
                    if it.metaObject().indexOfMethod("click()") >= 0 and isinstance(it.property("text"), str)
                    and it.property("text") and it.isVisible()})
    note("visible_clickable_texts_with_menu_open", texts)
    entry = find(text=PANEL_LABEL, menu_bar=False)
    if entry is None:
        raise RuntimeError("menu entry %r not found" % PANEL_LABEL)
    click(entry)
    step("clicked Panels > " + PANEL_LABEL)


def s_close_menu():
    # The Panels menu stays open after toggling an entry; Escape on the menu closes it.
    from PySide6.QtCore import Qt, QEvent
    from PySide6.QtGui import QKeyEvent
    for win in QGuiApplication.topLevelWindows():
        if win.isVisible():
            for t in (QEvent.KeyPress, QEvent.KeyRelease):
                QCoreApplication.sendEvent(win, QKeyEvent(t, Qt.Key_Escape, Qt.NoModifier))
    step("sent Escape to close the menu")


def s_after_open():
    panel = project_panel()
    note("panels_after", [(type(p).__name__, p.displayName, p.visible) for p in Autograph.app.getActiveProject().getPanels()])
    if panel is None:
        raise RuntimeError("panel not in project.getPanels()")
    note("panel_python_type", type(panel).__name__)
    panel.maximized = True
    step("maximized panel")


def make_tab_step(i):
    def s():
        root = find(object_name="widgetGalleryRoot")
        root.setProperty("currentTab", i)
        loader = find(object_name="pageLoader%d" % i)
        note("page%d_loaded" % i, bool(loader is not None and loader.property("item") is not None))
    return s


def make_capture_step(name):
    return lambda: capture(name)


def s_python_bridge():
    click(find(object_name="askPythonButton"))
    note("pythonResultLabel", find(object_name="pythonResultLabel").property("text"))
    note("projectInfoLabel", find(object_name="projectInfoLabel").property("text"))
    find(object_name="nameInput").setProperty("text", "smoke test")
    click(find(object_name="greetButton"))
    note("greetLabel", find(object_name="greetLabel").property("text"))
    note("appVersionLabel", find(object_name="appVersionLabel").property("text"))


def s_custom_widgets():
    knob = find(object_name="knobHue")
    QMetaObject.invokeMethod(knob, "setFromUser", Q_ARG("QVariant", 90))
    note("knobEventLabel", find(object_name="knobEventLabel").property("text"))
    spark = find(object_name="sparkline")
    note("sparkline_class", spark.metaObject().className() if spark else None)
    before = list(spark.property("values") or [])
    click(find(object_name="randomizeButton"))
    after = list(spark.property("values") or [])
    note("sparkline_values_changed_after_python_call", before != after and len(after) > 0)


def s_dump_uicore():
    base = set()
    mo = QQuickItem.staticMetaObject
    for i in range(mo.propertyCount()):
        base.add(mo.property(i).name())
    dump = {}
    for it in all_items():
        name = it.objectName()
        if name.startswith("uicore_"):
            m = it.metaObject()
            props = sorted({m.property(i).name() for i in range(m.propertyCount())} - base)
            chain, c = [], m
            while c is not None:
                chain.append(c.className())
                c = c.superClass()
            dump[name] = {"classChain": chain, "extraProperties": props}
    note("uicore_controls", dump)

    # UICore.MenuEntry is not an Item; reach it as a QObject child of the page.
    from PySide6.QtCore import QObject
    page = find(object_name="pageLoader1").property("item")
    entry = page.findChild(QObject, "uicore_MenuEntry") if page is not None else None
    if entry is not None:
        m = entry.metaObject()
        info = {"classChain": [], "methods": [], "properties": []}
        c = m
        while c is not None:
            info["classChain"].append(c.className())
            c = c.superClass()
        for i in range(QObject.staticMetaObject.methodCount(), m.methodCount()):
            mm = m.method(i)
            info["methods"].append("%s %s" % (mm.typeName(), bytes(mm.methodSignature()).decode()))
        for i in range(QObject.staticMetaObject.propertyCount(), m.propertyCount()):
            info["properties"].append(m.property(i).name())
        note("uicore_MenuEntry", info)
    combo = find(object_name="uicore_ComboBox")
    note("uicore_ComboBox_currentText", combo.property("currentText") if combo else None)


_edits = []


def _edit(path, old, new):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    _edits.append((path, src))
    with open(path, "w", encoding="utf-8") as f:
        f.write(src.replace(old, new, 1))


def s_edit_and_reload():
    qml_dir = os.path.join(Autograph.app.getPythonScriptsDirPath(), "widget_gallery", "qml")
    _edit(os.path.join(qml_dir, "Gallery.qml"), 'objectName: "gallery"', 'objectName: "galleryEdited"')
    _edit(os.path.join(qml_dir, "pages", "UICorePage.qml"), "id: page", 'id: page\n    objectName: "uicorePageEdited"')
    _edit(os.path.join(qml_dir, "components", "Section.qml"), "id: root", 'id: root\n    objectName: "sectionEdited"')
    click(find(object_name="reloadQmlButton"))
    step("edited Gallery.qml, pages/UICorePage.qml, components/Section.qml on disk and clicked Reload QML")


def s_check_reload():
    try:
        note("reload_picked_up_Gallery_qml", find(object_name="galleryEdited") is not None)
        note("reload_picked_up_page_UICorePage_qml", find(object_name="uicorePageEdited") is not None)
        note("reload_picked_up_component_Section_qml", find(object_name="sectionEdited") is not None)
    finally:
        for path, src in reversed(_edits):
            with open(path, "w", encoding="utf-8") as f:
                f.write(src)
        step("restored edited QML files")


def s_unmaximize():
    panel = project_panel()
    if panel is not None:
        panel.maximized = False


def s_open_python_console():
    click(find(text="Panels", menu_bar=True))


def s_click_python_console():
    click(find(text="Python Console", menu_bar=False))


def s_open_plugin_menu():
    click(find(text="Widget Gallery", menu_bar=True))


def s_click_plugin_menu_item():
    item = find(text="Log Python Info", menu_bar=False)
    note("plugin_menu_item_found", item is not None)
    click(item)
    # print() from start-up already happened; this one comes from a menu callback.
    print("[smoke_test] print() from an --exe_script timer callback")


def s_console_panel():
    note("panels_with_console", [(type(p).__name__, p.displayName, p.visible) for p in Autograph.app.getActiveProject().getPanels()])
    for p in Autograph.app.getActiveProject().getPanels():
        if "Console" in p.displayName or "Python" in p.displayName:
            p.maximized = True
            note("console_panel_label", p.displayName)
            return


def s_capture_console():
    label = report.get("console_panel_label")
    if label:
        capture("python_console.png", label)
        project_panel(label).maximized = False


def s_stdout_info():
    import sys
    out = sys.stdout
    info = {"type": repr(type(out)), "attrs": [a for a in dir(out) if not a.startswith("__")]}
    for a in info["attrs"]:
        try:
            v = getattr(out, a)
            if not callable(v):
                info["value_" + a] = repr(v)[:300]
        except Exception as e:
            info["value_" + a] = "<%s>" % e
    note("stdout_info", info)


def s_main_window():
    cap = Autograph.app.getActiveProject().screenCaptureMainWindow()
    cap.waitUntilCaptured(10.0)
    if cap.getStatus() == Autograph.ScreenCaptureResult.Status.Success:
        cap.writeToFile(os.path.join(OUT, "main_window.png"))
        step("captured main_window.png")


def s_persist_write():
    root = find(object_name="widgetGalleryRoot")
    root.setProperty("currentTab", 2)
    root.property("backend").setProperty("value", 0.8)
    note("persist_written", {"tab": 2, "value": 0.8})
    # Autograph asks panels for saveInWorkspace() when the layout changes, not on quit
    # (tested); un-maximizing is a layout change, so the values above get saved.
    project_panel().maximized = False
    step("un-maximized after writing")


def s_persist_read():
    panel = project_panel()
    note("persist_panel_restored_from_workspace", panel is not None)
    root = find(object_name="widgetGalleryRoot")
    if root is not None:
        note("persist_read", {"tab": root.property("currentTab"),
                              "value": root.property("backend").property("value")})


MODE = os.environ.get("WG_SMOKE_MODE", "full")
STEPS = [(6000, s_open_menu), (800, s_click_entry), (300, s_close_menu), (2500, s_after_open)]
def s_listview_stats():
    lv = find(object_name="qtListView")
    if lv is None:
        note("qtListView", None)
        return
    ci = lv.property("contentItem")
    kids = ci.childItems() if ci is not None else []
    note("qtListView", {"count": lv.property("count"), "w": lv.width(), "h": lv.height(),
                        "visible": lv.isVisible(), "contentHeight": lv.property("contentHeight"),
                        "delegates": len(kids),
                        "firstDelegate": (kids[0].metaObject().className(), kids[0].property("text"),
                                          kids[0].width(), kids[0].height(), kids[0].isVisible()) if kids else None})


def _names(var):
    return [n for n in os.environ.get(var, "").split(",") if n]


def s_generic_click():
    """Mode "open": click the items whose objectName is listed in WG_SMOKE_CLICK."""
    for name in _names("WG_SMOKE_CLICK"):
        item = find(object_name=name)
        if item is None or clickable(item) is None:
            report["errors"].append("click: no clickable item with objectName %r" % name)
        else:
            click(item)
            step("clicked " + name)


def s_generic_read():
    """Mode "open": report the text of the items whose objectName is listed in WG_SMOKE_READ."""
    texts = {}
    for name in _names("WG_SMOKE_READ"):
        item = find(object_name=name)
        if item is None:
            report["errors"].append("read: no item with objectName %r" % name)
        else:
            texts[name] = item.property("text")
    note("texts", texts)


if MODE == "open":
    # Works for any panel: open it from the Panels menu, screenshot it, click and read the
    # items named in WG_SMOKE_CLICK / WG_SMOKE_READ, screenshot again.
    STEPS += [(1200, make_capture_step("panel.png")), (300, s_generic_click), (500, s_generic_read),
              (800, make_capture_step("panel_after.png")), (300, s_unmaximize)]
elif MODE == "persist_write":
    STEPS += [(500, s_persist_write), (500, make_capture_step("persist_write.png"))]
elif MODE == "persist_read":
    STEPS = [(8000, s_persist_read), (500, make_capture_step("persist_read.png"))]
elif MODE == "minimal":
    STEPS += [(1200, make_capture_step("tab0.png")), (100, s_listview_stats)]
elif MODE == "noreload":
    for i in range(4):
        STEPS += [(300, make_tab_step(i)), (1200, make_capture_step("tab%d.png" % i))]
    STEPS += [(300, make_tab_step(3)), (500, s_python_bridge), (300, make_tab_step(2)), (500, s_custom_widgets)]
else:
    for i in range(4):
        STEPS += [(300, make_tab_step(i)), (1200, make_capture_step("tab%d.png" % i))]
    STEPS += [(300, make_tab_step(3)), (500, s_python_bridge), (800, make_capture_step("tab3_after_calls.png")),
          (300, make_tab_step(2)), (500, s_custom_widgets), (800, make_capture_step("tab2_after_calls.png")),
          (300, make_tab_step(1)), (800, s_dump_uicore),
          (300, s_edit_and_reload), (1500, s_check_reload), (800, make_capture_step("after_reload.png")),
          (300, s_unmaximize),
          (500, s_open_python_console), (800, s_click_python_console), (300, s_close_menu),
          (500, s_open_plugin_menu), (800, s_click_plugin_menu_item), (300, s_close_menu),
          (1500, s_console_panel), (1200, s_capture_console), (100, s_stdout_info),
          (500, s_main_window)]


def run(index=0):
    if index >= len(STEPS):
        report["finished"] = True
        _flush()
        if QUIT:
            if os.environ.get("WG_SMOKE_QUITHOW") == "close":
                # Close the main window, as a user would (Autograph then runs its own shutdown).
                win = [w for w in QGuiApplication.topLevelWindows() if w.isVisible()][0]
                QTimer.singleShot(500, win.close)
            else:
                QTimer.singleShot(500, QCoreApplication.quit)
        return
    delay, fn = STEPS[index]

    def go():
        try:
            fn()
        except Exception:
            report["errors"].append("%s: %s" % (fn.__name__, traceback.format_exc()))
            _flush()
        run(index + 1)

    QTimer.singleShot(delay, go)


step("smoke_test.py started; output in " + OUT)
run()
