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
import threading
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
    """Estado compartido server/watcher: el stamp actual + rebuild.

    La deduplicación de ráfagas (un save dispara created/modified/closed)
    vive en on_change(): un Timer de arrastre reagrupa todo lo que llega
    dentro de min_interval en UN solo rebuild posterior al último evento.
    Así no se pierde ningún cambio, sin importar cuándo llegue.
    """

    def __init__(self, project_root, include_drafts=False, min_interval=0.25):
        self.project_root = project_root
        self.include_drafts = include_drafts
        self.min_interval = min_interval
        self.stamp = "0"
        self.count = 0
        self._timer = None
        self._timer_lock = threading.Lock()

    def on_change(self):
        """Llamado desde el observer: (re)agenda un rebuild tras la ráfaga."""
        with self._timer_lock:
            if self._timer is not None:
                self._timer.cancel()
            self._timer = threading.Timer(self.min_interval, self._fire)
            self._timer.daemon = True
            self._timer.start()

    def _fire(self):
        with self._timer_lock:
            self._timer = None
        self.rebuild()

    def rebuild(self, force=False):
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
            self.live.on_change()


class PreviewServer:
    """Servidor de preview gobernable: start()/stop() sin bloquear el hilo
    (usado por la TUI; `ssg serve` lo envuelve en su bucle interactivo)."""

    def __init__(self, root: str, port: int = 8888, include_drafts: bool = False):
        self.site = load_site(root)
        self.live = LiveState(self.site.root, include_drafts=include_drafts)
        self.requested_port = port
        self.httpd = None
        self.observer = None
        self.thread = None

    @property
    def port(self) -> int:
        if self.httpd is None:
            return self.requested_port
        return self.httpd.server_address[1]

    def start(self) -> str:
        """Reconstruye, levanta HTTP + watcher en threads daemon. Devuelve la URL."""
        self.live.rebuild(force=True)
        handler = functools.partial(DevRequestHandler, directory=self.site.output_dir)
        try:
            self.httpd = http.server.ThreadingHTTPServer(
                ("127.0.0.1", self.requested_port), handler
            )
        except OSError as e:
            raise ProjectError(
                f"No pude abrir el puerto {self.requested_port} ({e.strerror}). "
                f"Probá con {self.requested_port + 1}."
            ) from e
        self.httpd.live = self.live
        self.thread = threading.Thread(
            target=self.httpd.serve_forever, kwargs={"poll_interval": 0.4}, daemon=True
        )
        self.thread.start()
        self.observer = Observer()
        change_handler = _ChangeHandler(self.live)
        for target in self._watch_targets():
            self.observer.schedule(change_handler, target, recursive=True)
        self.observer.daemon = True
        self.observer.start()
        return f"http://localhost:{self.port}"

    def _watch_targets(self):
        return [
            path
            for path in (
                self.site.content_dir,
                os.path.join(self.site.root, "themes"),
                self.site.static_dir,
                os.path.join(self.site.root, "site.yaml"),
            )
            if os.path.exists(path)
        ]

    def stop(self):
        if self.observer is not None:
            self.observer.stop()
            self.observer.join(timeout=2)
        if self.httpd is not None:
            self.httpd.shutdown()
            self.httpd.server_close()
        self.observer = None
        self.httpd = None


def serve(root: str, port: int = 8888, include_drafts: bool = False) -> None:
    """Bucle principal de `ssg serve` (bloquea hasta Ctrl-C)."""
    server = PreviewServer(root, port=port, include_drafts=include_drafts)
    url = server.start()
    site = server.site
    print(f"Preview en {url} (Ctrl-C para salir)")
    print(
        "  observando: "
        + ", ".join(os.path.relpath(t, site.root) for t in server._watch_targets())
    )
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.stop()
