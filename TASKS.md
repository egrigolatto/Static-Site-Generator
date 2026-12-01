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

## Fase 1 — Documentación de portfolio (desglosada)

- [ ] T1.1 Reescribir `README.md`: propuesta de valor ("creá sitios estáticos
      editando Markdown"), demo de uso en 3 comandos, badges de CI/licencia,
      links a `docs/`, capturas a futuro
  - Criterio: un visitante entiende en 30 segundos qué hace la app cómo
    instalarla
- [ ] T1.2 `docs/arquitectura.md`: el flujo completo de clases y funciones
      (markdown → bloques → TextNode → HTMLNode → plantillas → `site/`) con
      diagrama, responsabilidades de cada módulo y de la app vs. el proyecto
  - Criterio: alguien que no tocó el curso puede ubicar dónde cambiar algo
- [ ] T1.3 `docs/uso.md`: referencia del CLI actual (`ssg build`, flags)
  - Criterio: cubre todos los comandos que existen hoy
- [ ] T1.4 `CHANGELOG.md` con formato Keep a Changelog, desde 0.0.1
- [ ] T1.5 `LICENSE` MIT + `CONTRIBUTING.md` breve (cómo correr tests/lint)

## Fases 2-7 (hoja de ruta — se desglosan al comenzar)

- [ ] **Fase 2 — Formato de proyecto + motor**: `site.yaml` versionado,
      front matter, plantillas Jinja2 con header/main/footer, `ssg new` crea
      proyectos scaffold, migrar el contenido actual a tema/proyecto de
      ejemplo
- [ ] **Fase 3 — Funciones de blog**: listado por fecha, páginas de tags,
      borradores (`draft`), menú desde configuración
- [ ] **Fase 4 — Temas**: contrato de tema (`themes/<nombre>/`), 2 temas
      incluidos ("classic" heredado del curso + oscuro)
- [ ] **Fase 5 — Preview y escritura**: `ssg serve --watch` con recarga
      automática, `ssg new post` abre `$EDITOR`, mensajes de error amigables
- [ ] **Fase 6 — TUI**: app interactiva (textual) con menú principal,
      recientes, wizard de creación paso a paso y dashboard del proyecto
- [ ] **Fase 7 — Dogfooding y release**: blog personal real con la app,
      instalación desde GitHub documentada, tag v0.1
