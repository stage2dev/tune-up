#!/usr/bin/env python3
"""Photograph an HTML file or a local page with the installed Chrome, Edge or Chromium (stdlib only).

Usage:
  capturar.py <html file or URL> --out <folder> [--espera-texto "<text on the screen>"]
              [--full-page] [--allow-remote]

A local host without a scheme (localhost:5173, 127.0.0.1:9/a) is read as http://.
Always 4 photos: 390x844 (mobile) and 1440x900, each in light and dark.
stdout is one JSON: {"photos": [...], "failed": [...]}.
Exit: 0 all 4 taken, 1 something was not photographed, 2 wrong usage.
Without --allow-remote the start address and the final address must be a file or a local host. That is all
that is checked: a redirect or an image/CSS from outside is still requested by the page, not blocked.
TUNEUP_BROWSER=<executable> picks the browser.
"""
# Browser lookup and headless start adapted from capturar-telas.py of the pp plugin, MIT.
import argparse
import base64
import ipaddress
import json
import os
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

TIMEOUT_S = 60  # per photo
SETTLE_S = 0.5
MAX_HEIGHT = 10000  # --full-page cap
SIZES = ((390, 844, True), (1440, 900, False))
THEMES = ("light", "dark")
NAMES = ("google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser",
         "microsoft-edge", "microsoft-edge-stable", "msedge")
MAC_APPS = ("Google Chrome", "Microsoft Edge", "Chromium")
# Chrome talks on descriptors 3 and 4; no shell, so no path is ever interpreted.
LAUNCH = ("import fcntl,os,sys\n"
          "r,w=[fcntl.fcntl(int(a),fcntl.F_DUPFD,10) for a in sys.argv[1:3]]\n"
          "os.dup2(r,3);os.dup2(w,4);os.close(r);os.close(w)\n"
          "os.execv(sys.argv[3],sys.argv[3:])")
# "host[:port]" typed without a scheme. Our own rule: what urlsplit takes for a scheme here changes
# between Python patch versions. The host is localhost or an IP (port optional), or a name with a port.
NO_SCHEME = re.compile(r"(?:[^/?#\\]*@)?(?:(?:localhost|\d+(?:\.\d+){3}|\[[0-9a-f:.]+\])(?::\d*)?|[\w.-]{2,}:\d+)"
                       r"(?=[/?#@]|$)", re.I | re.A)


class NotPhotographed(Exception):
    pass


class BrowserDied(NotPhotographed):
    pass


def find_browser():
    chosen = os.environ.get("TUNEUP_BROWSER", "").strip()
    if chosen:
        return chosen if os.path.isfile(chosen) else None
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return os.path.abspath(found)
    for app in MAC_APPS:
        path = "/Applications/%s.app/Contents/MacOS/%s" % (app, app)
        if os.path.isfile(path):
            return path
    return None


def is_local(url):
    """file: on this machine, localhost, 127.0.0.0/8 or ::1."""
    if "\\" in url:  # the browser reads it as "/", urlsplit does not
        return False
    try:
        parts = urlsplit(url)
        host = parts.hostname
        if parts.scheme == "file":
            return parts.netloc in ("", "localhost")
        if parts.scheme not in ("http", "https") or not host:
            return False
        return host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def shown(url):
    """The URL for the output: no userinfo, query or fragment, which can carry secrets."""
    parts = urlsplit(url)
    host = parts.netloc.rpartition("@")[2]
    clean = urlunsplit((parts.scheme, host, parts.path, "", ""))
    return clean + "?..." if parts.query or parts.fragment or host != parts.netloc else clean


def target_url(target, allow_remote):
    """The URL to open; ValueError is wrong usage."""
    if os.path.exists(target):
        return Path(target).resolve().as_uri()
    if NO_SCHEME.match(target):
        target = "http://" + target
    scheme = urlsplit(target).scheme
    if not scheme[:1].isalpha():  # some patch versions take "1.2:x" for a scheme
        raise NotPhotographed("file not found: " + shown(target))
    if scheme not in ("file", "http", "https"):
        raise ValueError("unsupported scheme %r (use a file path, file:, http: or https:)" % scheme)
    if not is_local(target) and (scheme == "file" or not allow_remote):
        raise ValueError("not a local address (http and https elsewhere need --allow-remote): " + shown(target))
    return target


