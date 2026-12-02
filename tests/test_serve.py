import datetime
import functools
import os
import tempfile
import threading
import types
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

from static_site_generator.builder import build_project, create_post
from static_site_generator.cli import main as cli_main
from static_site_generator.project import ProjectError, create_project
from static_site_generator.serve import LIVE_TAG, DevRequestHandler, LiveState, enable_live_mode


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestCreatePost(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = create_project(self._tmp.name + "/p", title="Sitio")

    def test_creates_post_from_template(self):
        path = create_post(self.root, "Mi Primer Post")
        self.assertTrue(os.path.isfile(path))
        self.assertTrue(path.endswith(os.path.join("blog", "mi-primer-post", "index.md")))
        content = _read(path)
        self.assertIn("title: Mi Primer Post", content)
        self.assertIn(datetime.date.today().isoformat(), content)
        self.assertIn("# Mi Primer Post", content)
        self.assertNotIn("__TITLE__", content)  # tokens reemplazados
        self.assertNotIn("__DATE__", content)

    def test_repeated_title_raises(self):
        create_post(self.root, "Duplicado")
        with self.assertRaises(ProjectError):
            create_post(self.root, "Duplicado")

    def test_empty_title_raises(self):
        with self.assertRaises(ProjectError):
            create_post(self.root, "   ")

    def test_tags_and_draft(self):
        path = create_post(self.root, "Borrador", tags=["a", "b"], draft=True)
        content = _read(path)
        self.assertIn("tags: [a, b]", content)
        self.assertIn("draft: true", content)

    def test_created_post_builds(self):
        create_post(self.root, "Publicable")
        build_project(self.root)
        self.assertTrue(
            os.path.isfile(
                os.path.join(self.root, "site", "blog", "publicable", "index.html")
            )
        )
        # y el listado de la home lo incluye
        self.assertIn("Publicable", _read(os.path.join(self.root, "site", "index.html")))

    def test_cli_new_post(self):
        cli_main(["new", "post", "Hola desde CLI", "--root", self.root])
        self.assertTrue(
            os.path.isfile(
                os.path.join(self.root, "content", "blog", "hola-desde-cli", "index.md")
            )
        )


class TestServe(unittest.TestCase):
    def _built_project(self, tmp):
        root = create_project(os.path.join(tmp, "p"), title="Sitio")
        build_project(root)
        return root

    def test_enable_live_mode_injects_script_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._built_project(tmp)
            site_dir = os.path.join(root, "site")
            stamp1 = enable_live_mode(site_dir)
            index = _read(os.path.join(site_dir, "index.html"))
            self.assertEqual(index.count(LIVE_TAG), 1)
            self.assertIn("setInterval(check, 700)", _read(os.path.join(site_dir, "ssg-live.js")))
            stamp2 = enable_live_mode(site_dir)
            # idempotente: no duplica la etiqueta, pero el stamp cambia
            self.assertEqual(_read(os.path.join(site_dir, "index.html")).count(LIVE_TAG), 1)
            self.assertNotEqual(stamp1, stamp2)

    def test_live_state_rebuild_bumps_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._built_project(tmp)
            live = LiveState(root)
            live.rebuild(force=True)
            first = live.stamp
            self.assertNotEqual(first, "0")
            live.rebuild(force=True)
            self.assertNotEqual(live.stamp, first)
            self.assertEqual(live.count, 2)

    def test_on_change_coalesces_burst(self):
        import time as _time

        with tempfile.TemporaryDirectory() as tmp:
            root = self._built_project(tmp)
            live = LiveState(root, min_interval=0.2)
            first = live.stamp
            # ráfaga típica de un save: created/modified/closed casi juntos
            for _ in range(6):
                live.on_change()
            _time.sleep(0.5)  # deja correr el timer de arrastre
            self.assertEqual(live.count, 1)  # UN rebuild para 6 eventos
            self.assertNotEqual(live.stamp, first)

    def test_build_stamp_endpoint_and_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._built_project(tmp)
            enable_live_mode(os.path.join(root, "site"))
            handler = functools.partial(
                DevRequestHandler, directory=os.path.join(root, "site")
            )
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            server.live = types.SimpleNamespace(stamp="stamp-de-test")
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            # LIFO de addCleanup: shutdown → server_close → join
            self.addCleanup(thread.join)
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/build-stamp") as r:
                self.assertEqual(r.read().decode(), "stamp-de-test")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/index.html") as r:
                html = r.read().decode()
            self.assertIn(LIVE_TAG, html)

    def test_broken_content_keeps_server_alive(self):
        # un .md roto no re-venta el watch: rebuild() captura y reporta
        with tempfile.TemporaryDirectory() as tmp:
            root = self._built_project(tmp)
            live = LiveState(root)
            live.rebuild(force=True)
            with open(os.path.join(root, "content", "roto.md"), "w", encoding="utf-8") as f:
                f.write("sin titulo ni front matter")
            self.assertFalse(live.rebuild(force=True))
            self.assertEqual(live.count, 1)  # el rebuild fallido no cuenta


class TestPreviewServer(unittest.TestCase):
    def test_start_watch_stop(self):
        import time
        import urllib.request

        from static_site_generator.serve import PreviewServer

        with tempfile.TemporaryDirectory() as tmp:
            root = create_project(os.path.join(tmp, "p"))
            srv = PreviewServer(root, port=0)
            srv.start()
            self.addCleanup(srv.stop)
            port = srv.port

            def stamp():
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/build-stamp", timeout=5
                ) as r:
                    return r.read().decode()

            first = stamp()
            with open(
                os.path.join(root, "content", "extra.md"), "w", encoding="utf-8"
            ) as f:
                f.write("# Extra\n\nhola")
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                time.sleep(0.3)
                if stamp() != first:
                    break
            self.assertNotEqual(stamp(), first, "watchdog no reconstruyó tras editar")
            self.assertGreaterEqual(srv.live.count, 2)


if __name__ == "__main__":
    unittest.main()
