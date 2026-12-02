"""Interfaz TUI de la app (F6). `ssg` sin argumentos abre el menú.

La TUI es una CARA sobre la librería: toda la lógica vive en
project/builder/serve (testable sin UI); acá solo hay widgets y transiciones.
"""

from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Button, Input, Label, Select, Static

from static_site_generator.builder import build_project, create_post
from static_site_generator.project import (
    ProjectError,
    all_themes,
    create_project,
    list_project_themes,
    load_site,
    recent_projects,
    remember_project,
    use_theme,
)
from static_site_generator.serve import PreviewServer


class PromptModal(ModalScreen):
    """Input de una línea con callback (usado para rutas y títulos de post)."""

    def __init__(self, message: str, placeholder: str = "", callback=None):
        super().__init__()
        self.message = message
        self.placeholder = placeholder
        self.callback = callback

    def compose(self) -> ComposeResult:
        yield Vertical(
            Label(self.message, id="prompt-label"),
            Input(placeholder=self.placeholder, id="prompt-input"),
            Button("OK", id="prompt-ok", variant="primary"),
            Button("Cancelar", id="prompt-cancel"),
        )

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        value = self.query_one(Input).value.strip()
        if event.button.id == "prompt-ok" and value:
            self.dismiss()
            if self.callback:
                self.callback(value)
        else:
            self.dismiss()