class Browser:
    """One headless browser with a throwaway profile, driven over --remote-debugging-pipe."""

    def __init__(self, executable):
        self.profile = tempfile.mkdtemp(prefix="tuneup-photo-")
        self.proc, self.fds, self.buf, self.last_id, self.status = None, [], b"", 0, {}
        self.deadline = time.monotonic() + TIMEOUT_S
        try:
            child_read, self.to_browser = os.pipe()
            self.fds = [child_read, self.to_browser]
            self.from_browser, child_write = os.pipe()
            self.fds += [self.from_browser, child_write]
            self.log = os.path.join(self.profile, "stderr.log")
            argv = [sys.executable, "-I", "-c", LAUNCH, str(child_read), str(child_write), executable,
                    "--headless=new", "--remote-debugging-pipe", "--user-data-dir=" + self.profile,
                    "--no-first-run", "--no-default-browser-check", "--disable-extensions",
                    "--disable-gpu", "--hide-scrollbars", "--disable-breakpad",
                    "--disable-background-networking", "--use-mock-keychain", "--password-store=basic",
                    "about:blank"]
            with open(self.log, "wb") as log:
                self.proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                             stderr=log, pass_fds=(child_read, child_write),
                                             start_new_session=True)
            for fd in (child_read, child_write):
                os.close(fd)
                self.fds.remove(fd)
        except BaseException:
            self.close()
            raise

    def close(self):
        """Kill the whole process group and remove the profile."""
        if self.proc:
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except OSError:
                pass
            self.proc.kill()
            self.proc.wait()
        for fd in self.fds:
            os.close(fd)
        self.fds = []
        for _ in range(50):  # a dying child can still be writing into the profile
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                return
            time.sleep(0.1)
        print("warning: profile folder left behind: " + self.profile, file=sys.stderr)

    def died(self):
        try:
            with open(self.log, "rb") as f:
                tail = f.read()[-300:].decode("utf-8", "replace").strip()
        except OSError:
            tail = ""
        return BrowserDied("the browser died" + (": " + tail if tail else ""))

    def left(self):
        return self.deadline - time.monotonic()

    def call(self, method, session=None, **params):
        self.last_id += 1
        message = {"id": self.last_id, "method": method, "params": params}
        if session:
            message["sessionId"] = session
        try:
            os.write(self.to_browser, json.dumps(message).encode("utf-8") + b"\0")
        except OSError:
            raise self.died()
        while True:
            while b"\0" not in self.buf:
                if self.left() <= 0 or not select.select([self.from_browser], [], [], self.left())[0]:
                    raise NotPhotographed("timed out after %s s (%s)" % (TIMEOUT_S, method))
                chunk = os.read(self.from_browser, 1 << 20)
                if not chunk:
                    raise self.died()
                self.buf += chunk
            raw, self.buf = self.buf.split(b"\0", 1)
            reply = json.loads(raw.decode("utf-8"))
            if reply.get("method") == "Network.responseReceived" and reply["params"].get("type") == "Document":
                self.status[reply["params"].get("frameId")] = reply["params"]["response"]["status"]
            if reply.get("id") == self.last_id:
                if "error" in reply:
                    raise NotPhotographed("%s: %s" % (method, reply["error"].get("message")))
                return reply.get("result", {})

    def evaluate(self, session, expression):
        """None while the page is between two documents."""
        try:
            result = self.call("Runtime.evaluate", session, expression=expression,
                               returnByValue=True, awaitPromise=True)
        except BrowserDied:
            raise
        except NotPhotographed:
            if self.left() <= 0:
                raise
            return None
        return result.get("result", {}).get("value")

    def photo(self, url, width, height, mobile, theme, text, full_page, allow_remote):
        """(png bytes, final url, title, note about a cut page)."""
        context = self.call("Target.createBrowserContext")["browserContextId"]
        try:
            target = self.call("Target.createTarget", url="about:blank", browserContextId=context)["targetId"]
            session = self.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
            self.call("Network.enable", session)
            self.call("Emulation.setDeviceMetricsOverride", session, width=width, height=height,
                      deviceScaleFactor=1, mobile=mobile)
            self.call("Emulation.setEmulatedMedia", session,
                      features=[{"name": "prefers-color-scheme", "value": theme}])
            answer = self.call("Page.navigate", session, url=url)
            if answer.get("errorText"):
                raise NotPhotographed("%s: %s" % (answer["errorText"], shown(url)))
            frame = answer.get("frameId")

            while True:
                ready = self.evaluate(session, "document.readyState") == "complete"
                seen = ready if text is None else text in (self.evaluate(
                    session, "document.body ? document.body.innerText : ''") or "")
                if seen or self.left() < 1:
                    break
                time.sleep(0.1)
            if seen:
                self.evaluate(session, "document.fonts.ready.then(() => true)")
                time.sleep(SETTLE_S)
            final, title = self.evaluate(session, "[location.href, document.title]") or ("", "")
            where = 'final url %s, title "%s"' % (shown(final), title)
            if self.status.get(frame, 0) >= 400:
                raise NotPhotographed("HTTP %d, %s" % (self.status[frame], where))
            if not allow_remote and not is_local(final):
                raise NotPhotographed("the page left this machine, " + where)
            if not seen:
                what = "the page did not finish loading" if text is None else 'text "%s" not on the screen' % text
                raise NotPhotographed("%s, %s" % (what, where))

            notes, extra = [], {}
            size = self.call("Page.getLayoutMetrics", session)["cssContentSize"]
            if size["width"] >= width + 1:
                notes.append("page is %d px wide, sideways scroll, photo cut at %d" % (size["width"], width))
            if full_page:
                tall = max(height, int(size["height"] + 0.999))
                if tall > MAX_HEIGHT:
                    notes.append("page is %d px tall, photo cut at %d" % (tall, MAX_HEIGHT))
                    tall = MAX_HEIGHT
                extra = {"captureBeyondViewport": True,
                         "clip": {"x": 0, "y": 0, "width": width, "height": tall, "scale": 1}}
            data = self.call("Page.captureScreenshot", session, format="png", **extra).get("data")
            png = base64.b64decode(data or "")
            if len(png) < 24 or not png.startswith(b"\x89PNG"):
                raise NotPhotographed("empty screenshot, " + where)
            return png, final, title, "; ".join(notes)
        finally:
            if self.left() > 0:
                try:
                    self.call("Target.disposeBrowserContext", browserContextId=context)
                except NotPhotographed:
                    pass  # the photo's own result stands; a dead browser fails the next one


