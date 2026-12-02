# Changelog

Todas las notas de cambio para este proyecto siguen el formato
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/), y el proyecto
adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

### Añadido (Fase 2 — formato de proyecto)
- Modelo "proyecto de sitio": `site.yaml` versionado (`format_version: 1`)
  con título, autor, idioma, basepath, theme y menú; validación con errores
  accionables (`ProjectError`)
- Comando `ssg new <carpeta>`: crea un proyecto desde el scaffold embebido
  (config, contenido de ejemplo, theme `default` con templates Jinja + CSS)
- Front matter en los `.md`: `title`, `date`, `tags`, `draft`, `layout`
  (todo opcional; sin él se conserva el comportamiento heredado del curso)
- Plantillas Jinja2 por theme: `base.html.j2` con header (título + menú),
  `main` y footer vía includes; layouts `page`/`post`; el layout `post` se
  aplica automáticamente a `blog/**`
- `ssg build` opera sobre proyectos: `--root` (o búsqueda de `site.yaml`
  hacia arriba), `--basepath` como override de corrida, `--drafts`
- Proyecto de ejemplo migrado a `examples/demo/` (theme `classic` con el
  CSS del curso); los assets ahora vienen de `themes/<theme>/static/` +
  `static/` del proyecto
- Dependencias de runtime: Jinja2, PyYAML, python-frontmatter (documentadas
  en `docs/herramientas.md`)

### Cambiado
- **Breaking (interno)**: eliminada la API `generate_page`/
  `generate_pages_recursive` basada en `template.html` con `{{ Title }}`;
  el pipeline es ahora `load_site → render_page → build_project`.
  El repo raíz ya no es un proyecto: el ejemplo vive en `examples/demo/`

### Planificado
- Funciones de blog: listado de posts por fecha en la home, páginas de tags (F3)
- Sistema de temas formal + 2 temas pulidos (F4)
- `ssg serve --watch` con recarga automática y `$EDITOR` (F5)
- Interfaz TUI con wizard de creación de proyectos (F6)

## [0.0.1] - 2026-12-01

### Añadido
- Empaquetado instalable (`pyproject.toml`): comando `ssg` vía
  `pip install -e ".[dev]"`
- CLI transitorio `ssg build` con `--basepath` y `--root`
- CI en GitHub Actions (ruff + suite de 123 tests) en `main` y `develop`
- Configuración de `ruff` y hooks de `pre-commit`
- Documentación del motor de conversión Markdown → HTML con parser propio
  (sin dependencias de runtime):
  - Modelo de contenido: `TextNode` + enum `TextType` con conversión a
    `LeafNode`
  - Modelo de presentación: `HTMLNode` base con `LeafNode` y `ParentNode`
    (serialización recursiva)
  - Parser inline: delimitadores (bold/italic/code), imágenes y links vía
    regex con lookbehind
  - Parser de bloques: headings (h1-h6), párrafos, code blocks, quotes,
    listas ordenadas/sin orden, imágenes solitarias
  - Generación de páginas: `content/ → site/` preservando estructura,
    extracción de título, reescritura de rutas para hosting en subcarpeta
- Suite de tests con `unittest` (123 casos), incluyendo tests de sistema de
  archivos con directorios temporales

[Unreleased]: https://github.com/egrigolatto/Static-Site-Generator/compare/v0.0.1...HEAD
[0.0.1]: https://github.com/egrigolatto/Static-Site-Generator/releases/tag/v0.0.1
