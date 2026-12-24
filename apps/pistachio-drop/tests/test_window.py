"""Drives the real window against the real receiver, in a private headless compositor (sway).
Set PISTACHIO_SHOTS to a folder to keep a picture of each step (needs grim)."""
import importlib.machinery
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
# A runtime folder of its own keeps the test away from the user's desktop.
os.makedirs(temp.name + "/run", mode=0o700)
for name in ("WAYLAND_DISPLAY", "DISPLAY", "SWAYSOCK", "DBUS_SESSION_BUS_ADDRESS"):
    os.environ.pop(name, None)
with open(temp.name + "/sway", "w") as f:
    f.write("default_border none\noutput * resolution 640x720\n")
os.environ.update(XDG_RUNTIME_DIR=temp.name + "/run", WLR_BACKENDS="headless", WLR_RENDERER="pixman", WLR_LIBINPUT_NO_DEVICES="1",
                  GDK_BACKEND="wayland", GSK_RENDERER="cairo", GTK_A11Y="none", GSETTINGS_BACKEND="memory", XDG_CONFIG_HOME=temp.name + "/config",
                  DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent")
server = subprocess.Popen(["sway", "--unsupported-gpu", "-c", temp.name + "/sway"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for _ in range(50):
    if sockets := [n for n in os.listdir(temp.name + "/run") if re.fullmatch(r"wayland-\d+", n)]:
        os.environ["WAYLAND_DISPLAY"] = sockets[0]
        break
    time.sleep(.1)
else:
    sys.exit("sway did not start")
loader = importlib.machinery.SourceFileLoader("drop", os.path.join(HERE, "../pistachio-drop"))
drop = importlib.util.module_from_spec(importlib.util.spec_from_loader("drop", loader))
loader.exec_module(drop)
from gi.repository import Adw, GLib  # noqa: E402

RECEIVER = os.path.join(HERE, "../../../configs/session/pistachio-receive")
DATA, PC = temp.name + "/data", temp.name + "/pc"
os.makedirs(DATA + "/roms/gba"), os.makedirs(PC)
os.environ.update(PISTACHIO_DATA=DATA, PISTACHIO_FLAG=temp.name + "/flag")


def wait(condition, seconds=8):
    end = time.time() + seconds
    while time.time() < end:
        while GLib.MainContext.default().iteration(False):
            pass
        if condition():
            return
        time.sleep(.01)
    raise AssertionError("timed out")


def pause(seconds):
    end = time.time() + seconds
    wait(lambda: time.time() > end)


def file(name, content=b"game"):
    with open(os.path.join(PC, name), "wb") as f:
        f.write(content)
    return os.path.join(PC, name)


PICTURE = drop.art.PNG + b"picture"
COVERS = temp.name + "/data/config/es-de/downloaded_media"


def fake_fetch(url, _limit):  # tests never use the network
    if url.startswith("https://api"):
        return b'{"tree": [{"path": "Corsa (Europe).png"}, {"path": "Avventura Uno (Europe).png"}]}'
    return PICTURE


class WindowTest(unittest.TestCase):
    def shot(self, name):
        pause(.8)
        if folder := os.environ.get("PISTACHIO_SHOTS"):
            subprocess.run(["grim", "%s/%s.png" % (folder, name)], check=True)

    def test_whole_visit(self):
        app = drop.App(drop.core.Console(folder=temp.name + "/state", command=[RECEIVER]), drop.art.Covers(temp.name + "/state", fake_fetch))
        app.set_flags(drop.Gio.ApplicationFlags.NON_UNIQUE)
        app.register(None)
        app.activate()
        self.window = w = app.get_active_window()
        wait(lambda: w.online)
        self.assertFalse(w.go.get_visible())
        self.shot("1-empty")

        with open(DATA + "/roms/gba/Avventura Uno.gba", "wb") as f:
            f.write(b"old")
        w.check_console()
        wait(lambda: w.online)
        w.add([file("Avventura Uno.gba", b"new"), file("Corsa.sfc", os.urandom(200_000)), file("Misterioso.bin", bytes(600)), file("foto.jpg")])
        wait(lambda: len(w.rows) == 3)
        self.assertFalse(w.go.get_sensitive(), "must ask which console first")
        self.shot("2-ask")
        w.rows[2].choice.set_selected(3)
        self.assertEqual(w.rows[2].system, "megadrive")
        self.assertTrue(w.go.get_sensitive())

        w.go.emit("clicked")
        dialog = w.get_visible_dialog()
        self.assertIsInstance(dialog, Adw.AlertDialog)
        self.shot("3-exists")
        dialog.emit("response", "keep")
        dialog.force_close()
        wait(lambda: not w.busy and w.online)
        self.assertEqual([r.state for r in w.rows], ["skipped", "done", "done"])
        self.shot("4-done")
        with open(DATA + "/roms/gba/Avventura Uno.gba", "rb") as f:
            self.assertEqual(f.read(), b"old")
        self.assertTrue(os.path.exists(DATA + "/roms/megadrive/Misterioso.bin"))

        self.assertIn("2 copertine aggiunte. Per 1 gioco non ho trovato la copertina.", w.note.get_label())
        with open(COVERS + "/snes/covers/Corsa.png", "rb") as f:
            self.assertEqual(f.read(), PICTURE)

        # switched off, copying looks for no covers; the menu entry still does
        os.unlink(COVERS + "/gba/covers/Avventura Uno.png")
        w.lookup_action("covers").activate(None)
        self.assertFalse(w.wants_covers())
        w.add([PC + "/Avventura Uno.gba"])
        wait(lambda: len(w.rows) == 1)
        w.go.emit("clicked")
        dialog = w.get_visible_dialog()
        pause(.5)  # let it finish opening
        dialog.emit("response", "replace")
        dialog.force_close()
        wait(lambda: not w.busy and w.online)
        with open(DATA + "/roms/gba/Avventura Uno.gba", "rb") as f:
            self.assertEqual(f.read(), b"new")

        self.assertFalse(os.path.exists(COVERS + "/gba/covers/Avventura Uno.png"))
        w.lookup_action("find-covers").activate(None)
        wait(lambda: not w.busy and w.online)
        self.assertTrue(os.path.exists(COVERS + "/gba/covers/Avventura Uno.png"))
        w.menu_button.popup()
        self.shot("4b-menu")
        w.menu_button.popdown()

        w.console.command = ["false"]
        w.check_console()
        wait(lambda: w.retry.get_visible())
        self.assertFalse(w.online)
        self.shot("5-offline")

        drop.core.discover = lambda: [("10.0.0.7", "player")]
        w.show_pairing()
        wait(lambda: not w.pairing)
        self.assertFalse(w.address.get_visible() or w.user.get_visible() or w.pair_button.get_sensitive())
        w.password.set_text("x")
        self.assertTrue(w.pair_button.get_sensitive())
        self.shot("6-pair")

        # Boot tab UI: placeholder command, explicit update banner, file selection and custom hook
        self.assertEqual(drop.BOOT_COMMAND, "QUI-NON-CI-VA-NULLA")
        w.pages.set_visible_child_name("boot")
        w.boot_button.emit("clicked")
        self.assertIn("QUI-NON-CI-VA-NULLA", w.boot_feedback.get_label())

        bin_file = file("boot-demo.bin", b"\x00" * 64)
        w.set_update_state("downloading", "Scarico aggiornamento v1.0 in background…")
        self.assertTrue(w.update_banner.get_revealed())
        self.assertTrue(w.updating_boot)
        self.shot("7-boot-downloading")

        w.set_update_state("updated", "File di avvio aggiornato a v1.0.", file_path=bin_file, version="v1.0")
        self.assertFalse(w.updating_boot)
        self.assertTrue(w.update_banner.get_revealed())
        self.assertIn("boot-demo.bin", w.boot_file_row.get_subtitle())

        ran = []
        w.boot_handler = lambda path: (ran.append(path), "Switch avviata!")[1]
        w._refresh_boot_ui()
        self.shot("8-boot-ready")
        w.boot_button.emit("clicked")
        wait(lambda: not w.boot_busy and bool(ran))
        self.assertEqual(ran, [bin_file])
        self.assertEqual(w.boot_feedback.get_label(), "Switch avviata!")
        self.assertFalse(w.wants_covers(), "saving boot settings must preserve covers preference")


try:
    result = unittest.main(exit=False).result
finally:
    server.terminate()
    server.wait(5)
sys.exit(not result.wasSuccessful())
