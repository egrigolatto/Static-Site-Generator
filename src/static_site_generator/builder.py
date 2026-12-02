"""Motor de construcción de proyectos de sitio.

Flujo (F3): site.yaml → content/*.md (front matter opcional) → dos pasadas:
  1. COLECCIÓN: cada .md → dict de página (título, html del parser, fecha,
     tags, layout resuelto). De acá sale también la lista `posts` ordenada.
  2. RENDER: cada página (y las páginas de tags generadas) pasa por su
     plantilla Jinja del theme activo → site/.
"""

import os
import re
import shutil
import unicodedata
from pathlib import Path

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

SUMMARY_MAX = 140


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


def slugify(text: str) -> str:
    """'Análisis profundo' → 'analisis-profundo' (para rutas de tags)."""
    text = unicodedata.normalize("NFKD", str(text))
    text = text.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _summary_from_html(content_html: str) -> str:
    """Primer párrafo, sin etiquetas, recortado: el resumen del listado.
    Solo quita etiquetas bien formadas (`<p>`, `</a>`...): un `<` literal
    en el texto (el parser no escapa HTML) NO debe comerse el resumen."""
    match = re.search(r"<p>(.*?)</p>", content_html, re.DOTALL)
    if not match:
        return ""
    text = re.sub(r"</?[a-zA-Z][^>]*>", "", match.group(1)).strip()
    return (text[:SUMMARY_MAX].rstrip() + "…") if len(text) > SUMMARY_MAX else text


def _strip_leading_h1(content_html: str) -> str:
    """En un post la plantilla ya muestra el título como <h1>; si el body
    empieza con el mismo h1 (costumbre heredada del curso), se lo quita
    para no duplicarlo."""
    return re.sub(r"^<div><h1>.*?</h1>", "<div>", content_html, count=1)


def _resolve_layout(site: Site, rel_path: str, metadata: dict) -> str:
    """Elige plantilla: layout explícito del front matter > index del sitio
    (si el theme tiene index.html.j2) > blog/** como post (si existe
    post.html.j2) > page. Siempre cae a un template que exista."""

    def exists(name):
        return os.path.isfile(os.path.join(site.theme_templates_dir, name))

    candidates = []
    if metadata.get("layout"):
        candidates.append(f"{metadata['layout']}.html.j2")
    if rel_path == "index.md":
        candidates.append("index.html.j2")
    if rel_path.startswith("blog/"):
        candidates.append("post.html.j2")
    candidates.append("page.html.j2")
    for candidate in candidates:
        if exists(candidate):
            return candidate
    raise ProjectError(
        f"El theme '{site.theme}' no tiene plantillas en "
        f"{site.theme_templates_dir} (buscó {candidates[-1]})."
    )


def _md_files(content_dir: str) -> list[str]:
    found = []
    for dirpath, _, filenames in os.walk(content_dir):
        for name in filenames:
            if name.endswith(".md"):
                found.append(os.path.join(dirpath, name))
    return sorted(found)


def collect_pages(site: Site, include_drafts: bool = False):
    """Pasada 1: lee cada .md y devuelve (páginas, borradores_omitidos)."""
    pages = []
    skipped = 0
    for md_path in _md_files(site.content_dir):
        post = frontmatter.load(md_path)
        metadata = post.metadata or {}
        if metadata.get("draft") and not include_drafts:
            skipped += 1
            continue

        rel = os.path.relpath(md_path, site.content_dir).replace(os.sep, "/")
        layout = _resolve_layout(site, rel, metadata)
        body = markdown_to_html_node(post.content).to_html()
        body = _rewrite_content_urls(body, site.basepath)
        if layout == "post.html.j2":
            body = _strip_leading_h1(body)

        title = str(metadata.get("title") or "").strip()
        if not title:
            title = extract_title(post.content)

        date_value = metadata.get("date")
        if date_value is not None and not isinstance(date_value, str):
            date_value = str(date_value)  # yaml → datetime.date

        output_rel = rel[: -len(".md")] + ".html"
        summary = str(metadata.get("summary") or "").strip()
        if not summary and layout == "post.html.j2":
            summary = _summary_from_html(body)
        pages.append(
            {
                "title": title,
                "content_html": body,
                "summary": summary,
                "date": date_value,
                "tags": [
                    {"name": str(t), "slug": slugify(str(t))}
                    for t in metadata.get("tags") or []
                ],
                "layout": layout,
                "output": output_rel,
                "url": site.basepath + output_rel,
                "source": rel,
                "is_home": rel == "index.md",
            }
        )

    pages.sort(key=lambda p: p["output"])
    return pages, skipped


def posts_of(pages: list) -> list:
    """Los posts (páginas con layout post), más recientes primero; los que
    no tienen fecha quedan al final."""
    posts = [p for p in pages if p["layout"] == "post.html.j2"]
    posts.sort(
        key=lambda p: (p["date"] is not None, p["date"] or ""), reverse=True
    )
    return [
        {
            "title": p["title"],
            "url": p["url"],
            "date": p["date"],
            "summary": p.get("summary") or _summary_from_html(p["content_html"]),
            "tags": p["tags"],
        }
        for p in posts
    ]


def _site_context(site: Site, theme: dict) -> dict:
    return {
        "title": site.title,
        "author": site.author,
        "language": site.language,
        "basepath": site.basepath,
        "menu": [
            {"label": item["label"], "url": site.basepath + item["path"]}
            for item in site.menu
        ],
    }