class ErrorModal(ModalScreen):
    def __init__(self, message: str):
        super().__init__()
        self.msg = message

    def compose(self) -> ComposeResult:
        yield Vertical(
            Label("⚠ Algo salió mal", id="err-title"),
            Static(self.msg, id="err-body"),
            Button("Cerrar", id="err-close"),
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss()


def open_project(app: "SiteApp", screen: Screen, path: str) -> None:
    """Valida + registra + navega al dashboard; muestra el error si no es un proyecto."""
    try:
        site = load_site(path)
    except ProjectError as e:
        screen.app.push_screen(ErrorModal(str(e)))
        return
    remember_project(site.root)
    screen.app.push_screen(ProjectScreen(site.root))


class MenuScreen(Screen):
    def compose(self) -> ComposeResult:
        recents = recent_projects()
        yield Vertical(
            Label("STATIC SITE GENERATOR", id="app-title"),
            Label("Creá y gestioná sitios estáticos desde Markdown", id="app-sub"),
            Button("✨ Nuevo proyecto", id="new", variant="primary"),
            Button("📂 Abrir reciente", id="recent", disabled=not recents),
            Button("🗂  Abrir por ruta…", id="open"),
            Button("🚪 Salir", id="quit"),
            Static(
                f"{len(recents)} proyecto(s) reciente(s)" if recents
                else "Sin proyectos recientes todavía",
                id="menu-hint",
            ),
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "new":
            self.app.push_screen(NewProjectScreen())
        elif bid == "recent":
            self.app.push_screen(RecentScreen())
        elif bid == "open":
            self.app.push_screen(PromptModal(
                "Ruta del proyecto (carpeta con site.yaml)",
                placeholder="~/mis-sitios/blog",
                callback=lambda path: open_project(self.app, self, str(Path(path).expanduser())),
            ))
        elif bid == "quit":
            self.app.exit()


class RecentScreen(Screen):
    def __init__(self):
        super().__init__()
        self._paths = recent_projects()

    def compose(self) -> ComposeResult:
        children = [Label("Proyectos recientes", id="screen-title")]
        for index, path in enumerate(self._paths):
            # el id debe ser un identificador válido (sin / ni .): usamos un
            # índice seguro y guardamos la ruta real en Button.name
            children.append(Button(path, id=f"recent-{index}", name=path))
        children.append(Button("← Volver", id="back"))
        yield Vertical(*children)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "back":
            self.app.pop_screen()
        elif bid and bid.startswith("recent-"):
            open_project(self.app, self, event.button.name)


class NewProjectScreen(Screen):
    def compose(self) -> ComposeResult:
        options = [(f"{t['name']} — {t['description'] or 'sin descripción'}", t["name"])
                   for t in all_themes()]
        yield Vertical(
            Label("Nuevo proyecto", id="screen-title"),
            Label("1. Carpeta destino (se crea):", id="lbl-path"),
            Input(placeholder="mi-blog", id="inp-path"),
            Label("2. Título del sitio (opcional, default = carpeta):", id="lbl-title"),
            Input(placeholder="Mi blog", id="inp-title"),
            Label("3. Theme inicial:", id="lbl-theme"),
            Select(options, value="default", id="sel-theme"),
            Button("Crear", id="create", variant="primary"),
            Button("← Volver", id="back"),
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "back":
            self.app.pop_screen()
            return
        if bid != "create":
            return
        path = self.query_one("#inp-path", Input).value.strip()
        if not path:
            self.app.push_screen(ErrorModal("Indicá la carpeta destino (paso 1)."))
            return
        title = self.query_one("#inp-title", Input).value.strip() or None
        theme = self.query_one("#sel-theme", Select).value or "default"
        try:
            created = create_project(path, title, theme)
        except ProjectError as e:
            self.app.push_screen(ErrorModal(str(e)))
            return
        remember_project(created)
        self.app.switch_screen(ProjectScreen(created))


class ProjectScreen(Screen):
    CSS = """
    #status-line { margin-top: 1; }
    """

    def __init__(self, root: str):
        super().__init__()
        self.root = root
        self.preview: PreviewServer | None = None

    def compose(self) -> ComposeResult:
        site = load_site(self.root)
        themes = list_project_themes(self.root)
        theme_options = [(t["name"], t["name"]) for t in themes]
        yield Vertical(
            Label(f"📁 {site.title}", id="screen-title"),
            Static(
                f"ruta: {site.root}\n"
                f"theme: {site.theme} · basepath: {site.basepath} · "
                f"autor: {site.author or '—'}",
                id="proj-info",
            ),
            Button("🔨 Build", id="build", variant="primary"),
            Button("▶ Preview (on/off)", id="preview"),
            Button("✏ Nuevo post…", id="post"),
            Label("Cambiar theme activo:", id="lbl-theme"),
            Select(theme_options, value=site.theme, id="sel-theme"),
            Button("← Menú", id="back"),
            Static("", id="status-line"),
        )

    def _set_status(self, text: str) -> None:
        self.query_one("#status-line", Static).update(text)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        try:
            if bid == "back":
                self.app.pop_screen()
            elif bid == "build":
                stats = build_project(self.root)
                self._set_status(f"✓ {stats['generated']} páginas generadas en site/")
            elif bid == "post":
                self.app.push_screen(PromptModal(
                    "Título del post nuevo",
                    callback=self._create_post,
                ))
            elif bid == "preview":
                self.toggle_preview()
        except ProjectError as e:
            self._set_status(f"✗ {e}")

    def _create_post(self, title: str) -> None:
        try:
            path = create_post(self.root, title)
            self._set_status(f"✓ post creado: {path}")
        except ProjectError as e:
            self.app.push_screen(ErrorModal(str(e)))

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id != "sel-theme":
            return
        try:
            use_theme(str(event.value), self.root)
            self._set_status(f"✓ theme activo: {event.value} (build para aplicar)")
        except ProjectError as e:
            self._set_status(f"✗ {e}")

    def toggle_preview(self) -> None:
        if self.preview is not None:
            self.preview.stop()
            self.preview = None
            self._set_status("■ preview detenido")
            return
        try:
            try:
                server = PreviewServer(self.root, port=8888)
                url = server.start()
            except ProjectError:
                server = PreviewServer(self.root, port=0)  # puerto libre automático
                url = server.start()
        except Exception as e:  # noqa: BLE001 - en la UI cualquier error es mensaje
            self._set_status(f"✗ preview: {e}")
            return
        self.preview = server
        self._set_status(f"▶ preview en {url} (ediciones recargan solas)")

    def on_unmount(self) -> None:
        if self.preview is not None:
            self.preview.stop()
            self.preview = None


class SiteApp(App):
    """App raíz: menú principal. `ssg` sin argumentos la ejecuta."""

    CSS = """
    #app-title { text-align: center; text-style: bold; }
    #app-sub, #menu-hint { text-align: center; }
    Vertical { padding: 1 2; height: auto; }
    """

    BINDINGS = [("ctrl+q", "quit", "Salir")]

    def on_mount(self) -> None:
        self.title = "Static Site Generator"
        self.push_screen(MenuScreen())
