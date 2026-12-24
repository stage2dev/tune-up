"""Tests for capturar.py. The browser ones are skipped without a browser or on Windows."""
import contextlib
import http.server
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capturar  # noqa: E402

PAGE = (b'<!doctype html><meta name=viewport content="width=device-width"><title>demo</title>'
        b'<style>body{background:#fff}@media(prefers-color-scheme:dark){body{background:#000}}'
        b'</style><h1>hello</h1>')
WIDE = b'<div style="width:700px;height:10px"></div>'
POSIX = sys.platform != "win32"
BROWSER = capturar.find_browser() if POSIX else None
NEEDS_BROWSER = "no Chrome, Edge or Chromium found" if POSIX else "Windows has no debugging pipe here"


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = capturar.main(list(argv))
    return code, json.loads(out.getvalue())


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="capturar-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.out = os.path.join(self.tmp, "out")
        self.page = os.path.join(self.tmp, "page one $(x).html")
        with open(self.page, "wb") as f:
            f.write(PAGE)

    def assert_all_failed(self, result, *words):
        code, data = result
        self.assertEqual(code, 1)
        self.assertEqual(data["photos"], [])
        self.assertEqual(len(data["failed"]), 4)
        for item in data["failed"]:
            self.assertTrue(item["reason"].startswith("not photographed: "), item)
        for word in words:
            self.assertIn(word, data["failed"][-1]["reason"])


class Pure(Base):
    def test_local_host_rule(self):
        for url in ("http://localhost:3000/x", "https://127.0.0.1", "http://127.9.9.9:1", "http://[::1]:8/",
                    "http://LOCALHOST", "file:///a.html", "http://evil.com@127.0.0.1/"):
            self.assertTrue(capturar.is_local(url), url)
        for url in ("http://localhost.evil.com", "http://127.0.0.1@evil.com", "http://evil.com/localhost",
                    "http://a.localhost", "http://0.0.0.0", "http://10.0.0.1", "file://server/a.html",
                    "http://evil.com\\@127.0.0.1", "about:blank", "http://[bad", ""):
            self.assertFalse(capturar.is_local(url), url)

    def test_host_without_scheme(self):
        for target in ("localhost", "LocalHost:5173", "localhost:5173/x", "127.0.0.1:9/a?b", "[::1]:80/",
                       "u:pw@127.0.0.1/x"):
            self.assertEqual(capturar.target_url(target, False), "http://" + target)
        for target in ("localhost.evil.com:80/", "127.0.0.1@evil.com", "localhost:80@evil.com", "10.0.0.1"):
            with self.assertRaisesRegex(ValueError, "not a local address", msg=target):
                capturar.target_url(target, False)
            self.assertEqual(capturar.target_url(target, True), "http://" + target)
        for target in ("ftp://x", "javascript:alert(1)", "data:text/html,x", "chrome://settings"):
            with self.assertRaisesRegex(ValueError, "unsupported scheme", msg=target):
                capturar.target_url(target, True)
        for target in ("index.html", "../x.html", "sub/page.html?a=1", "1.2:x"):
            with self.assertRaisesRegex(capturar.NotPhotographed, "file not found", msg=target):
                capturar.target_url(target, True)
        self.assertTrue(capturar.target_url(self.page, False).startswith("file:"))

    def test_refused_address_has_no_secrets(self):
        for target in ("http://u:s3cret@evil.com/?t=s3cret", "evil.com:80/?t=s3cret", "u:1234@evil.com:80/#s3cret"):
            with self.assertRaises(ValueError) as caught:
                capturar.target_url(target, False)
            self.assertIn("evil.com", str(caught.exception))
            self.assertNotIn("s3cret", str(caught.exception))
            self.assertNotIn("1234", str(caught.exception))

    @unittest.skipUnless(POSIX, "Windows stops before reading the target")
    def test_wrong_usage_exits_2(self):
        for target in ("ftp://localhost/x", "javascript:alert(1)", "http://example.com",
                       "file://server/a.html"):
            with self.assertRaises(SystemExit) as caught, contextlib.redirect_stderr(io.StringIO()):
                run(target, "--out", self.out)
            self.assertEqual(caught.exception.code, 2, target)

    def test_windows_is_reported(self):
        with mock.patch.object(sys, "platform", "win32"):
            self.assert_all_failed(run(self.page, "--out", self.out), "Windows")

    @unittest.skipUnless(POSIX, "Windows stops earlier")
    def test_browser_missing_and_old_photo_removed(self):
        os.makedirs(self.out)
        old = os.path.join(self.out, "390-light.png")
        open(old, "wb").close()
        with mock.patch.object(capturar, "find_browser", return_value=None):
            self.assert_all_failed(run(self.page, "--out", self.out), "no Chrome")
        self.assertFalse(os.path.exists(old))

    def test_old_photos_removed_on_early_failures(self):
        os.makedirs(self.out)
        old = [os.path.join(self.out, "%s.png" % n) for n in ("390-light", "390-dark", "1440-light", "1440-dark")]
        for target, platform in ((self.page + "x", sys.platform), (self.page, "win32")):
            for path in old:
                open(path, "wb").close()
            with mock.patch.object(sys, "platform", platform):
                self.assert_all_failed(run(target, "--out", self.out))
            self.assertEqual(os.listdir(self.out), [], platform)

    def test_output_url_has_no_secrets(self):
        for url, expected in (("http://u:pw@127.0.0.1:8/a?token=s3#f", "http://127.0.0.1:8/a?..."),
                              ("http://[::1]:8/a#s3", "http://[::1]:8/a?..."),
                              ("http://localhost:3000/a", "http://localhost:3000/a"),
                              ("file:///tmp/a%20b.html", "file:///tmp/a%20b.html")):
            self.assertEqual(capturar.shown(url), expected)

    @unittest.skipUnless(POSIX, "Windows stops earlier")
    def test_reason_hides_the_query(self):
        _code, data = run("127.0.0.1:9/nope?token=s3cret", "--out", self.out)
        self.assertNotIn("s3cret", json.dumps(data))

    @unittest.skipUnless(POSIX, "Windows stops earlier")
    def test_missing_file_and_unwritable_folder(self):
        self.assert_all_failed(run(self.page + "x", "--out", self.out), "file not found")
        self.assert_all_failed(run(self.page, "--out", self.page), "page one")


