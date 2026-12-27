import os

from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

from .widgets import Icon, Pager, Poster, Ring, Selector, dress

V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL
END = Pango.EllipsizeMode.END
LANGUAGES = {"German Dub": "German", "German Sub": "German subtitles", "English Sub": "English subtitles", "English Dub": "English"}
SHORT = {"German Dub": "German", "German Sub": "Ger Sub", "English Sub": "Eng Sub", "English Dub": "English"}
STAGES = (("resolving", "Looking for the stream"), ("reading", "Reading the hosts"), ("downloading", "Downloading"), ("muxing", "Putting it together"),
          ("failed", "Trying the next host"), ("queued", "Waiting"), ("starting", "Starting"))


def label(text="", *css, **kw):
    kw.setdefault("xalign", 0)
    return Gtk.Label(label=text, css_classes=list(css), **kw)


def box(orientation, *children, spacing=0, css=(), **kw):
    b = Gtk.Box(orientation=orientation, spacing=spacing, css_classes=list(css), **kw)
    for c in children:
        b.append(c)
    return b


def button(text, css, action, **kw):
    b = Gtk.Button(label=text, css_classes=css.split(), **kw)
    b.connect("clicked", lambda _b: action())
    return b


def icon_button(icon, tip, action, css="round", size=21, weight=2.0):
    b = Gtk.Button(css_classes=css.split(), child=Icon(icon, size, weight), tooltip_text=tip, valign=Gtk.Align.CENTER)
    b.update_property([Gtk.AccessibleProperty.LABEL], [tip])
    b.connect("clicked", lambda _b: action())
    return b


class Action(Gtk.Button):
    """The one big button of a page: symbol and text. A new text fades in."""

    def __init__(self, icon, action):
        self.text = Gtk.Label()
        super().__init__(css_classes=["pill", "big"], child=box(H, Icon(icon, 21, 2.4), self.text, spacing=9, halign=Gtk.Align.CENTER))
        self.anim = Adw.TimedAnimation.new(self, .15, 1, 300, Adw.PropertyAnimationTarget.new(self.text, "opacity"))
        self.connect("clicked", lambda _b: action())

    def set_text(self, text):
        if text != self.text.get_label():
            self.text.set_label(text)
            self.anim.play()
            self.update_property([Gtk.AccessibleProperty.LABEL], [text])


def rise(widget, place=0):
    """Let a new widget float in, one after the other. The class goes again so that nothing replays later."""
    css = ["rise", f"wait{min(place, 11)}"]
    for c in css:
        widget.add_css_class(c)
    GLib.timeout_add(1100, lambda: [widget.remove_css_class(c) for c in css] and False)
    return widget


def bones(count, picture=False):
    """Grey shapes in the place of what is about to arrive."""
    rows = []
    for i in range(count):
        texts = box(V, Gtk.Box(css_classes=["bone"], width_request=190 - 34 * (i % 3), height_request=13, halign=Gtk.Align.START), spacing=8,
                    valign=Gtk.Align.CENTER, hexpand=True)
        if picture:
            texts.append(Gtk.Box(css_classes=["bone"], width_request=80, height_request=10, halign=Gtk.Align.START))
        lead = Gtk.Box(css_classes=["bone", "thumb" if picture else "dotbone"], valign=Gtk.Align.CENTER, width_request=48 if picture else 24,
                       height_request=68 if picture else 24)
        rows.append(box(H, lead, texts, css=["row", "bones"], spacing=14))
    return tile(rows)


def badge(icon, color):
    return box(H, Icon(icon, 19, 2.1), css=["badge", color], valign=Gtk.Align.CENTER)


def mark(widget, css, on):
    (widget.add_css_class if on else widget.remove_css_class)(css)


def row(title, sub="", control=None, lead=None):
    r = box(H, spacing=13, css=["row"])
    if lead:
        r.append(lead)
    texts = box(V, label(title, "title", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=2, ellipsize=END), hexpand=True,
                valign=Gtk.Align.CENTER, spacing=1)
    if sub:
        texts.append(label(sub, "sub", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR))
    r.append(texts)
    if control:
        control.set_valign(Gtk.Align.CENTER)
        control.update_property([Gtk.AccessibleProperty.LABEL], [title])
        r.append(control)
    return r


def tap(child, action, *css):
    b = Gtk.Button(css_classes=["rowbutton", *css], child=child)
    b.connect("clicked", lambda _b: action())
    return b


def tile(rows):
    t = box(V, css=["tile"], overflow=Gtk.Overflow.HIDDEN)
    for i, r in enumerate(rows):
        if i:
            t.append(Gtk.Box(css_classes=["sep"]))
        t.append(r)
    return t


