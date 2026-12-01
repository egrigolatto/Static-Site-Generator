# Decisiones del proyecto

> Estado de cada decisión: **Confirmado** (acordado con el usuario),
> **Propuesto** (recomendación del asistente, revisable), **Pendiente** (a definir).

## Dirección general

| Decisión | Estado | Justificación / contexto |
| --- | --- | --- |
| Evolucionar el proyecto del curso a una **app gestora de sitios**: el repo pasa a ser la herramienta, y cada sitio es una carpeta de proyecto creada/reabierta/buildeada por la app | **Confirmado** | Objetivo: blog propio + pieza de portfolio + uso por terceros sin programación en el futuro |
| La app produce sitios **autocontenidos y portables** (`site/`), y el deploy NO es función de la app | **Confirmado** | "me lo llevo a desplegar a otra parte"; evita atar la herramienta a un hosting |
| Interfaz interactiva **TUI con wizard** (nombre → plantilla → config → escribir), más CLI scripteable por debajo | **Confirmado** (librería específica: **Propuesto** = `textual`) | Se eligió "TUI/wizard bonito" sobre prompts simples y sobre GUI web (descartada: demasiado trabajo para el MVP) |
| Reapertura de proyectos por **recientes + ruta arbitraria**, reconociendo el proyecto vía `site.yaml` | **Confirmado** | Sin registry obligatorio ni estado escondido en el proyecto |
| Formato de proyecto **versionado desde v1** (`format_version` en site.yaml) | **Confirmado** | La app vivirá años; permite migraciones automáticas después |
| Nombre del repo/paquete **sin cambios por ahora** | **Confirmado** (el rename queda **Pendiente**, postergado por el usuario) | Nada impide renombrar después; los docs deben evitar atarse al nombre (comando `ssg` es Propuesto aparte) |
| Comando: `ssg` | **Propuesto** | Corto y neutro; corregible. La alternativa era `ssg` = sigla larga del repo actual |

## Alcance del MVP

| Decisión | Estado | Justificación / contexto |
| --- | --- | --- |
| Toolkit de blog MVP: **front matter completo + tags con páginas** | **Confirmado** | Elegido explícitamente en entrevista |
| **RSS y resaltado de sintaxis** quedan fuera del MVP | **Confirmado** | Postergados por el usuario; se retoman si hace falta |
| **Sistema de temas con 2 incluidos** (contrato: templates + css + theme.yaml) | **Confirmado** | Responde a "diferentes estilos" sin ir a temas heredables (descartado: complejidad alta para el beneficio) |
| Edición de contenido = plantillas generadas + **`$EDITOR`** | **Confirmado** | Descartado: editor dentro de la app (reinvención) y solo-ruta (poca "app") |
| Preview en vivo con `serve --watch` | **Confirmado** | Flujo "abro, edito, veo" sin infra de servidor |
| Instalable **desde GitHub** (`pipx install git+...`), no PyPI | **Confirmado** | Menos burocracia de publicación, suficiente para el objetivo |

## Técnica

| Decisión | Estado | Justificación / alternativas descartadas |
| --- | --- | --- |
| **Conservar el parser propio** (TextNode/HTMLNode/blocks) como corazón, y usar Jinja2 solo para las plantillas de página | **Propuesto** | Es el valor de portfolio del proyecto ("escribí mi propio parser"); reemplazarlo por markdown-it anularía eso. Descartado: todo-stdlib con `str.format` (sin loops/condiciones reales en plantillas) |
| Dependencias: `Jinja2`, `PyYAML`, `python-frontmatter`, `watchdog`, `textual` (por fase) | **Propuesto** (aún **no instaladas**; entran en F2+) | Política acordada: "pocas y buenas". Ver detalle de cada una en `docs/herramientas.md` |
| Estructura **src-layout** (`src/static_site_generator/`) + tests en `tests/` | **Confirmado** | Layout estándar recomendado por la comunidad Python: evita imports accidentales del código no instalado |
| Tests con **unittest** (heredado del curso), migración opcional a pytest | **Pendiente** | unittest ya funciona y no agrega deps; pytest se evaluará cuando el volumen de fixtures lo pida |
| Lint con **ruff** (reglas E,F,I,UP,B) | **Confirmado** | Un solo binario, rápido, estándar actual |
| CI en **GitHub Actions**: `ruff check` + `unittest discover` en cada push; **sin** workflow de deploy | **Confirmado** | Pages se desactiva de este repo (acción manual del usuario en Settings) |
| Salida del build a `site/` (gitignored); `docs/` es solo documentación | **Confirmado** | Resuelve el conflicto heredado del curso donde `docs/` era el sitio publicado |

## Registro de cambios sobre el plan original

- 2026-12-01 (F0): la salida pasó de `docs/` a `site/`; `build.sh` eliminado
  (su función quedó en `ssg build --basepath`). Todo lo demás del plan F0
  se ejecutó como estaba.
