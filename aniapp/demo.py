"""An invented catalogue for --demo and the tests: no network, no files."""
import json
import math
import time

from gi.repository import GLib

NAMES = (("Starwalker Aki", (0.95, .35, .45), (.35, .15, .55)), ("The Café at the End of the World", (.98, .7, .3), (.8, .3, .25)),
         ("Neon Kitsune", (.2, .75, .95), (.25, .15, .6)))
TITLES = ("Setting out", "The quiet harbour", "Rain over Mirae", "An old promise", "Sparks", "The long night", "Masks", "Coming home")
BASE = "https://aniworld.to/anime/demo-"


class DemoEngine:
    def __init__(self):
        self.jobs, self.watched, self.start_time = [], [], time.monotonic()
        self.settings = {"download_path": "/home/demo/Videos/Anime", "language": "German Dub", "provider": "VOE", "concurrency": 16, "retries": 4,
                         "bandwidth": "", "jobs": 2, "resume": True, "autosync_enabled": False, "autosync_interval": 30}
        self.files = [{"path": f"{NAMES[2][0]}/Season 1/{NAMES[2][0]} S01E{n:03}.mkv", "name": f"{NAMES[2][0]} S01E{n:03}.mkv",
                       "title": NAMES[2][0], "season": 1, "size": 412_000_000 + n * 9_000_000, "modified": n} for n in range(1, 7)]

    def start(self, ready, _failed):
        GLib.idle_add(ready)

    def dead(self):
        return False

    def stop(self):
        pass

    def picture(self, url, done):
        import cairo
        import io
        _, a, b = NAMES[int(url[-1])]
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 300, 440)
        cr = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 120, 440)
        g.add_color_stop_rgb(0, *a)
        g.add_color_stop_rgb(1, *b)
        cr.set_source(g)
        cr.paint()
        cr.set_source_rgba(1, 1, 1, .85)
        cr.arc(205, 125, 48, 0, 2 * math.pi)
        cr.fill()
        for i, shade in enumerate((.25, .4, .6)):
            cr.set_source_rgba(b[0] * .3, b[1] * .3, b[2] * .4, shade)
            cr.move_to(0, 440)
            for x in range(0, 301, 6):
                cr.line_to(x, 270 + i * 50 + 34 * math.sin(x / (40 + 9 * i) + i * 2))
            cr.line_to(300, 440)
            cr.fill()
        out = io.BytesIO()
        s.write_to_png(out)
        GLib.idle_add(lambda: done(out.getvalue()) and False)

    def cover(self, url, done, _wanted):
        self.picture(url, done)

    def call(self, method, path, done=None, fail=None, body=None, **query):
        def answer():
            try:
                result = self.answer(method, path, body or {}, query)
            except KeyError:
                if fail:
                    fail("Not found")
                return False
            if done:
                done(json.loads(json.dumps(result)))
            return False
        GLib.timeout_add(20, answer)

    def answer(self, method, path, body, query):
        if path == "/api/search":
            q = query["q"].lower()
            return {"hits": [{"title": n[0], "url": BASE + str(i), "description": None, "site": "AniWorld"} for i, n in enumerate(NAMES)
                             if q in n[0].lower()], "errors": []}
        if path == "/api/series":
            i = int(query["url"][-1])
            return {"series": {"title": NAMES[i][0], "title_clean": NAMES[i][0], "url": BASE + str(i), "site": "AniWorld", "year": "2026",
                               "poster": f"demo:{i}", "genres": ["Adventure", "Fantasy", "Drama"],
                               "description": "Aki mends star charts in a harbour town until one night an unknown light appears in the sky. "
                                              "With a rattling ship and a crew far too brave she follows the trail.",
                               "seasons": [{"url": f"{BASE}{i}/staffel-{s}", "number": s, "are_movies": False} for s in (1, 2)] +
                                          [{"url": f"{BASE}{i}/filme", "number": 0, "are_movies": True}]}}
        if path == "/api/season":
            both = ["German Dub", "German Sub"]
            return {"url": query["url"], "episodes": [{"number": n, "absolute": n, "title": t, "title_de": t, "title_en": "", "url": "",
                                                       "languages": both if n < 7 else both[1:]} for n, t in enumerate(TITLES, 1)]}
        if path == "/api/download":
            for n in body["episodes"]:
                self.jobs.append({"id": len(self.jobs) + 1, "title": NAMES[int(body["url"].split("demo-")[1][0])][0], "season": 1, "number": n,
                                  "label": f"S01E{n:03} {TITLES[n - 1]}", "state": "queued", "stage": "queued", "speed": 0, "percent": 0,
                                  "eta": 0, "bytes": 0, "path": None, "error": None, "language": body["language"], "provider": "VOE"})
            return {"queued": len(body["episodes"]), "skipped": []}
        if path == "/api/queue":
            self._work()
            count = {s: sum(j["state"] == s for j in self.jobs) for s in ("queued", "running", "done", "failed", "cancelled")}
            return {"counts": count, "speed": sum(j["speed"] for j in self.jobs), "jobs": self.jobs}
        if path == "/api/queue/clear":
            self.jobs = [j for j in self.jobs if j["state"] in ("queued", "running")]
        elif path.startswith("/api/queue/"):
            job = next(j for j in self.jobs if j["id"] == int(path.split("/")[3]))
            job.update(state="cancelled" if path.endswith("cancel") else "queued", percent=0, speed=0, error=None)
        if path == "/api/library":
            return {"root": "/home/demo", "files": self.files, "total_bytes": sum(f["size"] for f in self.files)}
        if path == "/api/settings":
            self.settings.update(body)
            return {"settings": self.settings, "languages": [{"label": x} for x in ("German Dub", "English Sub", "German Sub", "English Dub")],
                    "version": "demo"}
        if path == "/api/autosync/series":
            self.watched.append({"id": len(self.watched) + 1, "url": body["url"], "title": "", "enabled": True})
        elif path.startswith("/api/autosync/series/"):
            self.watched = [w for w in self.watched if w["id"] != int(path.split("/")[-1])]
        if path == "/api/autosync":
            self.settings.update(body)
            return {"enabled": self.settings["autosync_enabled"], "watched": self.watched}
        return {"ok": True}

    def _work(self):
        running = [j for j in self.jobs if j["state"] == "running"]
        for job in [j for j in self.jobs if j["state"] == "queued"][:self.settings["jobs"] - len(running)]:
            job.update(state="running", stage="VOE: downloading")
            running.append(job)
        for i, job in enumerate(running):
            job["percent"] = min(100, job["percent"] + 3 + i * 1.5)
            job.update(speed=18e6 + i * 5e6, eta=(100 - job["percent"]) / 2, bytes=job["percent"] * 4.2e6)
            if job["percent"] >= 100:
                job.update(state="done", stage="done", speed=0, path="/home/demo/demo.mkv")