@unittest.skipUnless(POSIX, "needs POSIX descriptors")
class Processes(Base):
    def setUp(self):
        super().setUp()
        self.profiles = os.path.join(self.tmp, "profiles")
        os.mkdir(self.profiles)
        patcher = mock.patch.object(tempfile, "tempdir", self.profiles)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assert_nothing_left(self):
        self.assertEqual([n for n in os.listdir(self.profiles) if n.startswith("tuneup-photo-")], [])
        ps = subprocess.run(["ps", "-axww", "-o", "command="], stdout=subprocess.PIPE, check=True)
        self.assertNotIn(self.profiles, ps.stdout.decode("utf-8", "replace"))

    def fake(self, script):
        path = os.path.join(self.tmp, "fake browser")
        with open(path, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\n" + script + "\n")
        os.chmod(path, 0o755)
        return mock.patch.dict(os.environ, {"TUNEUP_BROWSER": path})

    def test_browser_that_dies(self):
        with self.fake("echo boom >&2; exit 3"):
            self.assert_all_failed(run(self.page, "--out", self.out), "died", "boom")
        self.assert_nothing_left()

    def test_browser_that_hangs_is_killed_with_its_children(self):
        with self.fake("sh -c 'while :; do sleep 1; done' \"$@\" & wait"), mock.patch.object(capturar, "TIMEOUT_S", 0.5):
            self.assert_all_failed(run(self.page, "--out", self.out), "timed out")
        self.assert_nothing_left()


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/away":
            self.send_response(302)
            # *.localhost resolves to this machine inside the browser, but is not on the local list
            self.send_header("Location", "http://other.localhost:%d/" % self.server.server_port)
            self.end_headers()
            return
        self.send_response(404 if self.path == "/missing" else 200)
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE + (WIDE if self.path == "/wide" else b""))

    def log_message(self, *args):
        pass


