# Plan de tareas — Evolución a app gestora de sitios estáticos

> Última actualización: 2026-12-01
> Estado general: **Fase 0 completa** (rama `develop` activa; revisión en curso)
> Flujo: se trabaja en `develop`; merge a `main` y commits solo a pedido del usuario.
> Nota: `docs/` no se versiona (documentación local); el README debe ser
> autocontenido.

## Visión

Convertir el proyecto del curso en una **aplicación de terminal (TUI)** que
gestiona uno o más *proyectos de sitio*: crear un proyecto con un wizard
(nombre → plantilla → configuración), escribir contenido en Markdown con
preview en vivo, generar un sitio final portable (`site/`) y reabrir el
proyecto cuando se quiera editar. Las decisiones completas están en
`docs/decisions.md` y las herramientas usadas en `docs/herramientas.md`.

## Definición de terminado (toda tarea)

- [ ] Funciona y está verificado (manual o con tests si aplica)
- [ ] Suite de tests en verde (`./test.sh`)
- [ ] Documentación actualizada (`docs/`, este archivo)
- [ ] Desviaciones o nuevas decisiones registradas en `docs/decisions.md`

## Fase 0 — Profesionalización del repo ✅

- [x] T0.1 Separar la salida del repo: build genera `site/` (ignorado por git)
      en vez de `docs/`; eliminar `docs/` publicado y `build.sh`; Pages queda
      fuera del alcance del repo de la herramienta
  - Criterio de aceptación: `ssg build` produce `site/` completo y el repo no
    versiona archivos generados. **Logrado.**
- [x] T0.2 Reestructurar a paquete Python instalable
  - Componentes: `pyproject.toml`, `src/static_site_generator/` (módulos
    renombrados + `cli.py` + `builder.py`), `tests/` afuera de `src/`
  - Criterio de aceptación: `pip install -e ".[dev]"` funciona y el comando
    `ssg build` corre desde cualquier directorio. **Logrado.**
- [x] T0.3 Herramientas de calidad: `ruff` (lint), `.pre-commit-config.yaml`
      y CI de GitHub Actions (lint + 123 tests en cada push)
  - Criterio de aceptación: `ruff check .` sin errores; workflow visible en
    la pestaña Actions de GitHub. **Logrado en local; la corrida de CI en
    GitHub queda a la vista tras el push.**
- [x] T0.4 Documentación viva: `docs/herramientas.md` y `docs/decisions.md`
  - Criterio de aceptación: toda herramienta/dependencia está explicada (qué
    es, para qué la usamos) y cada decisión marcada Confirmado/Propuesto/
    Pendiente. **Logrado.**

## Fase 1 — Documentación de portfolio ✅ (pendiente de revisión)