def photo_paths(out):
    return [os.path.abspath(os.path.join(out, "%d-%s.png" % (w, theme)))
            for w, _h, _m in SIZES for theme in THEMES]


def capture(url, out, text=None, full_page=False, allow_remote=False):
    shots = [(w, h, m, theme) for w, h, m in SIZES for theme in THEMES]
    photos, failed, browser = [], [], None

    def fail(shot, reason):
        failed.append({"width": shot[0], "theme": shot[3], "reason": "not photographed: " + reason})

    done = 0
    try:
        os.makedirs(out, exist_ok=True)
        paths = photo_paths(out)
        with tempfile.TemporaryFile(dir=out):
            pass
        executable = find_browser()
        if not executable:
            raise NotPhotographed("no Chrome, Edge or Chromium found (set TUNEUP_BROWSER)")
        browser = Browser(executable)
        for shot, path in zip(shots, paths):
            width, height, mobile, theme = shot
            if done:
                browser.deadline = time.monotonic() + TIMEOUT_S
            try:
                png, final, title, note = browser.photo(url, width, height, mobile, theme, text,
                                                        full_page, allow_remote)
                with open(path, "wb") as f:
                    f.write(png)
                real_width, real_height = struct.unpack(">II", png[16:24])
                entry = {"width": real_width, "height": real_height, "theme": theme, "path": path,
                         "bytes": len(png), "url": shown(final), "title": title}
                if note:
                    entry["cut"] = note
                photos.append(entry)
            except BrowserDied:
                raise
            except (NotPhotographed, OSError) as exc:
                fail(shot, str(exc))
            done += 1
    except (NotPhotographed, OSError, KeyboardInterrupt) as exc:
        for shot in shots[done:]:
            fail(shot, str(exc) or "interrupted")
    finally:
        if browser:
            browser.close()
    return {"photos": photos, "failed": failed}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", help="HTML file or URL")
    ap.add_argument("--out", required=True, help="folder for the photos")
    ap.add_argument("--espera-texto", help="wait for this text on the screen")
    ap.add_argument("--full-page", action="store_true", help="whole page height")
    ap.add_argument("--allow-remote", action="store_true", help="accept a start or final http(s) address outside this machine "
                                                           "(requests made by the page are never blocked)")
    args = ap.parse_args(argv)
    try:
        for path in photo_paths(args.out):  # first: an old photo must not pass for this run's
            if os.path.lexists(path):
                os.remove(path)
        if sys.platform == "win32":
            raise NotPhotographed("Windows is not supported (the browser pipe needs POSIX descriptors)")
        url = target_url(args.target, args.allow_remote)
        result = capture(url, args.out, args.espera_texto, args.full_page, args.allow_remote)
    except ValueError as exc:
        ap.error(str(exc))
    except (NotPhotographed, OSError) as exc:
        result = {"photos": [], "failed": [{"width": w, "theme": t, "reason": "not photographed: %s" % exc}
                                           for w, _h, _m in SIZES for t in THEMES]}
    print(json.dumps(result))
    return 1 if result["failed"] else 0


def _interrupt(*_):
    raise KeyboardInterrupt


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _interrupt)  # so the browser and the profile still go away
    sys.exit(main())