def tag_pages_for(site: Site, pages: list, posts: list, templates_dir: str):
    """Páginas generadas: una por etiqueta + hub /tags/ (si hay templates)."""
    generated = []
    tags_with_posts = {}
    for p in pages:
        if p["layout"] != "post.html.j2":
            continue
        for tag in p["tags"]:
            tags_with_posts.setdefault(tag["slug"], {"name": tag["name"], "posts": []})
            tags_with_posts[tag["slug"]]["posts"].append(p)

    if os.path.isfile(os.path.join(templates_dir, "tag.html.j2")):
        for slug, info in sorted(tags_with_posts.items()):
            rows = posts_of(info["posts"])
            generated.append(
                {
                    "kind": "tag",
                    "tag_name": info["name"],
                    "output": f"tags/{slug}/index.html",
                    "url": site.basepath + f"tags/{slug}/index.html",
                    "title": f"Etiquetas: {info['name']}",
                    "posts": rows,
                    "all_tags": [],
                }
            )

    if os.path.isfile(os.path.join(templates_dir, "tags.html.j2")):
        all_tags = [
            {
                "name": info["name"],
                "url": site.basepath + f"tags/{slug}/index.html",
                "count": len(info["posts"]),
            }
            for slug, info in sorted(tags_with_posts.items())
        ]
        generated.append(
            {
                "kind": "tags_hub",
                "output": "tags/index.html",
                "url": site.basepath + "tags/index.html",
                "title": "Etiquetas",
                "posts": [],
                "all_tags": all_tags,
            }
        )
    return generated


def render_to_html(env, site: Site, theme: dict, page: dict, posts: list) -> str:
    """Construye el contexto Jinja y renderiza la plantilla de la página."""
    context = {
        "site": _site_context(site, theme),
        "theme": theme,
        "posts": posts,
        "all_tags": page.get("all_tags", []),
        "page": {
            "title": page["title"],
            "content": page.get("content_html", ""),
            "date": page.get("date"),
            "tags": page.get("tags", []),
            "tag_name": page.get("tag_name"),
            "source": page.get("source", ""),
            "url": page["url"],
            "basepath": site.basepath,
            "is_home": page.get("is_home", False),
        },
    }
    return env.get_template(page["layout"]).render(context)


def build_project(root: str, basepath: str | None = None, include_drafts: bool = False) -> dict:
    """Construye todo el proyecto en `<proyecto>/site/`.

    basepath: si se pasa, pisa la configuración de site.yaml para esta
    corrida (útil para generar variantes destino otro hosting).
    Devuelve {"generated": n, "skipped_drafts": n, "tags": n}.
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

    # 2. colecciones
    env = Environment(
        loader=FileSystemLoader(site.theme_templates_dir),
        undefined=StrictUndefined,
        autoescape=True,  # títulos/metadatos van escapados; el HTML del
        # parser entra explícitamente con |safe en las plantillas
    )
    pages, skipped = collect_pages(site, include_drafts)
    posts = posts_of(pages)

    # 3. render de páginas de contenido
    generated = 0
    for page in pages:
        html = render_to_html(env, site, theme, page, posts)
        _write(site.output_dir, page["output"], html)
        generated += 1
        print(f"  {page['output']}")

    # 4. páginas de tags
    tag_pages = tag_pages_for(site, pages, posts, site.theme_templates_dir)
    for tag_page in tag_pages:
        layout = {
            "tag": "tag.html.j2",
            "tags_hub": "tags.html.j2",
        }[tag_page["kind"]]
        html = render_to_html(
            env,
            site,
            theme,
            {**tag_page, "layout": layout, "content_html": "", "is_home": False},
            tag_page["posts"],
        )
        _write(site.output_dir, tag_page["output"], html)
        generated += 1
        print(f"  {tag_page['output']} (tag)")

    n_tags = sum(1 for t in tag_pages if t["kind"] == "tag")
    summary = {"generated": generated, "skipped_drafts": skipped, "tags": n_tags}
    extra = f", {skipped} borradores omitidos" if skipped else ""
    print(f"Sitio generado: {generated} páginas{extra}")
    return summary


def _write(output_dir, rel_path, html):
    out_path = os.path.join(output_dir, rel_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)


# --- escritura de contenido --------------------------------------------------


def create_post(root: str, title: str, tags=None, draft: bool = False) -> str:
    """Crea content/blog/<slug>/index.md desde la plantilla del scaffold.

    Devuelve la ruta del archivo nuevo. Lanza ProjectError si el slug ya
    existe (no pisa contenido).
    """
    from datetime import date

    site = load_site(root)
    if not title or not title.strip():
        raise ProjectError("El post necesita un título.")
    slug = slugify(title)
    if not slug:
        raise ProjectError(f"El título '{title}' no produce una ruta válida.")

    dest = Path(site.content_dir) / "blog" / slug / "index.md"
    if dest.exists():
        raise ProjectError(f"Ya existe un post en {dest} (elegí otro título).")

    template = (Path(__file__).parent / "post_template.md").read_text(encoding="utf-8")
    content = (
        template.replace("__TITLE__", title.strip())
        .replace("__DATE__", date.today().isoformat())
    )
    if tags:
        content = content.replace(
            "tags: []", "tags: [" + ", ".join(str(t) for t in tags) + "]"
        )
    if draft:
        content = content.replace("summary:", "draft: true\nsummary:", 1)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content, encoding="utf-8")
    return str(dest)


# --- API heredada del curso --------------------------------------------------


def copy_directory(src, dst):
    """Borra dst y copia src encima (build limpio de una sola carpeta)."""
    if os.path.exists(dst):
        shutil.rmtree(dst)
    merge_directory(src, dst)
    print(f"Copied directory {src} -> {dst}")
