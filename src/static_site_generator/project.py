"""Definición de un "proyecto de sitio".

Un proyecto es una carpeta reconocible por su `site.yaml` (v1). Este módulo:
  - carga y valida esa configuración (`load_site`),
  - detecta el proyecto desde el directorio actual (`find_project`),
  - crea proyectos nuevos desde el scaffold de la app (`create_project`).
"""

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FORMAT_VERSION = 1

PROJECT_MARKER = "site.yaml"

# Plantillas que TODO theme debe proveer (el resto es opcional y el build
# degrada suave: ver docs/temas.md).
REQUIRED_TEMPLATES = (
    "base.html.j2",
    "page.html.j2",
    "partials/header.html.j2",
    "partials/footer.html.j2",
)


def themes_dir() -> Path:
    """Carpeta de themes embebidos en la app."""
    return Path(__file__).parent / "themes"


def theme_lib_dir() -> Path:
    """Librería de themes instalados por el usuario (fuera de proyectos).
    Override con la variable de entorno SSG_THEMES_HOME (usado en tests)."""
    env = os.environ.get("SSG_THEMES_HOME")
    if env:
        return Path(env).expanduser()
    base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    return base / "static-site-generator" / "themes"


def _theme_meta(folder: Path) -> dict:
    meta = {"name": folder.name, "description": "", "version": "", "source": "app"}
    theme_file = folder / "theme.yaml"
    if theme_file.is_file():
        with open(theme_file, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        meta["description"] = str(data.get("description") or "")
        meta["version"] = str(data.get("version") or "")
    return meta


def all_themes() -> list[dict]:
    """Themes disponibles: embebidos de la app + instalados en la librería
    (un theme instalado puede reemplazar a un embebido del mismo nombre)."""
    out = {t["name"]: t for t in (_theme_meta(p) for p in _theme_folders(themes_dir()))}
    for folder in _theme_folders(theme_lib_dir()):
        meta = _theme_meta(folder)
        meta["source"] = "installed"
        out[folder.name] = meta
    return sorted(out.values(), key=lambda t: t["name"])


def _theme_folders(root: Path):
    if root.is_dir():
        return sorted(p for p in root.iterdir() if p.is_dir())
    return []


def builtin_themes() -> list[dict]:
    """Lista los themes embebidos de la app."""
    return [_theme_meta(p) for p in _theme_folders(themes_dir())]


class ProjectError(Exception):
    """Problema de estructura/configuración de un proyecto (mensajes pensados
    para el usuario final, no para el programador)."""


@dataclass
class Site:
    """Configuración completa de un proyecto de sitio, ya normalizada."""

    root: str
    format_version: int
    title: str
    author: str
    language: str
    basepath: str  # siempre empieza y termina en "/"
    theme: str
    menu: list = field(default_factory=list)

    # --- rutas derivadas del proyecto -------------------------------------
    @property
    def content_dir(self):
        return os.path.join(self.root, "content")

    @property
    def output_dir(self):
        return os.path.join(self.root, "site")

    @property
    def theme_dir(self):
        return os.path.join(self.root, "themes", self.theme)

    @property
    def theme_templates_dir(self):
        return os.path.join(self.theme_dir, "templates")

    @property
    def theme_static_dir(self):
        return os.path.join(self.theme_dir, "static")

    @property
    def static_dir(self):
        """static/ propio del proyecto (opcional; se fusiona sobre el del tema)."""
        return os.path.join(self.root, "static")


def normalize_basepath(basepath: str) -> str:
    if not basepath or basepath == "/":
        return "/"
    return "/" + basepath.strip("/") + "/"


def load_site(root: str) -> Site:
    """Lee y valida site.yaml de un proyecto. Lanza ProjectError con
    instrucciones claras si algo falta o está mal."""
    config_path = os.path.join(root, PROJECT_MARKER)
    if not os.path.isfile(config_path):
        raise ProjectError(
            f"No encontré {PROJECT_MARKER} en '{root}'. "
            "¿Es una carpeta de proyecto? Creá uno con: ssg new <carpeta>"
        )

    with open(config_path, encoding="utf-8") as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ProjectError(f"{config_path} no es YAML válido: {e}") from e
    if not isinstance(data, dict):
        raise ProjectError(f"{config_path} debe contener un mapa de claves y valores")

    version = data.get("format_version")
    if version is None:
        raise ProjectError(f"Falta 'format_version' en {config_path}")
    if int(version) != FORMAT_VERSION:
        raise ProjectError(
            f"Este proyecto usa format_version={version}; la app soporta "
            f"{FORMAT_VERSION}. Actualizá la app o migrá el proyecto."
        )

    if not data.get("title"):
        raise ProjectError(f"Falta 'title' en {config_path}")

    menu = []
    for item in data.get("menu") or []:
        label = str(item.get("label", "")).strip()
        path = str(item.get("path", "")).strip()
        if not label or not path:
            raise ProjectError(f"Entrada de 'menu' incompleta (need label+path): {item}")
        # las rutas del menú se guardan RELATIVAS a la raíz del sitio;
        # quien renderiza les agrega el basepath al construir la URL
        menu.append({"label": label, "path": path.lstrip("/")})

    return Site(
        root=os.path.abspath(root),
        format_version=int(version),
        title=str(data["title"]),
        author=str(data.get("author") or ""),
        language=str(data.get("language") or "es"),
        basepath=normalize_basepath(str(data.get("basepath") or "/")),
        theme=str(data.get("theme") or "default"),
        menu=menu,
    )


def validate_theme(site: Site) -> dict:
    """Verifica el CONTRATO de theme del proyecto y devuelve su theme.yaml.

    Requerido (docs/temas.md): theme.yaml con `name` y `stylesheet`, y las
    plantillas base/page/partials. Opcionales: post/index/tag/tags.html.j2
    (sin ellas el build degrada con comportamiento documentado).
    """
    if not os.path.isdir(site.theme_dir):
        available = (
            ", ".join(sorted(os.listdir(os.path.join(site.root, "themes"))))
            if os.path.isdir(os.path.join(site.root, "themes"))
            else "ninguno"
        )
        raise ProjectError(
            f"El theme '{site.theme}' no existe en {os.path.join(site.root, 'themes')}. "
            f"Themes en el proyecto: {available}."
        )
    theme_file = os.path.join(site.theme_dir, "theme.yaml")
    if not os.path.isfile(theme_file):
        raise ProjectError(f"El theme '{site.theme}' no tiene theme.yaml ({theme_file}).")
    with open(theme_file, encoding="utf-8") as f:
        try:
            theme_data = yaml.safe_load(f) or {}
        except yaml.YAMLError as e:
            raise ProjectError(f"theme.yaml de '{site.theme}' no es YAML válido: {e}") from e
    for key in ("name", "stylesheet"):
        if not theme_data.get(key):
            raise ProjectError(f"Falta '{key}' en theme.yaml de '{site.theme}'.")

    templates = site.theme_templates_dir
    missing = [t for t in REQUIRED_TEMPLATES if not os.path.isfile(os.path.join(templates, t))]
    if missing:
        raise ProjectError(
            f"El theme '{site.theme}' está incompleto: faltan las plantillas "
            f"obligatorias {', '.join(missing)} (ver docs/temas.md)."
        )
    return theme_data


def find_project(start: str = ".") -> str:
    """Busca hacia arriba desde `start` una carpeta con site.yaml."""
    current = Path(start).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / PROJECT_MARKER).is_file():
            return str(candidate)
    raise ProjectError(
        f"No hay proyecto de sitio en '{current}' ni en sus padres. "
        "Usá --root <carpeta> o creá uno con: ssg new <carpeta>"
    )


