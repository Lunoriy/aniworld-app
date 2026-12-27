"""Hand-drawn controls, taken over from Pods (GPL-3.0): icons, sliding selector, page slider; plus the progress ring."""
import math

import cairo
from gi.repository import Gio, Adw, Gdk, GLib, Graphene, Gsk, Gtk, Pango


def dark():
    return Adw.StyleManager.get_default().get_dark()


def dress(window):
    """Puts the chosen look on a window. Without a desktop that blurs (github.com/Lunoriy/liquid-glass) the glass gets a solid ground."""
    look = window.get_application().look
    source = Gio.SettingsSchemaSource.get_default()
    shell = source and source.lookup("org.gnome.shell", True)
    blurs = any(x.startswith(("glas@", "liquid-glass@")) for x in Gio.Settings.new("org.gnome.shell").get_strv("enabled-extensions")) if shell else False
    for css, on in (("glass", look == "glass"), ("solid", not blurs), ("dark", Adw.StyleManager.get_default().get_dark())):
        (window.add_css_class if on else window.remove_css_class)(css)


ICONS = {   # 24×24, "s" stroke / "f" fill
    "chevron": "s M9.5 5.5l6.5 6.5-6.5 6.5", "back": "s M14.5 5.5L8 12l6.5 6.5", "down": "s M6 9.5l6 6 6-6",
    "check": "s M5 12.8l4.6 4.7L19 7", "moon": "s M19.6 14.4A8 8 0 0 1 9.6 4.4a8 8 0 1 0 10 10z",
    "sun": "s M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M18.5 5.5l-1.4 1.4M6.9 17.1l-1.4 1.4",
    "auto": "s M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z|f M12 4a8 8 0 0 1 0 16z",
    "sliders": "s M4 8h7M17 8h3M4 16h3M13 16h7M14 5.4a2.6 2.6 0 1 0 0 5.2a2.6 2.6 0 1 0 0-5.2zM10 13.4a2.6 2.6 0 1 0 0 5.2a2.6 2.6 0 1 0 0-5.2z",
    "speech": "f M12 4C6.9 4 3.2 7.2 3.2 11.3c0 2.2 1.1 4.1 2.9 5.4L5.4 20.4l4.1-2c.8.15 1.6.2 2.5.2 5.1 0 8.800-3.2 8.800-7.300S17.100 4 12 4z",
    "speaker": "f M3.500 9.500v5h3.300l5 4.200V5.300l-5 4.200z|s M15.300 9.200a4 4 0 0 1 0 5.600M18 6.600a7.700 7.700 0 0 1 0 10.800",
    "quiet": "f M5.500 9.500v5h3.300l5 4.200V5.300l-5 4.200z|s M17.300 9.200a4 4 0 0 1 0 5.600",
    "ear": "s M7 10a5.200 5.200 0 0 1 10.400 0c0 3.300-2.800 4.200-3.300 6.900-.4 2.200-1.500 3.400-3.300 3.400a3 3 0 0 1-3-2.800M10 10.200a2.200 2.200 0 0 1 4.400 0c0 1.500-1.400 1.900-1.900 3.300",
    "mic": "f M12 3a3 3 0 0 1 3 3v5.200a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z|s M6 11.300a6 6 0 0 0 12 0M12 17.300v3.200",
    "press": "s M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z|f M12 8.700a3.300 3.300 0 1 0 0 6.600a3.300 3.300 0 1 0 0-6.600z",
    "timer": "s M12 4.500a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 8.500V12.500l2.800 1.700M10 2.500h4",
    "cycle": "s M5 11a7 7 0 0 1 12.200-3.600L19 9.200M19 4.700v4.500h-4.500M19 13a7 7 0 0 1-12.200 3.600L5 14.800M5 19.300v-4.500h4.500",
    "swipe": "s M12 4v16M8 8l4-4 4 4M8 16l4 4 4-4",
    "mute": "f M5.500 9.500v5h3.300l5 4.200V5.300l-5 4.200z|s M4.500 4l15 16",
    "bell": "f M12 3.500a5.500 5.500 0 0 0-5.500 5.500c0 4.700-2 5.700-2 7.200h15c0-1.500-2-2.500-2-7.200A5.500 5.500 0 0 0 12 3.500zM9.700 17.700a2.400 2.400 0 0 0 4.600 0z",
    "info": "s M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 11.300v4.700M12 7.900v.1",
    "case": "f M7.500 5h9A4.500 4.500 0 0 1 21 9.500v.8H3v-.8A4.500 4.500 0 0 1 7.500 5zM3 11.700h18v2.800a4.500 4.500 0 0 1-4.500 4.500h-9A4.500 4.500 0 0 1 3 14.500z",
    "one": "s M9 6.500l3.500-2V19.500", "note": "f M9 17a2.700 2.700 0 1 1-1.700-2.500V5.500l11-2V15a2.700 2.700 0 1 1-1.700-2.500V7.300L9 8.700z",
    "pause": "f M7 5h3.300v14H7zM13.700 5H17v14h-3.300z", "stack": "s M4 8.500l8-4 8 4-8 4zM4 12.500l8 4 8-4M4 16.300l8 4 8-4",
    "off": "s M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM6.400 6.400l11.200 11.200", "login": "s M13 4h5a1.500 1.500 0 0 1 1.500 1.500v13A1.500 1.500 0 0 1 18 20h-5M4.500 12h10M10.500 8l4 4-4 4",
    "play": "f M7.500 4.800v14.400a.8.8 0 0 0 1.200.7l11.300-7.200a.8.8 0 0 0 0-1.400L8.700 4.100a.8.8 0 0 0-1.200.7z",
    "next": "f M4 6v12l8-6zM12 6v12l8-6z", "prev": "f M20 6v12l-8-6zM12 6v12l-8-6z",
    "target": "s M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16z|f M12 9.500a2.500 2.500 0 1 0 0 5a2.500 2.500 0 1 0 0-5z",
    "nod": "s M12 8.500a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM5 9a8 8 0 0 1 14 0M19.500 5.500L19 9l-3.500-.5",
    "wave": "s M4 10.500v3M8 7.500v9M12 4.500v15M16 7.500v9M20 10.500v3", "card": "s M6.500 4.500h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2v-11a2 2 0 0 1 2-2zM8.500 15.500h7",
    "full": "s M14.500 4.500h5v5M9.500 19.500h-5v-5M19.500 4.500l-6 6M4.500 19.500l6-6", "swap": "s M8 19V5M4 9l4-4 4 4M16 5v14M12 15l4 4 4-4",
    "home": "s M4.5 11L12 4.500l7.500 6.500M6.500 9.500V18a1.500 1.500 0 0 0 1.500 1.500h8a1.500 1.500 0 0 0 1.500-1.500V9.500",
    "apps": "s M9.500 7.500h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-8a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2zM4.500 15.500V6.500a2 2 0 0 1 2-2h9",
    "flip": "s M4 12a8 8 0 0 1 14-5.300L20 9M20 4.500V9h-4.500M20 12a8 8 0 0 1-14 5.300L4 15M4 19.500V15h4.500",
    "tap": "s M9.500 13V6.200a1.700 1.700 0 0 1 3.400 0V11l4.600 1a2 2 0 0 1 1.600 2.200l-.6 3.800a3 3 0 0 1-3 2.500h-3a3 3 0 0 1-2.500-1.300L6.500 14.500a1.500 1.500 0 0 1 2.300-1.900z",
    "keyboard": "s M4.500 6.500h15a1.500 1.500 0 0 1 1.500 1.500v8a1.500 1.500 0 0 1-1.500 1.500h-15A1.500 1.500 0 0 1 3 16V8a1.500 1.500 0 0 1 1.500-1.500zM8.500 14.200h7M7 10.200v.1M10.300 10.200v.1M13.700 10.200v.1M17 10.200v.1",
    "search": "s M10.500 4.500a6 6 0 1 0 0 12a6 6 0 1 0 0-12zM15 15l4.800 4.800", "download": "s M12 4v11M7.500 11l4.500 4.500 4.500-4.500M5 19.500h14",
    "film": "s M6 5h12a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z|f M10 8.800v6.400l5.200-3.200z",
    "trash": "s M5 7h14M9.500 7V4.500h5V7M7 7l.8 12.500h8.400L17 7M10.300 10.500v5.500M13.700 10.500v5.500", "close": "s M7 7l10 10M17 7L7 17",
    "folder": "s M4 7.500a2 2 0 0 1 2-2h3.500l2 2.500H18a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z",
}


