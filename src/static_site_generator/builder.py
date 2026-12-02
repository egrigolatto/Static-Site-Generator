"""Motor de construcción de proyectos de sitio.

Flujo: site.yaml → content/*.md (con front matter opcional) → plantillas
Jinja2 del theme activo → sitio estático completo en site/.
"""

import os
import shutil

import frontmatter
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from static_site_generator.block_parser import markdown_to_html_node
from static_site_generator.project import (
    ProjectError,
    Site,
    load_site,
    normalize_basepath,
    validate_theme,
)


def extract_title(markdown: str) -> str:
    """Primera línea '# ...' del documento. Usada como título cuando el
    front matter no define uno (comportamiento heredado del curso)."""
    for line in markdown.split("\n"):
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip()
    raise ValueError(
        "la página no define 'title' en el front matter ni tiene un "
        "encabezado '# Título'"
    )


def merge_directory(src, dst):
    """Copia src sobre dst sin borrar lo ya existente (fusiona)."""
    os.makedirs(dst, exist_ok=True)
    for item in os.listdir(src):
        src_path = os.path.join(src, item)
        dst_path = os.path.join(dst, item)
        if os.path.isfile(src_path):
            shutil.copy(src_path, dst_path)
        else:
            merge_directory(src_path, dst_path)


def _rewrite_content_urls(html: str, basepath: str) -> str:
    """Rutas absolutas del contenido generado → relativas al basepath.
    (Las plantillas ya usan la variable basepath; esto cubre el HTML que
    produce el parser a partir de los links/imágenes del markdown.)"""
    return html.replace('href="/', f'href="{basepath}').replace(
        'src="/', f'src="{basepath}'
    )


def _select_layout(rel_path: str, metadata: dict) -> str:
    """Qué plantilla usa la página: front matter `layout` manda; si no,
    todo lo que vive bajo blog/ se trata como post."""
    explicit = metadata.get("layout")
    if explicit:
        return f"{explicit}.html.j2"
    if rel_path.startswith("blog/"):
        return "post.html.j2"
    return "page.html.j2"


def render_page(env: Environment, site: Site, theme: dict, md_path: str, include_drafts=False):
    """Renderiza un .md del proyecto.

    Devuelve (ruta_relativa_salida, html) o None si es borrador y no se
    piden borradores.
    """
    rel = os.path.relpath(md_path, site.content_dir).replace(os.sep, "/")
    post = frontmatter.load(md_path)
    metadata = post.metadata or {}

    if metadata.get("draft") and not include_drafts:
        return None

    content_html = _rewrite_content_urls(
        markdown_to_html_node(post.content).to_html(), site.basepath
    )
    title = str(metadata.get("title") or "").strip()
    if not title:
        title = extract_title(post.content)

    date_value = metadata.get("date")
    if date_value is not None and not isinstance(date_value, str):
        # yaml parsea fechas como datetime.date/datetime
        date_value = str(date_value)

    output_rel = rel[: -len(".md")] + ".html"
    context = {
        "site": {
            "title": site.title,
            "author": site.author,
            "language": site.language,
            "basepath": site.basepath,
            "menu": [
                {"label": item["label"], "url": site.basepath + item["path"]}
                for item in site.menu
            ],
        },
        "theme": theme,
        "page": {
            "title": title,
            "content": content_html,
            "date": date_value,
            "tags": metadata.get("tags") or [],
            "source": rel,
            "url": site.basepath + output_rel,
            "basepath": site.basepath,
            "is_home": rel == "index.md",
        },
    }
    template_name = _select_layout(rel, metadata)
    try:
        template = env.get_template(template_name)
    except Exception as e:
        raise ProjectError(
            f"El theme '{site.theme}' no tiene la plantilla '{template_name}' "
            f"(usada por {rel})."
        ) from e
    return output_rel, template.render(context)


def build_project(root: str, basepath: str | None = None, include_drafts: bool = False) -> dict:
    """Construye todo el proyecto en `<proyecto>/site/`.

    basepath: si se pasa, pisa la configuración de site.yaml (útil para
    generar una variante destino otro hosting sin editar archivos).
    Devuelve {"generated": n, "skipped_drafts": n}.
    """
    site = load_site(root)
    if basepath is not None:
        site.basepath = normalize_basepath(basepath)
    theme = validate_theme(site)

    if not os.path.isdir(site.content_dir):
        raise ProjectError(f"El proyecto no tiene carpeta 'content/': {site.root}")

    print(f"Construyendo '{site.title}' ({site.root}) → {site.output_dir}")
    print(f"  theme: {site.theme} · basepath: {site.basepath}")

    # build limpio: la salida siempre se regenera desde cero
    if os.path.exists(site.output_dir):
        shutil.rmtree(site.output_dir)
    os.makedirs(site.output_dir)

    # 1. assets del theme y, encima, los propios del proyecto (si existen)
    if os.path.isdir(site.theme_static_dir):
        merge_directory(site.theme_static_dir, site.output_dir)
    if os.path.isdir(site.static_dir):
        merge_directory(site.static_dir, site.output_dir)

    # 2. páginas
    env = Environment(
        loader=FileSystemLoader(site.theme_templates_dir),
        undefined=StrictUndefined,
        autoescape=True,  # títulos y textos del front matter van escapados;
        # el HTML del parser entra explícitamente con |safe en las plantillas
    )
    generated = 0
    skipped = 0
    for dirpath, _, filenames in os.walk(site.content_dir):
        for name in sorted(filenames):
            if not name.endswith(".md"):
                continue
            result = render_page(env, site, theme, os.path.join(dirpath, name), include_drafts)
            if result is None:
                skipped += 1
                continue
            output_rel, html = result
            out_path = os.path.join(site.output_dir, output_rel)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html)
            generated += 1
            print(f"  {output_rel}")

    summary = {"generated": generated, "skipped_drafts": skipped}
    extra = f", {skipped} borradores omitidos" if skipped else ""
    print(f"Sitio generado: {generated} páginas{extra}")
    return summary


# --- API heredada del curso --------------------------------------------------


def copy_directory(src, dst):
    """Borra dst y copia src encima (build limpio de una sola carpeta)."""
    if os.path.exists(dst):
        shutil.rmtree(dst)
    merge_directory(src, dst)
    print(f"Copied directory {src} -> {dst}")