def list_children(b):
    found, c = [], b.get_first_child()
    while c:
        found.append(c)
        c = c.get_next_sibling()
    return found


def clear(b):
    while c := b.get_first_child():
        b.remove(c)


def empty(icon, color, title, note, *more):
    return box(V, box(H, badge(icon, color), halign=Gtk.Align.CENTER), label(title, "empty-title", xalign=.5, wrap=True, justify=Gtk.Justification.CENTER),
               label(note, "hero-sub", xalign=.5, wrap=True, justify=Gtk.Justification.CENTER), *more, spacing=8, margin_top=70,
               margin_start=14, margin_end=14)


def size(n):
    for unit in ("B", "KB", "MB"):
        if n < 1000:
            return f"{n:.0f} {unit}"
        n /= 1000
    return f"{n:.1f} GB"


def duration(s):
    s = int(s)
    return f"{s} s" if s < 60 else f"{s // 60} min" if s < 3600 else f"{s // 3600} h {s % 3600 // 60} min"


def episodes(n):
    return "1 episode" if n == 1 else f"{n} episodes"


def season_name(season):
    return "Movies" if season["are_movies"] else "Specials" if season["number"] == 0 else f"Season {season['number']}"


def stage(job):
    if job["state"] == "queued":
        return "Waiting"
    text = job["stage"].lower()
    return next((words for word, words in STAGES if word in text), job["stage"])


def load_texture(data, limit=700):
    try:
        loader = GdkPixbuf.PixbufLoader()
        loader.connect("size-prepared", lambda l, w, h: l.set_size(*(max(1, int(v * min(1, limit / max(w, h)))) for v in (w, h))))
        loader.write(data)
        loader.close()
        return Gdk.Texture.new_for_pixbuf(loader.get_pixbuf())
    except GLib.Error:
        return None


class Page(Gtk.ScrolledWindow):
    def __init__(self, window, top=10):
        self.body = box(V, spacing=14, margin_start=20, margin_end=20, margin_bottom=28, margin_top=top)
        super().__init__(hscrollbar_policy=Gtk.PolicyType.NEVER, child=Adw.Clamp(maximum_size=560, child=self.body), margin_top=52)      # below the bar
        self.window, self.engine = window, window.engine
        self.get_vadjustment().connect("value-changed", lambda *_: window.edge())


class SearchPage(Page):
    def __init__(self, window):
        super().__init__(window)
        self.turn, self.wait, self.site = 0, 0, "all"
        self.entry = Gtk.Text(placeholder_text="Series, movie or link", hexpand=True)
        self.entry.connect("activate", lambda _e: self.search())
        self.entry.connect("changed", lambda _e: self.typed())
        self.sites = Selector(self.pick_site, 34, "look")
        self.sites.fill([("all", "All", None), ("aniworld", "AniWorld", None), ("sto", "SerienStream", None)])
        self.sites.select("all", False)
        self.results = box(V, spacing=8)
        for w in (label("Search", "large-title"), box(H, Icon("search", 20, 2.2), self.entry, css=["search"], spacing=11), self.sites, self.results):
            self.body.append(w)
        self.idle()

    def show(self, *widgets):
        clear(self.results)
        for w in widgets:
            self.results.append(rise(w))

    def idle(self):
        recent = self.window.app.settings["recent"]
        if recent:
            self.show(label("Seen lately", "group-title"), self.rows(recent))
        else:
            self.show(empty("search", "blue", "What do you want to watch?", "Search for a title or paste a link from AniWorld or SerienStream."))

    def rows(self, hits):
        turn, rows = self.turn, []
        for i, h in enumerate(hits):
            cover = Poster(48, 68, "thumb")
            site = "SerienStream" if h["site"] == "SerienStream" else "AniWorld"
            rows.append(rise(tap(row(h["title"], site, box(H, Icon("chevron", 17, 2.4), css=["more"]), cover),
                                 lambda h=h: self.window.open_series(h["url"])), i))
            self.engine.cover(h["url"], lambda data, cover=cover: cover.set_texture(load_texture(data, 240)), lambda: turn == self.turn)
        return tile(rows)

    def pick_site(self, site):
        self.site = site
        self.search()

    def typed(self):
        """Search by itself once the typing pauses."""
        if self.wait:
            GLib.source_remove(self.wait)
        self.wait = GLib.timeout_add(550, self.search)

    def search(self):
        if self.wait:
            GLib.source_remove(self.wait)
            self.wait = 0
        text = self.entry.get_text().strip()
        self.turn += 1
        turn = self.turn
        if "aniworld.to/" in text or "serienstream." in text:
            self.window.open_series(text)
            return False
        if len(text.encode()) < 2:
            self.idle()
            return False
        self.show(bones(4, True))
        self.engine.call("GET", "/api/search", lambda a: turn == self.turn and self.found(text, a),
                         lambda e: turn == self.turn and self.show(empty("info", "red", "The search failed", e, self.again())), q=text, site=self.site)
        return False

    def again(self):
        return button("Try again", "pill", self.search, halign=Gtk.Align.CENTER, margin_top=12)

    def found(self, text, answer):
        hits, errors = answer["hits"], "\n".join(answer.get("errors", []))
        if hits:
            self.show(self.rows(hits), *([label(errors, "group-note", wrap=True)] if errors else []))
        elif errors:
            self.show(empty("info", "red", "The search failed", errors, self.again()))
        else:
            self.show(empty("search", "gray", "Nothing found", f"There is no match for “{text}”."))