class Icon(Gtk.Widget):
    """A line icon in the current text colour."""

    def __init__(self, name, size=24, weight=2.0):
        super().__init__(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.side, self.stroke = size, Gsk.Stroke.new(weight)
        self.stroke.set_line_cap(Gsk.LineCap.ROUND)
        self.stroke.set_line_join(Gsk.LineJoin.ROUND)
        self.set_name_(name)

    def set_name_(self, name):
        self.parts = [(p[0], Gsk.Path.parse(p[2:])) for p in ICONS[name].split("|")]
        self.queue_draw()

    def do_measure(self, _orientation, _for_size):
        return self.side, self.side, -1, -1

    def do_snapshot(self, snapshot):
        k = self.side / 24
        snapshot.translate(Graphene.Point().init((self.get_width() - self.side) / 2, (self.get_height() - self.side) / 2))
        snapshot.scale(k, k)
        for kind, path in self.parts:
            if kind == "s":
                snapshot.append_stroke(path, self.stroke, self.get_color())
            else:
                snapshot.append_fill(path, Gsk.FillRule.WINDING, self.get_color())


def rounded(cr, x, y, w, h, r):
    r = min(r, h / 2, w / 2)
    for cx, cy, a in ((x + w - r, y + r, -.5), (x + w - r, y + h - r, 0), (x + r, y + h - r, .5), (x + r, y + r, 1)):
        cr.arc(cx, cy, r, a * math.pi, (a + .5) * math.pi)
    cr.close_path()


class Selector(Gtk.Overlay):
    """iOS-style segmented control: a pill slides behind a row of toggle buttons."""

    def __init__(self, on_pick, height=78, css="modes"):
        super().__init__()
        self.on_pick, self.items, self.buttons = on_pick, [], {}
        self.current, self.pos, self.setting = None, 0.0, False
        self.track = Gtk.DrawingArea(content_height=height)
        self.track.set_draw_func(self._draw)
        self.set_child(self.track)
        self.row = Gtk.Box(homogeneous=True, css_classes=["selector", css])
        self.add_overlay(self.row)
        self.anim = Adw.SpringAnimation.new(self, 0, 0, Adw.SpringParams.new(.86, 1, 420),
                                            Adw.CallbackAnimationTarget.new(self._tick))

    def _tick(self, v):
        self.pos = v
        self.track.queue_draw()

    def fill(self, items):
        """items: [(value, label, draw or None)]"""
        if [i[:2] for i in items] == self.items:
            return
        self.items = [i[:2] for i in items]
        while c := self.row.get_first_child():
            self.row.remove(c)
        self.buttons, first = {}, None
        for value, label, draw in items:
            b = Gtk.ToggleButton(css_classes=["segment"], tooltip_text=label)
            b.update_property([Gtk.AccessibleProperty.LABEL], [label])
            if draw:
                area = Gtk.DrawingArea(content_width=34, content_height=34, halign=Gtk.Align.CENTER,
                                       valign=Gtk.Align.CENTER)

                def paint(a, cr, w, h, draw=draw):
                    c = a.get_color()
                    cr.set_source_rgba(c.red, c.green, c.blue, c.alpha)
                    draw(cr, w, h)
                area.set_draw_func(paint)
                b.connect("state-flags-changed", lambda _b, _f, a=area: a.queue_draw())
                text = Gtk.Label(label=label, css_classes=["mode-label"], ellipsize=Pango.EllipsizeMode.END)
                stack = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, valign=Gtk.Align.CENTER)
                stack.append(area)
                stack.append(text)
                b.set_child(stack)
            else:
                b.set_child(Gtk.Label(label=label))
            if first:
                b.set_group(first)
            first = first or b
            b.connect("toggled", self._toggled, value)
            self.row.append(b)
            self.buttons[value] = b
        value, self.current = self.current, None
        self.select(value, False)

    def _toggled(self, button, value):
        if button.get_active() and not self.setting:
            self.select(value)
            self.on_pick(value)

    def select(self, value, animate=True):
        if value == self.current:
            return
        had, self.current = self.current, value
        self.setting = True
        for v, b in self.buttons.items():
            b.set_active(v == value)
        self.setting = False
        if value in self.buttons:
            goal = float([i[0] for i in self.items].index(value))
            self.anim.pause()
            if animate and had in self.buttons and self.get_mapped():
                self.anim.set_value_from(self.pos)
                self.anim.set_value_to(goal)
                self.anim.play()
            else:
                self.pos = goal
        self.track.queue_draw()

    def _draw(self, _a, cr, w, h):
        d, big, clear = dark(), h > 50, self.get_root().has_css_class("glass")
        cr.set_source_rgba(*((1, 1, 1, .075) if d else (0, 0, 0, .05)))
        rounded(cr, 0, 0, w, h, 20 if big else h / 2)
        cr.fill()
        if self.current not in self.buttons:
            return
        gap = 4 if big else 2.5
        seg = (w - 2 * gap) / len(self.items)
        x, ih, r = gap + self.pos * seg, h - 2 * gap, 16 if big else h / 2 - gap
        for i, a in ((4, .015), (3, .02), (2, .03), (1, .05)):
            cr.set_source_rgba(0, 0, 0, 0 if clear else a * (2 if d else 1))
            rounded(cr, x - i / 2, gap + .5, seg + i, ih + i / 2, r)
            cr.fill()
        cr.set_source_rgba(*((1, 1, 1, .22) if clear else (.36, .36, .38, 1) if d else (1, 1, 1, 1)))
        rounded(cr, x, gap, seg, ih, r)
        cr.fill()