- [x] T1.1 Reescribir `README.md`: propuesta de valor ("generador de sitios
      desde Markdown"), demo de comandos, badges (CI, MIT, Python, 0 deps),
      diagrama del pipeline, justificación de decisiones, roadmap v0.1
  - Criterio: un visitante entiende en 30 segundos qué hace la app cómo
    instalarla. **Logrado** (autocontenido: `docs/` local no se linka desde
    el repo)
- [x] T1.2 `docs/arquitectura.md`: 4 capas, mapa de objetos con sus
      responsabilidades, viaje de ejemplo paso a paso, recetario de
      extensión y matriz tests→módulos
  - Criterio: alguien que no tocó el curso puede ubicar dónde cambiar algo.
    **Logrado** (doc local)
- [x] T1.3 `docs/uso.md`: referencia del CLI actual (`ssg build`, flags,
      sintaxis soportada, troubleshooting)
  - **Logrado** (doc local)
- [x] T1.4 `CHANGELOG.md` formato Keep a Changelog, desde 0.0.1
  - Nota: el link "Releases v0.0.1" funcionará cuando se tagee el release
- [x] T1.5 `LICENSE` MIT + `CONTRIBUTING.md` (setup, estilo, flujo de ramas)

## Fase 2 — Formato de proyecto + plantillas ✅ (pendiente de revisión)

- [x] T2.1 `project.py`: `Site` (dataclass), `load_site` con validación
      (`format_version` = 1, `title` obligatorio, theme existente),
      `find_project` (hacia arriba desde cwd), `create_project` (scaffold)
- [x] T2.2 Scaffold embebido en el paquete: `site.yaml`, `content/` con
      ejemplo, `themes/default/` (base + page + post + partials Jinja,
      theme.yaml, style.css) y `.gitignore` del proyecto
- [x] T2.3 `builder.py` nuevo: front matter (`title/date/tags/draft/layout`),
      `render_page` + `build_project` (build limpio, assets theme+proyecto,
      borradores omitidos por default); eliminada la API legacy
      `generate_page(s)`; `template.html` ya no existe
- [x] T2.4 CLI: `ssg new <ruta> --title` y `ssg build --root --basepath
      --drafts`; `ProjectError` → exit 2 con mensaje accionable
- [x] T2.5 Migración: contenido del curso → `examples/demo/` (theme
      "classic" con el CSS original; dos posts con front matter de ejemplo)
- [x] T2.6 Tests: suite reescrita a modelo-proyecto (129 tests: scaffold,
      load/validate, build, basepath override, drafts, layouts, fallback h1)
  - Criterio de aceptación: "un proyecto scaffolded buildea al sitio
    completo" — **Logrado**: `ssg new` + `ssg build` en /tmp genera index +
    post con layout post, fecha/tags, menú con basepath y css copiado;
    `examples/demo` genera sus 5 páginas; wheel incluye el scaffold

## Fase 3 — Funciones de blog ✅ (pendiente de revisión)

- [x] T3.1 Home con "Últimas entradas": listado de posts ordenado por fecha
      desc (sin fecha al final), con resumen del primer párrafo (≤140 chars)
      y campo `summary:` explícito en front matter como override
- [x] T3.2 Páginas de tags automáticas: `tags/<slug>/index.html` (slug sin
      acentos), hub `tags/index.html` con contadores, chips de tags
      enlazados en el layout post
- [x] T3.3 Dedupe del h1 inicial en posts (plantilla ya muestra el título);
      fallbacks: theme sin `index/tag/tags.html.j2` → sin listing ni tags,
      nunca rompe
- [x] T3.4 Plantillas nuevas en scaffold + theme classic del demo
      (index/tag/tags + post actualizado, CSS de listados), menú "Etiquetas"
- [x] T3.5 Tests: 8 nuevos (orden por fecha, resumen derivado/explícito,
      hub con contadores, acentos en slugs, draft ausente en listing/tags,
      dedupe h1, theme sin plantillas de listing) → **137 OK**, ruff limpio
  - Fix de bug incluido: el strip de tags del resumen se comía el `<`
      literal de "Back Home" (regex ahora exige tag bien formada)
  - Criterio de aceptación: "navegás un sitio de prueba entre posts" —
    **Logrado**: demo genera 10 páginas (5 contenido + 4 tags + hub) con
    listing en home, links Back Home y chips navegables

## Fase 4 — Sistema de temas ✅ (pendiente de revisión)

- [x] T4.1 Themes embebidos de la app (`src/static_site_generator/themes/`):
      `default` (oscuro, look del curso) + `light` (papel/teal); el scaffold
      ya no contiene themes — `create_project(dest, title, theme)` copia el
      elegido dentro del proyecto (token `__THEME__` en site.yaml)
- [x] T4.2 Contrato de theme validado en build (`validate_theme`):
      theme.yaml (name+stylesheet) + plantillas obligatorias
      (base/page/partials header+footer); opcionales con degradación suave;
      errores accionables listando qué falta
- [x] T4.3 CLI: `ssg themes` (embebidos + instalados, con descripción),
      `ssg new --theme`, `ssg theme add|use|list|install|uninstall`;
      theme use reescribe solo `theme:` en site.yaml preservando comentarios
- [x] T4.4 Librería de themes de usuario (`~/.config/static-site-generator/themes`,
      override con `SSG_THEMES_HOME`): `theme install <path>` valida contrato
      y copia ahí; `theme add` busca embebidos O librería; `uninstall` solo
      toca la librería (los de la app no se borran)
- [x] T4.5 `docs/temas.md`: contrato, variables Jinja, receta "crear tu
      tema", comparación con otros SSGs (doc local)
- [x] T4.6 Tests: 16 nuevos (contratos, nuevos con theme X, add/use/install/
      uninstall/list, librería aislada por env var, theme embebido no
      desinstalable) → **161 OK**, ruff limpio, demo y wheel verificados
  - Criterio: "2 temas listos + selector" — **Logrado** (theme: en
    site.yaml + comando; activo siempre registrado en la config)
- [x] T4.7 Ajustes al pedido original del usuario: `ssg new` sin path seedea
      `content/` del proyecto actual; `theme add` sin nombre lista opciones

## Fase 5 — Preview y escritura ✅ (pendiente de revisión)

- [x] T5.1 `serve.py`: `LiveState` (rebuild con debounce), `enable_live_mode`
      (script + inyección idempotente del `<script>` live), `DevRequestHandler`
      (`/build-stamp` + server estático), `serve()` (build inicial,
      ThreadingHTTPServer, Observer de watchdog sobre content/themes/static/
      site.yaml, Ctrl-C limpio, error de puerto accionable)
- [x] T5.2 `ssg new post "Título" [--tags] [--draft] [--edit]`:
      `create_post` + `post_template.md` embebida (una carpeta por post,
      slug derivado del título, fecha de hoy; no pisa; `$EDITOR` opcional)
- [x] T5.3 `watchdog` a dependencias de runtime + documentada en
      `docs/herramientas.md` (qué es, por qué, descartados polling/inotify)
- [x] T5.4 Tests: `tests/test_serve.py` — 11 nuevos (create_post x5,
      inyección idempotente, stamps, debounce, endpoint HTTP real sobre
      ThreadingHTTPServer en puerto dinámico, .md roto no tumba rebuild)
      → **163 OK**, ruff limpio
- [x] T5.5 E2E real verificado: `ssg serve` en :8899 sobre proyecto nuevo →
      editar `content/index.md` → log muestra `↻ rebuild #2`,
      `/build-stamp` cambia, página servida incluye el poller
  - Bug atrapado por el e2e: `serve()` no llamaba `serve_forever()`
      (connect funcionaba por el backlog del kernel pero nunca respondía)
  - Criterio: "editás un .md y ves el browser recargarse" — **Logrado**
    (automatizado hasta el stamp; el reload visual es del navegador)

## Fase 6 — Interfaz TUI ✅ (pendiente de revisión)

- [x] T6.1 `tui.py`: App textual con 4 pantallas (Menú, Recientes, Wizard
      nuevo proyecto, Dashboard) + modales (prompt genérico, error)
- [x] T6.2 Dashboard: info del proyecto (título/theme/basepath/ruta), Build,
      Preview on/off (`PreviewServer`), Nuevo post (modal), Select de theme;
      el preview se apaga al salir de la pantalla
- [x] T6.3 Recientes: `remember_project`/`recent_projects` (MRU 10,
      `SSG_RECENT_FILE`), alimentados desde CLI (new/build) y la TUI
- [x] T6.4 `ssg` sin args abre la TUI; guard no-tty (ayuda + exit 0)
- [x] T6.5 Refactor: `PreviewServer` extraído de `serve()`; debounce del
      watcher como timer de arrastre (fix de evento perdido, con test de
      coalescencia determinístico y e2e start/watch/stop)
- [x] T6.6 Tests: 7 nuevos → **170 OK**, ruff limpio, demo OK
  - Criterio: "creás y reabrís un sitio sin tipear comandos" — **Logrado**
    en headless; la validación visual en terminal real (`ssg` a secas) es tuya

## Fase 7 — Release ✅ (pendiente de acciones del usuario)

- [x] T7.1 Versión 0.1.0 en `pyproject.toml` + `__version__`
- [x] T7.2 CHANGELOG reordenado: `[0.1.0] - 2026-12-02` con las fases F2-F6,
      Unreleased nuevo para v0.2
- [x] T7.3 Instalación desde GitHub documentada en README (`pipx install git+…`)
- [x] T7.4 Roadmap del README coherente con lo entregado (v0.1 ✅)
- [ ] T7.5 **Usuario**: push + tag `v0.1.0` + release en GitHub
- [ ] T7.6 **Usuario**: crear su blog real (`ssg` → Nuevo proyecto) y publicar
  - Criterio: "instalable desde GitHub y v0.1 etiquetado" — la parte de
    código está hecha; el tag/push y el dogfooding son tuyos

## Estado general

Todas las fases de código (F0-F7.4) completas: **170 tests, CI verde en
3.10/3.11/3.12, TUI, temas, preview con watch.**
