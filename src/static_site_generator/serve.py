"""Preview local del sitio con recarga automática (F5).

`ssg serve` buildea el proyecto, levanta un HTTP server sobre `site/` y
observa content/, themes/, static/ y site.yaml: ante cualquier cambio
reconstruye y actualiza un "build stamp". Cada página incluye un script de
desarrollo (inyectado solo en modo serve) que consulta `/build-stamp` cada
700 ms y recarga la página cuando cambia. Sin websockets ni dependencias de
server propias: `http.server` + `watchdog`.
"""

import functools
import http.server
import os
import time

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from static_site_generator.builder import build_project
from static_site_generator.project import ProjectError, load_site

LIVE_JS = """
let last = null;
async function check() {
  try {
    const r = await fetch('/build-stamp', { cache: 'no-store' });
    const now = await r.text();
    if (last !== null && now !== last) { location.reload(); }
    last = now;
  } catch (e) { /* el server se cayó; reintentar en el próximo tick */ }
}
check();
setInterval(check, 700);
""".strip()

LIVE_TAG = '<script src="/ssg-live.js" defer></script>'


def enable_live_mode(site_dir: str) -> str:
    """Escribe ssg-live.js e inyecta el <script> en cada .html. Idempotente.

    Devuelve el stamp de esta generación (cambia en cada rebuild: es lo que
    el navegador compara para recargar).
    """
    stamp = str(time.time_ns())
    with open(os.path.join(site_dir, "ssg-live.js"), "w", encoding="utf-8") as f:
        f.write(LIVE_JS)
    for dirpath, _, filenames in os.walk(site_dir):
        for name in filenames:
            if not name.endswith(".html"):
                continue
            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if LIVE_TAG not in html:
                html = html.replace("</body>", f"  {LIVE_TAG}\n  </body>", 1)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(html)
    return stamp


class DevRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Sirve site/ + /build-stamp (texto plano); sin logs por request."""

    def do_GET(self):
        if self.path == "/build-stamp":
            body = str(self.server.live.stamp).encode()  # type: ignore[attr-defined]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def log_message(self, fmt, *args):  # pragma: no cover - reduce ruido
        pass


class LiveState:
    """Estado compartido server/watcher: el stamp actual + rebuild con debounce."""

    def __init__(self, project_root, include_drafts=False, min_interval=0.25):
        self.project_root = project_root
        self.include_drafts = include_drafts
        self.min_interval = min_interval
        self.stamp = "0"
        self.count = 0
        self._last = 0.0

    def rebuild(self, force=False):
        now = time.monotonic()
        if not force and now - self._last < self.min_interval:
            return False
        self._last = now
        try:
            stats = build_project(self.project_root, include_drafts=self.include_drafts)
        except Exception as e:  # un error de markdown no debe matar el server
            print(f"  build falló: {e}")
            return False
        self.stamp = enable_live_mode(
            os.path.join(self.project_root, "site")
        )
        self.count += 1
        print(f"  ↻ rebuild #{self.count} ({stats['generated']} páginas)")
        return True


class _ChangeHandler(FileSystemEventHandler):
    def __init__(self, live: LiveState):
        self.live = live

    def on_any_event(self, event):
        if not event.is_directory:
            self.live.rebuild()


def serve(root: str, port: int = 8888, include_drafts: bool = False) -> None:
    """Bucle principal de `ssg serve` (bloquea hasta Ctrl-C)."""
    site = load_site(root)
    live = LiveState(site.root, include_drafts=include_drafts)
    live.rebuild(force=True)

    handler = functools.partial(DevRequestHandler, directory=site.output_dir)
    try:
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError as e:
        raise ProjectError(
            f"No pude abrir el puerto {port} ({e.strerror}). Probá con --port {port + 1}."
        ) from e
    httpd.live = live  # type: ignore[attr-defined]

    watch_targets = [
        path
        for path in (
            site.content_dir,
            os.path.join(site.root, "themes"),
            site.static_dir,
            os.path.join(site.root, "site.yaml"),
        )
        if os.path.exists(path)
    ]
    observer = Observer()
    change_handler = _ChangeHandler(live)
    for target in watch_targets:
        observer.schedule(change_handler, target, recursive=True)
    observer.daemon = True
    observer.start()

    print(f"Preview en http://localhost:{port} (Ctrl-C para salir)")
    print(
        "  observando: "
        + ", ".join(os.path.relpath(t, site.root) for t in watch_targets)
    )
    try:
        # serve_forever atiende requests en este thread; el observer de
        # watchdog ya corre como daemon por su cuenta
        httpd.serve_forever(poll_interval=0.4)
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        observer.stop()
        observer.join(timeout=2)
        httpd.shutdown()
        httpd.server_close()
