# Changelog

Todas las notas de cambio para este proyecto siguen el formato
[Keep a Changelog](https://keepachangelog.com/es/1.1.0/), y el proyecto
adhiere a [Versionado Semántico](https://semver.org/lang/es/).

## [Unreleased]

### Planificado (v0.2)
- RSS/Atom, resaltado de sintaxis, más themes
- Mejoras de TUI (atajos, feedback de build en vivo)
- Plantilla de repo generable (proyecto + Actions de deploy)

## [0.1.0] - 2026-12-02

### Corregido
- TUI: "Abrir reciente" crasheaba (id de botón construido con una ruta; los
  ids de textual no aceptan `/` ni `.`). Reportado durante el dogfooding del
  usuario; con test de regresión que ejercita el flujo completo del menú

### Añadido (Fase 6 — interfaz TUI)
- `ssg` sin argumentos abre la app interactiva (textual): menú principal,
  recientes (MRU persistente), abrir por ruta, wizard de proyecto nuevo
  (carpeta → título → theme) y dashboard del proyecto (build, preview
  on/off con watchdog, nuevo post por modal, selector de theme)
- Lista de **proyectos recientes** en `~/.config/static-site-generator/recent.json`
  (override `SSG_RECENT_FILE`), filtrada a proyectos que aún existen
- `PreviewServer` (start/stop gobernable) extraído de `serve()` para la TUI
  sin bloquear; puerto dinámico como fallback si el 8888 está ocupado
- Debounce del watcher reescrito como **timer de arrastre**: una ráfaga de
  eventos → un rebuild tras la calma (el diseño anterior descartaba
  cambios que llegaban dentro de la ventana — bug atrapado por test)
- Nueva dependencia de runtime: `textual` (documentada en `docs/herramientas.md`)

### Añadido (Fase 5 — preview y escritura)
- `ssg serve`: buildea, sirve `site/` en localhost, y con `watchdog`
  reconstruye al editar `content/`, `themes/`, `static/` o `site.yaml`
  (debounce 250 ms); recarga automática del navegador vía polling de
  `/build-stamp` cada 700 ms (sin websockets; el script live se inyecta
  solo en modo serve)
- `ssg new post "Título" [--tags a,b] [--draft] [--edit]`: crea
  `content/blog/<slug>/index.md` desde la plantilla de post (título, fecha
  de hoy); `--edit` abre `$EDITOR` si existe; nunca pisa un post existente
- Un error de contenido en el watch no tumba el servidor (avisa y sigue)
- Nueva dependencia de runtime: `watchdog` (documentada en
  `docs/herramientas.md`)

### Añadido (Fase 4 — sistema de temas)
- Themes embebidos en la app (`src/static_site_generator/themes/`):
  `default` (oscuro cálido, heredero del look del curso) y `light` (papel
  claro, acento teal)
- `ssg new --theme <x>`: elige qué theme se instala en el proyecto
  (embebido o de la librería); sin path, `ssg new` siembra `content/` de
  ejemplo en el proyecto actual
- `ssg themes`: lista embebidos + instalados (con descripción y fuente)
- `ssg theme add <x>`: copia un theme al proyecto; `ssg theme use <x>`: lo
  activa (edita `theme:` en site.yaml preservando comentarios);
  `ssg theme list`: themes del proyecto marcando el activo
- **Librería de themes de usuario** (`~/.config/static-site-generator/themes`,
  override `SSG_THEMES_HOME`): `ssg theme install <path>` valida el contrato
  y copia ahí; `ssg theme uninstall <x>` la administra (embebidos protegidos)
- Contrato de theme formalizado y VALIDADO: `theme.yaml` (name, stylesheet) +
  plantillas obligatorias (base, page, partials header/footer); opcionales
  con degradación suave. Documentado en `docs/temas.md`

### Añadido (Fase 3 — funciones de blog)
- Home (`index.md`) lista automáticamente los posts en "Últimas entradas",
  ordenados por fecha (desc; sin fecha al final), con resumen del primer
  párrafo recortado a 140 caracteres
- Páginas de tags generadas automáticamente (`tags/<slug>/index.html`,
  slugs sin acentos) + hub `tags/index.html` con contadores; los chips de
  tags de cada post enlazan a su página
- Campo `summary:` en el front matter para fijar el resumen del listado
  (si falta, se deriva del primer párrafo)
- Los posts bajo `blog/` eliminan el h1 duplicado del body cuando la
  plantilla ya muestra el título, y usan la fecha/tags del front matter
- El theme puede omitir `index/tag/tags.html.j2`: el build退化 a `page` y
  no genera páginas de tags (fallback documentado)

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
- CI: matriz Python 3.10/3.11/3.12 (valida `requires-python` de verdad) y
  paso e2e de humo (`ssg build --root examples/demo` + asserts al HTML)
- **Breaking (interno)**: eliminada la API `generate_page`/
  `generate_pages_recursive` basada en `template.html` con `{{ Title }}`;
  el pipeline es ahora `load_site → render_page → build_project`.
  El repo raíz ya no es un proyecto: el ejemplo vive en `examples/demo/`

### Planificado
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

[Unreleased]: https://github.com/egrigolatto/Static-Site-Generator/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/egrigolatto/Static-Site-Generator/releases/tag/v0.1.0
[0.0.1]: https://github.com/egrigolatto/Static-Site-Generator/releases/tag/v0.0.1