class SeriesPage(Page):
    def __init__(self, window):
        super().__init__(window)
        self.turn, self.url, self.series, self.season, self.list = 0, None, None, None, []
        self.picked, self.language, self.watch, self.quiet = set(), None, None, False
        self.back = Gtk.Button(css_classes=["ghost", "back"], child=box(H, Icon("back", 18, 2.6), label("Search"), spacing=4), halign=Gtk.Align.START)
        self.back.connect("clicked", lambda _b: window.close_series())
        self.content = box(V, spacing=14)
        self.body.append(self.back)
        self.body.append(self.content)

    def load(self, url):
        self.turn += 1
        turn, self.url, self.series = self.turn, url, None
        self.get_vadjustment().set_value(0)
        clear(self.content)
        self.content.append(box(H, Gtk.Box(css_classes=["bone", "poster"], width_request=176, height_request=254), css=["bones"], halign=Gtk.Align.CENTER))
        self.content.append(box(V, Gtk.Box(css_classes=["bone"], width_request=230, height_request=22), css=["bones"], halign=Gtk.Align.CENTER))
        self.content.append(bones(5))
        self.engine.call("GET", "/api/series", lambda a: self.window.views.when_still(lambda: turn == self.turn and self.fill(a["series"])),
                         lambda e: turn == self.turn and self.failed(e), url=url)

    def failed(self, text):
        clear(self.content)
        self.content.append(empty("info", "red", "That did not work", text,
                                  button("Try again", "pill", lambda: self.load(self.url), halign=Gtk.Align.CENTER, margin_top=12)))

    def fill(self, series):
        self.series, turn = series, self.turn
        self.window.remember(series)
        clear(self.content)
        self.poster = Poster(176, 254, "poster")
        title = series["title_clean"] or series["title"]
        facts = " · ".join([x for x in (series.get("year"), *series["genres"][:3]) if x])
        self.content.append(box(H, self.poster, css=["postershadow"], halign=Gtk.Align.CENTER))
        self.content.append(box(V, label(title, "series-title", xalign=.5, wrap=True, justify=Gtk.Justification.CENTER),
                                label(facts, "hero-sub", xalign=.5, wrap=True, justify=Gtk.Justification.CENTER), spacing=4))
        if series.get("description"):
            about = label(series["description"], "about", wrap=True, lines=3, ellipsize=END)
            more = tap(about, lambda: about.set_lines(3 if about.get_lines() < 0 else -1))
            more.set_tooltip_text("Show the whole text")
            self.content.append(more)
        if series.get("poster"):
            self.engine.picture(series["poster"], lambda data: turn == self.turn and self.paint(data))
        self.seasons = {}
        chips = box(H, spacing=8, css=["chips"])
        for s in series["seasons"]:
            b = button(season_name(s), "chip", lambda s=s: self.pick_season(s))
            self.seasons[s["url"]] = b
            chips.append(b)
        self.content.append(Gtk.ScrolledWindow(vscrollbar_policy=Gtk.PolicyType.NEVER, hscrollbar_policy=Gtk.PolicyType.EXTERNAL, child=chips,
                                               css_classes=["chiprow"]))
        self.tracks = Selector(self.pick_language, 40, "look")
        self.tracks.set_visible(False)
        self.go = Action("download", self.download)
        self.all = button("", "ghost", self.toggle_all, halign=Gtk.Align.END, valign=Gtk.Align.CENTER)
        self.heading = label("", "group-title", hexpand=True)
        self.episodes = box(V)
        switch = Gtk.Switch()
        self.watch_switch = switch
        switch.connect("notify::active", lambda *_: self.quiet or self.toggle_watch())
        for i, w in enumerate(list_children(self.content)):
            rise(w, i)
        for w in (self.tracks, self.go, box(H, self.heading, self.all), self.episodes,
                  tile([row("Get new episodes automatically", "Loads missing episodes of the newest season, at most 5 at a time", switch, badge("cycle", "green"))])):
            self.content.append(w)
        self.engine.call("GET", "/api/autosync", lambda a: turn == self.turn and self.show_watch(a))
        if series["seasons"]:
            first = next((s for s in series["seasons"] if not s["are_movies"] and s["number"] > 0), series["seasons"][0])
            self.pick_season(first)
        else:
            self.go.set_visible(False)
            self.episodes.append(label("No seasons are listed for this series.", "group-note", wrap=True))

    def paint(self, data):
        self.poster.set_texture(load_texture(data))

    def show_watch(self, answer):
        key = self.series["url"].rstrip("/")
        self.watch = next((w for w in answer["watched"] if w["url"].rstrip("/") == key), None)
        self.quiet = True
        self.watch_switch.set_active(bool(self.watch and self.watch["enabled"] and answer["enabled"]))
        self.quiet = False

    def toggle_watch(self):
        turn, on = self.turn, self.watch_switch.get_active()

        def refresh(*_):
            self.engine.call("GET", "/api/autosync", lambda a: turn == self.turn and self.show_watch(a))

        def left(answer):
            """Without any marked series there is nothing to stay in the background for."""
            if answer["enabled"] and not answer["watched"]:
                self.window.save("autosync_enabled", False, refresh)
            else:
                refresh()

        def fail(text):
            self.window.toast(text)
            refresh()
        if not on:
            if self.watch:
                self.engine.call("DELETE", f"/api/autosync/series/{self.watch['id']}",
                                 lambda _a: self.engine.call("GET", "/api/autosync", left, fail), fail)
        elif self.watch and not self.watch["enabled"]:
            self.engine.call("POST", f"/api/autosync/series/{self.watch['id']}/toggle", lambda _a: self.enable_sync(refresh, fail), fail)
        else:
            self.engine.call("POST", "/api/autosync/series", lambda _a: self.enable_sync(refresh, fail), fail, {"url": self.series["url"]})

    def enable_sync(self, done, fail):
        def saved(_a):
            self.window.options["autosync_enabled"] = True
            done()
        self.engine.call("PUT", "/api/autosync", saved, fail, {"autosync_enabled": True})

    def pick_season(self, season):
        self.season, turn = season, self.turn
        for url, b in self.seasons.items():
            mark(b, "on", url == season["url"])
        self.list, self.picked = [], set()
        clear(self.episodes)
        self.heading.set_label("")
        self.all.set_visible(False)
        self.go.set_sensitive(False)
        self.go.set_text("Loading the episodes …")
        self.episodes.append(bones(6))

        def current():
            return turn == self.turn and season is self.season

        def failed(text):
            self.go.set_text("Not available")
            clear(self.episodes)
            self.episodes.append(tile([row("Could not load the season", text, button("Again", "chip", lambda: self.pick_season(season)))]))
        self.engine.call("GET", "/api/season", lambda a: current() and self.fill_season(a["episodes"]), lambda e: current() and failed(e), url=season["url"])

    def fill_season(self, found):
        self.list = found
        offered = [x for x in LANGUAGES if any(x in e["languages"] for e in found)]
        wish = self.language or self.window.options.get("language")
        self.track = wish if wish in offered or not offered else offered[0]
        self.tracks.fill([(x, SHORT[x], None) for x in offered])
        self.tracks.set_visible(bool(offered))
        self.rows = {}
        rows = []
        clear(self.episodes)
        for i, e in enumerate(found):
            title = e.get("title_de") or e.get("title_en") or e["title"] or f"Episode {e['number']}"
            r = tap(box(H, label(str(e["absolute"]), "epnumber", width_chars=3, xalign=.5),
                        label(title, "title", hexpand=True, ellipsize=END), box(H, Icon("check", 16, 3), css=["tick"], valign=Gtk.Align.CENTER),
                        spacing=11, css=["row"]), lambda n=e["number"]: self.toggle(n))
            r.set_tooltip_text(title)
            self.rows[e["number"]] = r
            rows.append(rise(r, i) if i < 12 else r)
        if rows:
            self.episodes.append(tile(rows))
        self.refresh()

    def available(self):
        return [e["number"] for e in self.list if not e["languages"] or self.track in e["languages"]]

    def pick_language(self, language):
        self.language = self.track = language
        self.picked &= set(self.available())
        self.refresh()

    def toggle(self, number):
        self.picked ^= {number}
        self.refresh()

    def toggle_all(self):
        self.picked = set() if self.picked else set(self.available())
        self.refresh()

    def refresh(self):
        can = self.available()
        self.tracks.select(self.track)
        for n, r in self.rows.items():
            mark(r, "on", n in self.picked)
            mark(r, "missing", n not in can)
            r.set_sensitive(n in can)
        self.heading.set_label(episodes(len(self.list)))
        self.all.set_visible(bool(can))
        self.all.set_label("Select none" if self.picked else "Select all")
        self.go.set_sensitive(bool(can))
        self.go.set_text(f"Load {episodes(len(self.picked))}" if self.picked else
                          f"Load {season_name(self.season).lower()} · {episodes(len(can))}" if can else "No episode available")

    def download(self):
        wanted = sorted(self.picked or self.available())
        self.go.set_sensitive(False)
        turn = self.turn

        def done(answer):
            self.window.toast(f"{episodes(answer['queued'])} in the queue")
            self.window.poll()
            if turn == self.turn:
                self.picked = set()
                self.refresh()

        def fail(text):
            self.window.toast(text)
            if turn == self.turn:
                self.refresh()
        self.engine.call("POST", "/api/download", done, fail, {"url": self.season["url"], "episodes": wanted, "language": self.track})