def config_dir() -> Path:
    """Carpeta de configuración de la app (librería de themes + estado)."""
    return theme_lib_dir().parent


def _recent_file() -> Path:
    env = os.environ.get("SSG_RECENT_FILE")
    if env:
        return Path(env).expanduser()
    return config_dir() / "recent.json"


def remember_project(root: str) -> None:
    """Registra un proyecto como reciente (MRU, máx 10, sin duplicados)."""
    path = str(Path(root).resolve())
    items = [p for p in recent_projects() if p != path]
    items.insert(0, path)
    file = _recent_file()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(items[:10], ensure_ascii=False), encoding="utf-8")


def recent_projects() -> list[str]:
    """Proyectos recientes que SIGUEN existiendo como proyectos válidos."""
    file = _recent_file()
    if not file.is_file():
        return []
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return [
        p for p in data
        if isinstance(p, str) and (Path(p) / PROJECT_MARKER).is_file()
    ][:10]


def scaffold_dir() -> Path:
    """Carpeta del scaffold dentro del paquete instalado."""
    return Path(__file__).parent / "scaffold"


def create_project(dest: str, title: str | None = None, theme: str = "default") -> str:
    """Crea un proyecto nuevo copiando el scaffold + el theme embebido elegido."""
    dest_path = Path(dest).resolve()
    if dest_path.exists() and any(dest_path.iterdir()):
        raise ProjectError(f"'{dest}' ya existe y no está vacía; elijo otra carpeta.")
    src = scaffold_dir()
    if not src.is_dir():
        raise ProjectError("El scaffold de la app está dañado (falta en el paquete).")
    theme_names = [t["name"] for t in all_themes()]
    if theme not in theme_names:
        raise ProjectError(
            f"Theme '{theme}' no disponible. Disponibles: "
            f"{', '.join(theme_names)}. (También podés crear el tuyo en "
            "themes/ del proyecto; ver docs/temas.md)"
        )

    title = (title or dest_path.name).strip() or "Mi sitio"
    shutil.copytree(src, dest_path)

    # el theme elegido se copia DENTRO del proyecto: el sitio es portable y
    # podés editar el CSS/plantillas sin tocar la app
    shutil.copytree(
        _source_theme(theme), dest_path / "themes" / theme, dirs_exist_ok=True
    )

    # reemplazamos los tokens del scaffold en los archivos de texto
    for file_path in dest_path.rglob("*"):
        if file_path.is_file() and file_path.suffix in {".yaml", ".md"}:
            text = file_path.read_text(encoding="utf-8")
            if "__TITLE__" in text or "__THEME__" in text:
                text = text.replace("__TITLE__", title).replace("__THEME__", theme)
                file_path.write_text(text, encoding="utf-8")

    gitignore = dest_path / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("site/\n__pycache__/\n", encoding="utf-8")
    return str(dest_path)


