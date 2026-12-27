"""Runs the downloader core as a private local server and talks to its JSON API without blocking the window."""
import ctypes
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import threading
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib import error, parse, request

from gi.repository import GLib

HERE = os.path.dirname(os.path.abspath(__file__))
PLACES = (os.environ.get("ANIWORLD_CORE_BIN", ""), os.path.join(HERE, "..", "core"),
          os.path.join(HERE, "..", "core", "target", "x86_64-unknown-linux-musl", "release", "aniworld-core"),
          os.path.join(HERE, "..", "core", "target", "release", "aniworld-core"))
_libc = ctypes.CDLL(None)
_open = request.build_opener(request.ProxyHandler({})).open       # the engine is local, never ask a proxy for it


class ApiError(Exception):
    pass


def find_engine():
    return next((os.path.realpath(p) for p in PLACES if p and os.path.isfile(p) and os.access(p, os.X_OK)), None)


def state_file():
    """Settings and watch list of the downloader. Up to 0.1.0 they belonged to aniworld-rs, that file is taken over once."""
    config = GLib.get_user_config_dir()
    path, old = os.path.join(config, "aniworld-app", "downloads.json"), os.path.join(config, "aniworld-rs", "web.json")
    if not os.path.exists(path) and os.path.isfile(old):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copyfile(old, path + ".tmp")
        os.replace(path + ".tmp", path)
    return path


def _tied():
    """The engine never outlives the app, not even after a crash."""
    _libc.prctl(1, signal.SIGTERM)


class Engine:
    def __init__(self):
        self.process, self.base, self.last = None, None, deque(maxlen=12)
        self.pool, self.pictures = ThreadPoolExecutor(5, "api"), ThreadPoolExecutor(3, "picture")

    def start(self, ready, failed):
        binary = find_engine()
        if not binary:
            GLib.idle_add(failed, "The downloader was not found. Please run install.sh again.")
            return
        self.base = None
        self.last.clear()
        self.process = subprocess.Popen([binary, "web", "--port", "0"], cwd=os.path.expanduser("~"), text=True,
                                        env={"ANIWORLD_WEB_STATE": state_file(), **os.environ},
                                        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, preexec_fn=_tied)
        threading.Thread(target=self._listen, args=(self.process, ready, failed), daemon=True).start()

    def _listen(self, process, ready, failed):
        up = False
        for line in process.stdout:
            self.last.append(line.strip())
            found = None if up else re.search(r"http://127\.0\.0\.1:\d+", line)
            if found:
                self.base, up = found.group(0), True
                GLib.idle_add(ready)
        if not up:
            GLib.idle_add(failed, "\n".join(self.last) or "The downloader could not be started.")

    def dead(self):
        return self.process is not None and self.process.poll() is not None

    def stop(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(2)
            except subprocess.TimeoutExpired:
                self.process.kill()
        for pool in (self.pool, self.pictures):
            pool.shutdown(wait=False, cancel_futures=True)

    def fetch(self, method, path, body=None, timeout=120, **query):
        if not self.base:
            raise ApiError("The downloader is still starting.")
        url = self.base + path + ("?" + parse.urlencode(query) if query else "")
        data = json.dumps(body if body is not None else {}).encode() if method != "GET" else None
        req = request.Request(url, data, {"Content-Type": "application/json"}, method=method)
        try:
            with _open(req, timeout=timeout) as answer:
                return answer.read()
        except error.HTTPError as e:
            try:
                text = json.loads(e.read())["error"]
            except (ValueError, KeyError, TypeError):
                text = f"Error {e.code}"
            raise ApiError(text) from None
        except OSError as e:
            raise ApiError(f"The downloader does not answer ({e})") from None

    def _run(self, pool, work, done, fail):
        def job():
            try:
                result = work()
            except (ApiError, ValueError) as e:
                if fail:
                    GLib.idle_add(lambda text=str(e): fail(text) and False)
                return
            if done:
                GLib.idle_add(lambda: done(result) and False)
        try:
            pool.submit(job)
        except RuntimeError:        # already shutting down
            pass

    def call(self, method, path, done=None, fail=None, body=None, **query):
        self._run(self.pool, lambda: json.loads(self.fetch(method, path, body, **query)), done, fail)

    def picture(self, url, done):
        self._run(self.pictures, lambda: self.fetch("GET", "/img", url=url), done, None)

    def cover(self, url, done, wanted):
        """Poster of a series that is only known by its address. The search does not deliver any, so the page of the series is asked once
        and the picture kept. `wanted` tells whether anybody still waits for it."""
        kept = os.path.join(GLib.get_user_cache_dir(), "aniworld-app", "covers", hashlib.sha1(url.encode()).hexdigest())

        def work():
            if os.path.exists(kept):
                with open(kept, "rb") as f:
                    return f.read()
            if not wanted():
                raise ApiError("no longer needed")
            poster = json.loads(self.fetch("GET", "/api/series", url=url))["series"].get("poster")
            if not poster:
                raise ApiError("no picture")
            data = self.fetch("GET", "/img", url=poster)
            if not data.startswith((b"\xff\xd8", b"\x89PNG", b"RIFF", b"GIF8")) and b"ftyp" not in data[:12]:
                raise ApiError("not a picture")
            os.makedirs(os.path.dirname(kept), exist_ok=True)
            part = f"{kept}.{threading.get_ident()}"
            with open(part, "wb") as f:
                f.write(data)
            os.replace(part, kept)
            return data
        self._run(self.pictures, work, done, None)