class Ring(Gtk.Overlay):
    """Progress ring with the percentage inside. Glides to every new value."""

    def __init__(self, size=52):
        super().__init__(valign=Gtk.Align.CENTER)
        self.shown = self.goal = 0.0
        self.area = Gtk.DrawingArea(content_width=size, content_height=size)
        self.area.set_draw_func(self._draw)
        self.set_child(self.area)
        self.text = Gtk.Label(css_classes=["epnumber"])
        self.add_overlay(self.text)
        self.anim = Adw.TimedAnimation.new(self, 0, 0, 700, Adw.CallbackAnimationTarget.new(self._tick))
        self.anim.set_easing(Adw.Easing.EASE_OUT_CUBIC)

    def _tick(self, value):
        self.shown = value
        self.area.queue_draw()

    def update(self, percent):
        self.text.set_label(f"{percent:.0f}" if percent else "–")
        if percent != self.goal:
            self.goal = percent
            self.anim.pause()
            self.anim.set_value_from(self.shown)
            self.anim.set_value_to(percent)
            self.anim.play()

    def _draw(self, _a, cr, w, h):
        d, r = dark(), min(w, h) / 2 - 3
        cr.set_line_width(4.2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(*((1, 1, 1, .13) if d else (.1, .15, .3, .09)))
        cr.arc(w / 2, h / 2, r, 0, 2 * math.pi)
        cr.stroke()
        if self.shown >= .5:
            cr.set_source_rgb(*((.6, .8, 1) if self.get_root().has_css_class("glass") else (.04, .52, 1) if d else (0, .48, 1)))
            cr.arc(w / 2, h / 2, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * self.shown / 100)
            cr.stroke()


class Poster(Gtk.Widget):
    """A picture that fills a fixed box, whatever the texture measures. It fades in once it has arrived."""

    def __init__(self, width, height, css):
        super().__init__(css_classes=[css], overflow=Gtk.Overflow.HIDDEN, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.box, self.texture, self.shown = (width, height), None, 0.0
        self.anim = Adw.TimedAnimation.new(self, 0, 1, 420, Adw.CallbackAnimationTarget.new(self._tick))
        self.anim.set_easing(Adw.Easing.EASE_OUT_CUBIC)

    def _tick(self, value):
        self.shown = value
        self.queue_draw()

    def set_texture(self, texture):
        self.texture = texture
        if texture:
            self.anim.play()

    def do_measure(self, orientation, _for_size):
        size = self.box[orientation == Gtk.Orientation.VERTICAL]
        return size, size, -1, -1

    def do_snapshot(self, snapshot):
        if not self.texture:
            return
        w, h, tw, th = self.get_width(), self.get_height(), self.texture.get_width(), self.texture.get_height()
        s = max(w / tw, h / th) * (1.06 - .06 * self.shown)
        snapshot.push_opacity(self.shown)
        snapshot.append_scaled_texture(self.texture, Gsk.ScalingFilter.TRILINEAR,
                                       Graphene.Rect().init((w - tw * s) / 2, (h - th * s) / 2, tw * s, th * s))
        snapshot.pop()


class Pager(Gtk.Widget):
    """Pages that slide on a spring: tabs side by side, one deeper page that is pushed over the first tab as on the iPhone."""

    def __init__(self, pages, tabs, deep):
        super().__init__(overflow=Gtk.Overflow.HIDDEN, hexpand=True, vexpand=True)
        self.pages, self.tabs, self.deep = pages, tabs, deep
        self.t, self.leaving, self.way = 1.0, None, "tab"
        self.side, self.waiting = 1, []
        for page in pages.values():
            page.set_parent(self)
            page.set_child_visible(False)
        self.name = tabs[0]
        self.current = pages[self.name]
        self.current.set_child_visible(True)
        self.anim = Adw.SpringAnimation.new(self, 0, 1, Adw.SpringParams.new(1, 1, 260), Adw.CallbackAnimationTarget.new(self._tick))
        self.anim.set_epsilon(.0005)
        self.anim.connect("done", lambda _a: self._settle())

    def _place(self, name):
        return self.tabs.index(name) if name in self.tabs else 0

    def go(self, name):
        if name == self.name:
            return
        self.anim.pause()
        self._settle()
        pair = {name, self.name}
        self.way = "tab" if pair != {self.deep, self.tabs[0]} else "push" if name == self.deep else "pop"
        self.side = 1 if self._place(name) >= self._place(self.name) else -1
        self.leaving, self.name, self.current, self.t = self.current, name, self.pages[name], 0.0
        self.leaving.set_can_target(False)
        self.current.set_can_target(True)
        self.current.set_child_visible(True)
        self.queue_allocate()
        if self.get_mapped():
            self.anim.play()
        else:
            self._settle()

    def when_still(self, work):
        """Building a page takes longer than one frame, so it waits until the slide has practically arrived."""
        if self.leaving:
            self.waiting.append(work)
        else:
            work()

    def _release(self):
        waiting, self.waiting = self.waiting, []
        for work in waiting:
            GLib.idle_add(lambda work=work: work() and False)

    def _tick(self, value):
        self.t = value
        self.queue_allocate()
        if value > .992 and self.waiting:
            self._release()

    def _settle(self):
        if self.leaving:
            self.leaving.set_child_visible(False)
            self.leaving.set_opacity(1)
        self.leaving, self.t = None, 1.0
        self._release()
        self.current.set_opacity(1)
        self.queue_allocate()

    def do_measure(self, orientation, for_size):
        sizes = [p.measure(orientation, for_size)[:2] for p in self.pages.values()]
        return max(s[0] for s in sizes), max(s[1] for s in sizes), -1, -1

    def do_size_allocate(self, width, height, _baseline):
        t = self.t
        if self.way == "push":
            come, gone, light, fade = (1 - t) * width, -.3 * t * width, 1, 1 - 1.7 * t
        elif self.way == "pop":
            come, gone, light, fade = -.3 * (1 - t) * width, t * width, 1.7 * t - .7, 1
        else:
            come, gone, light, fade = self.side * (1 - t) * width, -self.side * t * width, 1, 1
        for page, x, seen in ((self.current, come, light), (self.leaving, gone, fade)):
            if page:
                page.set_opacity(min(1, max(0, seen)))
                page.allocate(width, height, -1, Gsk.Transform.new().translate(Graphene.Point().init(round(x), 0)))

    def do_snapshot(self, snapshot):
        for page in (self.leaving, self.current) if self.way != "pop" else (self.current, self.leaving):
            if page:
                self.snapshot_child(page, snapshot)