def _source_theme(name: str) -> Path:
    """Ubicación de un theme disponible (embebido o librería)."""
    builtin = themes_dir() / name
    if builtin.is_dir():
        return builtin
    lib = theme_lib_dir() / name
    if lib.is_dir():
        return lib
    raise ProjectError(
        f"Theme '{name}' desconocido. Disponibles: "
        f"{', '.join(t['name'] for t in all_themes())}."
    )


def add_theme(name: str, project_root: str) -> str:
    """Copia un theme de la app (embebido o instalado) a themes/ del proyecto."""
    src = _source_theme(name)
    dest = Path(project_root).resolve() / "themes" / name
    if dest.exists():
        raise ProjectError(f"El theme '{name}' ya está en el proyecto ({dest}).")
    shutil.copytree(src, dest)
    return str(dest)


def install_theme(path: str) -> str:
    """Instala un theme desde una carpeta local a la librería del usuario.
    Valida el contrato mínimo (docs/temas.md) antes de copiar."""
    src = Path(path).expanduser().resolve()
    if not src.is_dir():
        raise ProjectError(f"No existe la carpeta '{path}'.")
    missing = [
        t for t in REQUIRED_TEMPLATES if not (src / "templates" / t).is_file()
    ]
    if missing:
        raise ProjectError(
            f"'{src.name}' no es un theme válido: faltan "
            f"{', '.join(missing)} (ver docs/temas.md)."
        )
    data = {}
    theme_file = src / "theme.yaml"
    if theme_file.is_file():
        with open(theme_file, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
    name = str(data.get("name") or src.name)
    dest = theme_lib_dir() / name
    if dest.exists():
        raise ProjectError(f"El theme '{name}' ya está instalado ({dest}).")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dest)
    return str(dest)


def uninstall_theme(name: str) -> None:
    """Saca un theme de la librería del usuario (los embebidos de la app no)."""
    dest = theme_lib_dir() / name
    if not dest.is_dir():
        if (themes_dir() / name).is_dir():
            raise ProjectError(
                f"'{name}' es un theme de la app: no se desinstala. Para "
                f"sacarlo de un proyecto, borrá themes/{name}."
            )
        raise ProjectError(f"El theme '{name}' no está instalado en la librería.")
    shutil.rmtree(dest)


def list_project_themes(project_root: str) -> list[dict]:
    """Themes dentro del proyecto, marcando cuál está activo."""
    site = load_site(project_root)
    out = []
    for folder in _theme_folders(Path(site.root) / "themes"):
        meta = _theme_meta(folder)
        meta["source"] = "proyecto"
        meta["active"] = folder.name == site.theme
        out.append(meta)
    return out


def seed_content(project_root: str) -> str:
    """`ssg new` SIN path: siembra content/ de ejemplo en el proyecto actual."""
    site = load_site(project_root)
    src = scaffold_dir() / "content"
    dest = Path(site.root) / "content"
    if dest.exists() and any(dest.iterdir()):
        raise ProjectError(
            f"content/ ya existe y tiene archivos en {site.root}; "
            "escribí tus .md directamente."
        )
    shutil.copytree(src, dest, dirs_exist_ok=True)
    for file_path in dest.rglob("*.md"):
        text = file_path.read_text(encoding="utf-8")
        if "__TITLE__" in text:
            file_path.write_text(text.replace("__TITLE__", site.title), encoding="utf-8")
    return str(dest)


def use_theme(name: str, project_root: str) -> None:
    """Activa un theme del proyecto editando `theme:` en site.yaml."""
    site = load_site(project_root)
    theme_dir = Path(project_root).resolve() / "themes" / name
    if not theme_dir.is_dir():
        themes_root = Path(site.root) / "themes"
        in_project = sorted(p.name for p in themes_root.iterdir()) if themes_root.is_dir() else []
        raise ProjectError(
            f"El theme '{name}' no está en el proyecto. Agregalo primero: "
            f"ssg theme add {name} (en el proyecto: {', '.join(in_project) or 'ninguno'})"
        )
    config_path = Path(site.root) / PROJECT_MARKER
    text = config_path.read_text(encoding="utf-8")
    updated = re.sub(r"(?m)^theme:.*$", f"theme: {name}", text)
    config_path.write_text(updated, encoding="utf-8")
