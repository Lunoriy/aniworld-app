import argparse
import json
import os
import sys

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

from . import APP_ID, VERSION  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = {"look": "glass", "recent": []}


def stamp():
    """Changes with every update of the installed files"""
    return max(os.stat(os.path.join(HERE, f)).st_mtime_ns for f in os.listdir(HERE) if f.endswith((".py", ".css")))


class Settings(dict):
    """Only what belongs to the window. Everything about downloads is kept by the downloader itself."""

    def __init__(self, path):
        super().__init__(DEFAULTS)
        self.path = path
        try:
            with open(path) as f:
                self.update({k: v for k, v in json.load(f).items() if type(v) is type(DEFAULTS.get(k))})
        except (OSError, ValueError, AttributeError):
            pass

    def put(self, key, value):
        self[key] = value
        if not self.path:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + ".tmp", "w") as f:
            json.dump(dict(self), f, indent=1)
        os.replace(self.path + ".tmp", self.path)


class App(Adw.Application):
    def __init__(self, demo=False):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.NON_UNIQUE if demo else Gio.ApplicationFlags.DEFAULT_FLAGS)
        self.demo, self.window, self.engine = demo, None, None
        self.stamp, self.renew = stamp(), False
        self.settings = Settings("" if demo else os.path.join(GLib.get_user_config_dir(), "aniworld-app", "settings.json"))

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_path(os.path.join(HERE, "style.css"))
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        self.set_appearance(self.settings["look"], False)
        if self.demo:
            from .demo import DemoEngine as Engine
        else:
            from .api import Engine
        self.engine = Engine()

    def do_activate(self):
        if self.window and not self.window.get_visible() and not self.window.live and stamp() != self.stamp:
            self.renew = True       # updated while it waited in the background: main() starts the new version
            self.quit()
            return
        if not self.window:
            from .window import Window
            self.window = Window(self)
        self.window.present()

    def do_shutdown(self):
        if self.engine:
            self.engine.stop()
        Adw.Application.do_shutdown(self)

    def set_appearance(self, value, save=True):
        self.look = value
        scheme = {"light": Adw.ColorScheme.FORCE_LIGHT, "auto": Adw.ColorScheme.DEFAULT}
        Adw.StyleManager.get_default().set_color_scheme(scheme.get(value, Adw.ColorScheme.FORCE_DARK))
        from .widgets import dress
        for w in self.get_windows():
            dress(w)
        if save:
            self.settings.put("look", value)

    def tell(self, title, text):
        n = Gio.Notification.new(title)
        n.set_body(text)
        self.send_notification("downloads", n)


def main():
    a = argparse.ArgumentParser(prog="aniworld-app", description="Search, download and watch series")
    a.add_argument("--demo", action="store_true", help="start with invented series, without the network")
    a.add_argument("--version", action="version", version=VERSION)
    args = a.parse_args()
    GLib.set_prgname(APP_ID)
    app = App(args.demo)
    code = app.run([sys.argv[0]])
    if app.renew:
        os.execv(sys.executable, [sys.executable, "-m", "aniapp", *sys.argv[1:]])
    sys.exit(code)
