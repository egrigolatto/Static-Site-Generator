"""Definición de un "proyecto de sitio".

Un proyecto es una carpeta reconocible por su `site.yaml` (v1). Este módulo:
  - carga y valida esa configuración (`load_site`),
  - detecta el proyecto desde el directorio actual (`find_project`),
  - crea proyectos nuevos desde el scaffold de la app (`create_project`).
"""

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FORMAT_VERSION = 1

PROJECT_MARKER = "site.yaml"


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
    """Verifica que el tema del proyecto exista y devuelve su theme.yaml."""
    if not os.path.isdir(site.theme_templates_dir):
        available = (
            ", ".join(sorted(os.listdir(os.path.join(site.root, "themes"))))
            if os.path.isdir(os.path.join(site.root, "themes"))
            else "ninguno"
        )
        raise ProjectError(
            f"El theme '{site.theme}' no tiene carpeta 'templates' en "
            f"{site.theme_dir}. Themes disponibles: {available}."
        )
    theme_file = os.path.join(site.theme_dir, "theme.yaml")
    theme_data = {}
    if os.path.isfile(theme_file):
        with open(theme_file, encoding="utf-8") as f:
            theme_data = yaml.safe_load(f) or {}
    theme_data.setdefault("stylesheet", "style.css")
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


def scaffold_dir() -> Path:
    """Carpeta del scaffold dentro del paquete instalado."""
    return Path(__file__).parent / "scaffold"


def create_project(dest: str, title: str | None = None) -> str:
    """Crea un proyecto nuevo copiando el scaffold. Devuelve la ruta."""
    dest_path = Path(dest).resolve()
    if dest_path.exists() and any(dest_path.iterdir()):
        raise ProjectError(f"'{dest}' ya existe y no está vacía; elijo otra carpeta.")
    src = scaffold_dir()
    if not src.is_dir():
        raise ProjectError("El scaffold de la app está dañado (falta en el paquete).")

    title = (title or dest_path.name).strip() or "Mi sitio"
    shutil.copytree(src, dest_path)

    # reemplazo el token __TITLE__ en los archivos de texto del scaffold
    for file_path in dest_path.rglob("*"):
        if file_path.is_file() and file_path.suffix in {".yaml", ".md"}:
            text = file_path.read_text(encoding="utf-8")
            if "__TITLE__" in text:
                file_path.write_text(text.replace("__TITLE__", title), encoding="utf-8")

    gitignore = dest_path / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("site/\n__pycache__/\n", encoding="utf-8")
    return str(dest_path)