@unittest.skipUnless(BROWSER, NEEDS_BROWSER)
class WithBrowser(Processes):
    # the two fake-browser tests run once, in Processes
    test_browser_that_dies = test_browser_that_hangs_is_killed_with_its_children = None

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:%d" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def assert_four_photos(self, result):
        code, data = result
        self.assertEqual((code, data["failed"]), (0, []))
        self.assertEqual([(p["width"], p["theme"]) for p in data["photos"]],
                         [(390, "light"), (390, "dark"), (1440, "light"), (1440, "dark")])
        images = []
        for photo in data["photos"]:
            with open(photo["path"], "rb") as f:
                png = f.read()
            self.assertEqual(struct.unpack(">II", png[16:24]), (photo["width"], photo["height"]))
            self.assertEqual((len(png), photo["title"]), (photo["bytes"], "demo"))
            images.append(png)
        self.assertNotEqual(images[0], images[1])
        self.assertNotEqual(images[2], images[3])
        self.assert_nothing_left()
        return data

    def test_file(self):
        data = self.assert_four_photos(run(self.page, "--out", self.out, "--espera-texto", "hello"))
        self.assertEqual([p["height"] for p in data["photos"]], [844, 844, 900, 900])

    def test_server_that_denies_frames_full_page_with_cap(self):
        with mock.patch.object(capturar, "MAX_HEIGHT", 50):
            data = self.assert_four_photos(run(self.url + "/", "--out", self.out, "--full-page"))
        self.assertEqual({p["height"] for p in data["photos"]}, {50})
        self.assertIn("cut at 50", data["photos"][0]["cut"])

    def test_sideways_overflow_is_noted(self):
        for extra in ([], ["--full-page"]):
            data = self.assert_four_photos(run(self.url + "/wide", "--out", self.out, *extra))
            narrow, wide = data["photos"][:2], data["photos"][2:]
            for photo in narrow:
                self.assertRegex(photo.get("cut", ""), r"page is 7\d\d px wide, sideways scroll")
            for photo in wide:
                self.assertNotIn("cut", photo)

    def test_expected_text_missing(self):
        with mock.patch.object(capturar, "TIMEOUT_S", 4):
            self.assert_all_failed(run(self.url + "/", "--out", self.out, "--espera-texto", "Dashboard"),
                                   "Dashboard", self.url, '"demo"')
        self.assert_nothing_left()

    def test_secrets_stay_out_of_the_output(self):
        url = self.url.replace("//", "//user:pw@") + "/?token=s3cret#frag"
        data = self.assert_four_photos(run(url, "--out", self.out))
        self.assertEqual({p["url"] for p in data["photos"]}, {self.url + "/?..."})
        with mock.patch.object(capturar, "TIMEOUT_S", 4):
            result = run(url, "--out", self.out, "--espera-texto", "Dashboard")
        self.assert_all_failed(result, "Dashboard", self.url + "/?...")
        self.assertNotIn("s3cret", json.dumps(result[1]))

    def test_http_404(self):
        self.assert_all_failed(run(self.url + "/missing", "--out", self.out), "HTTP 404")

    def test_refused_connection(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.assert_all_failed(run("http://127.0.0.1:%d/" % port, "--out", self.out), "REFUSED")

    def test_redirect_off_this_machine(self):
        self.assert_all_failed(run(self.url + "/away", "--out", self.out), "left this machine",
                               "other.localhost")
        self.assert_nothing_left()


if __name__ == "__main__":
    unittest.main()