class JobRow(Gtk.Box):
    def __init__(self, page, job):
        super().__init__(spacing=13, css_classes=["row"])
        act = page.act
        self.ring = Ring()
        self.sign = Icon("check", 24, 2.6)
        self.sign.set_size_request(52, 52)
        self.lead = Gtk.Stack(valign=Gtk.Align.CENTER, transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.lead.add_named(self.ring, "ring")
        self.lead.add_named(self.sign, "sign")
        self.title = label(job["title"], "title", ellipsize=END)
        self.sub = label("", "sub", ellipsize=END)
        self.note = label("", "sub", wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, lines=3, ellipsize=END)
        self.stop = icon_button("close", "Cancel", lambda: act("cancel", job["id"]), "small", 17, 2.4)
        self.again = icon_button("cycle", "Try again", lambda: act("retry", job["id"]), "small", 18)
        self.play = icon_button("play", "Play", lambda: page.window.play(self.path), "small play", 18)
        self.path = None
        for w in (self.lead, box(V, self.title, self.sub, self.note, hexpand=True, valign=Gtk.Align.CENTER, spacing=1), self.stop, self.again, self.play):
            self.append(w)

    def update(self, job):
        state, self.path = job["state"], job["path"]
        live = state in ("running", "queued")
        self.lead.set_visible_child_name("ring" if live else "sign")
        self.ring.update(job["percent"] if live else 0)
        if not live:
            self.sign.set_name_({"done": "check", "failed": "info"}.get(state, "off"))
            self.sign.set_css_classes({"done": ["good"], "failed": ["bad"]}.get(state, ["more"]))
        self.sub.set_label(job["label"])
        self.sub.set_tooltip_text(job["label"])
        if state == "running" and job["speed"] > 0:
            note = f"{size(job['speed'])}/s" + (f" · {duration(job['eta'])} left" if job["eta"] >= 1 else "")
        else:
            note = stage(job) if live else {"done": "Done", "failed": job["error"] or "Failed"}.get(state, "Cancelled")
        self.note.set_label(note)
        self.note.set_tooltip_text(note)
        self.stop.set_visible(live)
        self.again.set_visible(state in ("failed", "cancelled"))
        self.play.set_visible(state == "done" and bool(self.path))


class QueuePage(Page):
    def __init__(self, window):
        super().__init__(window)
        self.ids, self.rows = None, {}
        self.speed = label("", "speed", xalign=.5)
        self.summary = label("", "hero-sub", xalign=.5)
        self.head = box(V, self.speed, self.summary, css=["tile", "pad"], spacing=2)
        self.groups = box(V, spacing=8)
        self.body.append(label("Downloads", "large-title"))
        self.body.append(self.head)
        self.body.append(self.groups)
        self.update({"jobs": [], "speed": 0, "counts": {"queued": 0, "running": 0}})

    def act(self, what, number):
        self.engine.call("POST", f"/api/queue/{number}/{what}", lambda _a: self.window.poll(), self.window.toast)

    def update(self, queue):
        jobs, counts = queue["jobs"], queue["counts"]
        live = [j for j in jobs if j["state"] == "running"] + [j for j in jobs if j["state"] == "queued"]
        rest = [j for j in reversed(jobs) if j["state"] not in ("running", "queued")]
        self.head.set_visible(bool(live))
        self.speed.set_label(f"{size(queue['speed'])}/s")
        self.summary.set_label(f"{counts['running']} running · {counts['queued']} waiting")
        ids = ([j["id"] for j in live], [j["id"] for j in rest])
        if ids != self.ids:
            self.ids = ids
            for r in self.rows.values():
                if r.get_parent():
                    r.get_parent().remove(r)
            clear(self.groups)
            self.rows = {j["id"]: self.rows.get(j["id"]) or rise(JobRow(self, j), i) for i, j in enumerate(jobs)}
            if live:
                self.groups.append(tile([self.rows[j["id"]] for j in live]))
            if rest:
                self.groups.append(box(H, label("Finished", "group-title", hexpand=True), button("Clear", "ghost", self.tidy, valign=Gtk.Align.CENTER)))
                self.groups.append(tile([self.rows[j["id"]] for j in rest]))
            if not jobs:
                self.groups.append(rise(empty("download", "green", "No downloads", "Pick a series, its episodes then show up here.")))
        for j in jobs:
            self.rows[j["id"]].update(j)

    def tidy(self):
        self.engine.call("POST", "/api/queue/clear", lambda _a: self.window.poll(), self.window.toast)


class LibraryPage(Page):
    def __init__(self, window):
        super().__init__(window)
        self.root, self.shown = "", None
        self.note = label("", "hero-sub", margin_start=4)
        self.list = box(V)
        self.body.append(box(V, label("Library", "large-title"), self.note, spacing=2))
        self.body.append(self.list)

    def load(self):
        self.engine.call("GET", "/api/library", self.fill, self.window.toast)

    def fill(self, library):
        self.root = library["root"]
        if library["files"] == self.shown:
            return
        self.shown, groups = library["files"], {}
        for f in library["files"]:
            groups.setdefault(f["title"] if "/" in f["path"] else "Single files", []).append(f)
        self.note.set_label(f"{len(library['files'])} videos · {size(library['total_bytes'])}" if groups else "")
        clear(self.list)
        if not groups:
            self.list.append(empty("film", "blue", "Nothing here yet", f"Finished episodes go to {library['root']}."))
            return
        self.list.append(tile([rise(tap(row(name, f"{len(files)} {'video' if len(files) == 1 else 'videos'} · {size(sum(f['size'] for f in files))}",
                                       box(H, Icon("chevron", 17, 2.4), css=["more"]), badge("folder", "blue")),
                                   lambda name=name, files=files: self.open(name, files)), i) for i, (name, files) in enumerate(groups.items())]))

    def open(self, name, files):
        rows = []
        for f in sorted(files, key=lambda f: f["path"].lower()):
            path = os.path.join(self.root, f["path"])
            short = os.path.splitext(f["name"])[0]
            short = short[len(name.split(" (")[0]):].strip(" -") if short.startswith(name.split(" (")[0]) else short
            r = row(short or f["name"], size(f["size"]))
            r.append(icon_button("trash", "Move to the bin", lambda path=path, n=f["name"]: self.ask_trash(path, n), "small danger", 17))
            r.append(icon_button("play", "Play", lambda path=path: self.window.play(path), "small play", 18))
            rows.append(r)
        self.window.open_sheet(name, tile(rows))

    def ask_trash(self, path, name):
        ask = Adw.AlertDialog(heading="Move to the bin?", body=name)
        ask.add_css_class("alert")
        ask.add_response("no", "Keep")
        ask.add_response("yes", "Move")
        ask.set_response_appearance("yes", Adw.ResponseAppearance.DESTRUCTIVE)
        ask.connect("response", lambda _d, answer: answer == "yes" and self.trash(path))
        ask.present(self.window)

    def trash(self, path):
        try:
            Gio.File.new_for_path(path).trash(None)
        except GLib.Error as e:
            self.window.toast(e.message)
            return
        if self.window.sheet:
            self.window.sheet.close()
        self.load()


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="AniWorld", css_classes=["ani"])
        self.set_size_request(480, 560)
        monitors = Gdk.Display.get_default().get_monitors()
        room = min((monitors.get_item(i).get_geometry().height for i in range(monitors.get_n_items())), default=1000)
        self.set_default_size(540, max(560, min(900, room - 110)))
        self.app, self.engine, self.sheet = app, app.engine, None
        self.options, self.languages, self.live, self.finished = {}, list(LANGUAGES), 0, None
        self.asking, self.restarts, self.in_series, self.view = False, 0, False, "search"

        self.tabs = Selector(self.go, 34, "look")
        self.tabs.set_size_request(284, -1)
        self.tabs.set_valign(Gtk.Align.CENTER)
        self.tabs.fill([("search", "Search", None), ("queue", "Downloads", None), ("library", "Library", None)])
        self.tabs.select("search", False)
        self.bar = Gtk.CenterBox(css_classes=["bar"], start_widget=icon_button("sliders", "Settings", self.show_settings, "round", 19), center_widget=self.tabs,
                                 end_widget=Gtk.WindowControls(side=Gtk.PackType.END, valign=Gtk.Align.CENTER))
        self.pages = {"search": SearchPage(self), "series": SeriesPage(self), "queue": QueuePage(self), "library": LibraryPage(self)}
        self.views = Pager(self.pages, ("search", "queue", "library"), "series")
        over = Gtk.Overlay(child=self.views)
        over.add_overlay(Gtk.WindowHandle(valign=Gtk.Align.START, child=self.bar))
        self.toasts = Adw.ToastOverlay(child=over)
        self.set_content(self.toasts)
        mouse = Gtk.GestureClick(button=8)          # the back button of the mouse
        mouse.connect("pressed", lambda *_: self.in_series and self.view == "search" and self.close_series())
        self.add_controller(mouse)

        style = Adw.StyleManager.get_default()
        style.connect("notify::dark", lambda *_: dress(self))
        dress(self)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.key)
        self.add_controller(keys)
        self.connect("close-request", self.closing)
        self.pages["search"].entry.grab_focus()
        self.engine.start(self.ready, self.broken)
        GLib.timeout_add(700, self.tick)

    # engine
    def ready(self):
        def got(answer):
            self.options = answer["settings"]
            self.languages = [x["label"] for x in answer["languages"]]
        self.engine.call("GET", "/api/settings", got, self.toast)
        self.poll()

    def broken(self, text):
        ask = Adw.AlertDialog(heading="The downloader does not start", body=text)
        ask.add_css_class("alert")
        ask.add_response("ok", "OK")
        ask.present(self)

    def tick(self):
        if self.engine.dead():
            if self.restarts < 3:
                self.restarts += 1
                self.asking = False
                self.toast("The downloader stopped and is starting again")
                self.engine.start(self.ready, self.broken)
        elif getattr(self.engine, "base", True):
            self.poll()
        return True

    def poll(self):
        if self.asking:
            return
        self.asking = True

        def fail(_text):
            self.asking = False
        self.engine.call("GET", "/api/queue", self.queue, fail)

    def queue(self, queue):
        self.asking = False
        self.pages["queue"].update(queue)
        counts = queue["counts"]
        before, self.live = self.live, counts["running"] + counts["queued"]
        done = {j["id"] for j in queue["jobs"] if j["state"] == "done"}
        if self.finished is not None and done - self.finished and self.view == "library":
            self.pages["library"].load()
        self.finished = done
        if before and not self.live:
            if not self.is_active():
                bad = counts["failed"]
                self.app.tell("Downloads finished", f"{episodes(len(done))} done" + (f", {bad} failed" if bad else ""))
            if not self.get_visible() and not self.options.get("autosync_enabled"):
                self.app.quit()

    # navigation
    def go(self, view):
        self.view = view
        self.tabs.select(view)
        self.views.go("series" if view == "search" and self.in_series else view)
        if view == "library":
            self.pages["library"].load()
        self.edge()

    def open_series(self, url):
        self.in_series = True
        self.go("search")
        self.pages["series"].load(url)

    def close_series(self):
        self.in_series = False
        self.pages["series"].turn += 1
        page = self.pages["search"]
        if len(page.entry.get_text().strip()) < 2 or "://" in page.entry.get_text():
            page.idle()
        self.go("search")

    def remember(self, series):
        item = {"title": series["title_clean"] or series["title"], "url": series["url"], "site": series["site"]}
        self.app.settings.put("recent", [item] + [r for r in self.app.settings["recent"] if r.get("url") != item["url"]][:7])

    def edge(self):
        page = self.views.current if hasattr(self, "views") else None
        if page:
            mark(self.bar, "under", page.get_vadjustment().get_value() > 4)

    def play(self, path):
        def opened(launcher, result):
            try:
                launcher.launch_finish(result)
            except GLib.Error as e:
                self.toast(e.message)
        if not os.path.exists(path):
            self.toast("This file is not there any more")
            return
        Gtk.FileLauncher.new(Gio.File.new_for_path(path)).launch(self, None, opened)

    # sheets
    def open_sheet(self, title, *children):
        if self.sheet:
            self.sheet.force_close()
        body = box(V, Gtk.Box(css_classes=["grabber"], halign=Gtk.Align.CENTER), label(title, "sheet-title", xalign=.5, ellipsize=END), *children,
                   css=["sheetbody"], spacing=12)
        sheet = Adw.Dialog(title=title, content_width=460, presentation_mode=Adw.DialogPresentationMode.BOTTOM_SHEET,
                           child=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, child=body,
                                                    css_classes=["sheetscroll"], overflow=Gtk.Overflow.HIDDEN))
        self.sheet = sheet

        def closed(_s):
            if self.sheet is sheet:
                self.sheet = None
        sheet.connect("closed", closed)
        sheet.present(self)

    def save(self, key, value, after=None):
        def saved(answer):
            self.options = answer["settings"]
            if after:
                after()
        self.engine.call("PUT", "/api/settings", saved, self.toast, {key: value})

    def show_settings(self):
        o = self.options
        if not o:
            self.toast("The downloader is still starting")
            return

        def choice(values, names, now, pick):
            d = Gtk.DropDown.new_from_strings(names)
            d.set_selected(values.index(now) if now in values else 0)
            d.connect("notify::selected", lambda *_: pick(values[d.get_selected()]))
            return d

        folder = row("Folder", o["download_path"], box(H, Icon("chevron", 17, 2.4), css=["more"]), badge("folder", "blue"))
        home = os.path.expanduser("~")
        path_label = folder.get_first_child().get_next_sibling().get_last_child()
        path_label.set_label(o["download_path"].replace(home, "~", 1))

        def pick_folder():
            def picked(dialog, result):
                try:
                    path = dialog.select_folder_finish(result).get_path()
                except GLib.Error:
                    return
                if path:
                    self.save("download_path", path, lambda: path_label.set_label(path.replace(home, "~", 1)))
            dialog = Gtk.FileDialog(title="Choose a folder")
            if os.path.isdir(o["download_path"]):
                dialog.set_initial_folder(Gio.File.new_for_path(o["download_path"]))
            dialog.select_folder(self, None, picked)

        jobs = list(range(1, 7))
        limits = ["", "2M", "5M", "10M", "25M"]
        if o["bandwidth"] not in limits:
            limits.append(o["bandwidth"])
        if o["jobs"] not in jobs:
            jobs.append(o["jobs"])
        sync = Gtk.Switch(active=o["autosync_enabled"])
        sync.connect("notify::active", lambda *_: self.save("autosync_enabled", sync.get_active()))
        look = Selector(self.app.set_appearance, 34, "look")
        look.fill([("glass", "Glass", None), ("auto", "Auto", None), ("light", "Light", None), ("dark", "Dark", None)])
        look.select(self.app.settings["look"], False)
        self.open_sheet(
            "Settings", look,
            tile([tap(folder, pick_folder),
                  row("Language", "", choice(self.languages, [LANGUAGES.get(x, x) for x in self.languages], o["language"],
                                            lambda v: self.save("language", v)), badge("speech", "green")),
                  row("At the same time", "", choice(jobs, [episodes(n) for n in jobs], o["jobs"], lambda v: self.save("jobs", v)), badge("stack", "orange")),
                  row("Speed limit", "", choice(limits, ["None" if not x else x.replace("M", " MB/s").replace("k", " KB/s") for x in limits], o["bandwidth"],
                                               lambda v: self.save("bandwidth", v)), badge("timer", "pink"))]),
            tile([row("Download automatically", "Looks every " + duration(o["autosync_interval"] * 60) + " for new episodes of the series you marked for it. "
                      "The app then stays in the background after closing.", sync, badge("cycle", "teal"))]))

    # window
    def closing(self, _w):
        """Running downloads finish in the background, then the app ends by itself."""
        if self.live or self.options.get("autosync_enabled"):
            self.set_visible(False)
            if self.live:
                self.app.tell("Still downloading in the background", f"{episodes(self.live)} left. Open the app to see how far it is.")
            return True
        self.app.quit()
        return False

    def zoom(self):
        self.unmaximize() if self.is_maximized() else self.maximize()

    def key(self, _c, key, _code, mods):
        ctrl = mods & Gdk.ModifierType.CONTROL_MASK
        if key == Gdk.KEY_Escape and self.view == "search" and self.in_series:
            self.close_series()
        elif ctrl and key == Gdk.KEY_w:
            self.close()
        elif ctrl and key == Gdk.KEY_q:
            self.app.quit()
        elif ctrl and key == Gdk.KEY_f:
            if self.in_series:
                self.close_series()
            self.go("search")
            self.pages["search"].entry.grab_focus()
        elif ctrl and key in (Gdk.KEY_1, Gdk.KEY_2, Gdk.KEY_3):
            self.go(("search", "queue", "library")[key - Gdk.KEY_1])
        else:
            return False
        return True

    def toast(self, text):
        self.toasts.dismiss_all()
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(text), timeout=4))
