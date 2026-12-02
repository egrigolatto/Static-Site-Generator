# Static Site Generator

> Una app de terminal que crea y construye sitios web completos desde Markdown — listos para publicar en cualquier hosting.

[![CI](https://github.com/egrigolatto/Static-Site-Generator/actions/workflows/ci.yml/badge.svg)](https://github.com/egrigolatto/Static-Site-Generator/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

## Qué es

Una herramienta que gestiona **proyectos de sitio**: creás uno con un comando,
escribís tu contenido en archivos Markdown (con metadatos opcionales al estilo
front matter), y la app produce un sitio HTML completo — páginas, navegación,
estilos — en una carpeta `site/` autocontenida, lista para subir a GitHub
Pages, Netlify, S3 o donde quieras.

El **parser de Markdown es propio** (no usa markdown-it, mistune ni Pandoc):
es el corazón del proyecto y la razón por la que entender/extender el sistema
está documentado a nivel de token.

**Estado**: `v0.1.0` — motor de conversión, CLI completo y **app TUI** (menú, recientes, wizard de proyecto nuevo, dashboard con build/preview/posts/temas). Ver [Roadmap](#roadmap).

## Instalar

```bash
# desde GitHub (recomendado): con pipx o un venv
pipx install "git+https://github.com/egrigolatto/Static-Site-Generator.git"
# o, en el repo:
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
```

## Demo

La vía interactiva (abrís la app sin argumentos y te guía):

```bash
ssg          # menú → Nuevo proyecto → wizard → dashboard (build, preview, posts, temas)
```

Vía CLI (la misma librería, scripteable):

```bash
# instalar la app (una vez)
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
export PATH="$PWD/.venv/bin:$PATH"        # o activá el venv

# crear un sitio nuevo (opcional: --theme light; `ssg themes` lista los que hay)
ssg new mi-blog --title "Blog de Prueba" --theme default

# escribir: un post desde plantilla (usa la fecha de hoy; --edit abre $EDITOR)
ssg new post "Hola mundo" --tags blog --edit

# construir y previsualizar con recarga automática al editar
ssg serve --root mi-blog        # → http://localhost:8888
ssg build --root mi-blog --basepath /mi-blog/   # p. ej. para Pages
```

El repo incluye un proyecto de ejemplo completo en `examples/demo/`
(el sitio del tutorial, ya migrado al formato v1).

## Anatomía de un proyecto

```
mi-blog/
├── site.yaml          ← configuración + marcador de proyecto (format_version: 1)
├── content/
│   ├── index.md       ← cualquier .md se convierte en .html espejo
│   └── blog/
│       └── hola-mundo.md   ← front matter: title, date, tags, summary, draft, layout
├── themes/
│   └── default/
│       ├── theme.yaml      # name + stylesheet (contrato validado)
│       ├── templates/      ← Jinja2: base, page, post, index, tag(s), partials
│       └── static/         ← css e imágenes del tema
└── site/              ← SALIDA del build (gitignored, regenerable)
```

La app trae themes embebidos (`default` oscuro cálido, `light` papel claro);
al crear un proyecto se copia el elegido **dentro** del proyecto: el sitio
queda portable y podés editar su CSS/plantillas sin tocar la app. Contrato
para crear el tuyo: `docs/temas.md` (local) — o `ssg theme add default` y
partís de una base.

## Cómo funciona

```
 markdown          modelo de contenido        modelo HTML           plantilla
┌────────────┐     ┌──────────────────┐      ┌───────────────┐    ┌──────────┐
│ ## título  │ ──▶ │ TextNode         │  ──▶ │ HTMLNode      │ ─▶ │ Jinja2   │──▶ site/
│ **bold**   │     │ (TEXT, BOLD,     │ tra- │  ├ LeafNode   │    │ themes/*/│    *.html
│ ![a](b.png)│     │  LINK, IMAGE...) │      │  └ ParentNode │    │ *.html.j2│    + assets
└────────────┘     │ + front matter   │      │ (recursivo)   │    └──────────┘
                   └──────────────────┘      └───────────────┘
   bloque a bloque    bridge:                 un solo .to_html()   header/main/
   (block_parser)     text_node_to_html_node  del árbol            footer + menú
```

1. **`site.yaml`** define el proyecto (título, tema, basepath, menú);
   `frontmatter` agrega metadatos por página.
2. **`block_parser`** divide el documento en bloques y clasifica cada uno
   (heading, párrafo, código, quote, listas, imagen).
3. **`inline_parser`** trabaja el texto de cada bloque con regex y splits
   ordenados: imágenes/links → code → bold → italic.
4. El resultado son **`TextNode`s** (semántica pura) que el **bridge**
   traduce a **`LeafNode`/`ParentNode`** (presentación HTML anidada).
5. **Jinja2** inyecta ese árbol en la plantilla del tema (`page.html.j2` o
   `post.html.j2`, según front matter o ubicación) que aporta
   header/main/footer, título, estilos y navegación con el `basepath`.

Cada capa tiene sus tests (170) porque son independientes: el parser no
conoce HTML, los nodos no conocen Markdown, y las plantillas no conocen
nada — solo reciben strings.

## Por qué las decisiones

- **Parser propio**: entender (y testear) exactamente cómo Markdown se
  vuelve HTML, en vez de envolver una librería. El motor sigue sin
  dependencias de Markdown; solo se usan 3 utilidades estándar del
  ecosistema (Jinja2, PyYAML, python-frontmatter).
- **Dos modelos de datos**: separar contenido (`TextNode`) de presentación
  (`HTMLNode`) es lo que permite cambiar temas sin tocar el parseo.
- **Proyecto = carpeta**: tu contenido es tuyo, no de la app. Los `.md` y
  `site.yaml` sobreviven a cualquier herramienta; `ssg` sabe reabrirlos.
- **`site/` gitignored**: todo se regenera; el repo versiona fuentes.

## Roadmap

| Versión | Qué agrega |
| --- | --- |
| v0.1 ✅ | Formato de proyecto, front matter, plantillas/temas, listing de posts, tags, `serve --watch`, `new post` e **interfaz TUI** (menú, recientes, wizard, dashboard) |
| v0.2+ | Páginas de listado por tag refinadas, RSS, resaltado de sintaxis, más temas, plantilla de repo generable |

Detalle en `CHANGELOG.md`.

## Estructura del repo

```
src/static_site_generator/
├── htmlnode.py        # HTMLNode, LeafNode, ParentNode (presentación)
├── textnode.py        # TextNode, TextType, puente a HTMLNode
├── inline_parser.py   # regex de links/imágenes + splits por delimitadores
├── block_parser.py    # bloques, tipos → markdown_to_html_node
├── project.py         # site.yaml v1: cargar, validar, crear (scaffold)
├── builder.py         # render de páginas + build_project → site/ + create_post
├── serve.py           # preview con watchdog + recarga automática (F5)
├── cli.py             # comando `ssg` (new, new post, build, serve, themes, theme …)
├── post_template.md   # plantilla que usa `ssg new post`
├── scaffold/          # proyecto plantilla que copia `ssg new`
└── themes/            # themes embebidos: default (oscuro), light (papel)
tests/                 # 170 tests (unittest)
examples/demo/         # proyecto de ejemplo (el sitio del tutorial)
```

## Desarrollo

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"   # app + ruff
./test.sh                           # suite completa (usa el .venv si existe)
.venv/bin/ruff check .              # lint
./main.sh                           # build examples/demo + servidor preview :8888
```

Guía de contribución: [CONTRIBUTING.md](CONTRIBUTING.md).

## Licencia

[MIT](LICENSE) — usalo, modificalo, rompelo.
