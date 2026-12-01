# Herramientas y dependencias

> Catálogo vivo de todo lo que usa este proyecto. Cada entrada indica
> **qué es** (para quien no la conoce) y **por qué la usamos**.
> Estado: ✅ en uso · 📋 propuesto (llega en la fase indicada, todavía NO instalado).

## En uso hoy

### Lenguaje y estándar: Python 3 (≥3.10)
- **Qué es:** el intérprete que ejecuta todo el proyecto. El desarrollo local usa 3.12.
- **Por qué:** el motor del parser fue escrito así durante el curso, y todo lo
  necesario hoy (regex, filesystem, HTML templating básico) está en su
  **biblioteca estándar**. Ventaja de portfolio: dependencias de runtime = 0.

### Biblioteca estándar (lo que ya usamos del propio Python)
- `unittest` — framework de tests integrado en Python. Un caso es una clase
  que hereda de `TestCase` y métodos `test_*`. **Por qué:** los 123 tests del
  curso ya están escritos con él; cambiar de framework ahora sería ruido.
- `argparse` — constructor de interfaces de línea de comandos (subcomandos,
  flags, ayuda automática con `-h`). **Por qué:** arma el comando `ssg`.
- `os`, `shutil` — mover/copiar/borrar archivos y carpetas. **Por qué:** el
  build copia assets y escribe páginas.
- `re` — expresiones regulares. **Por qué:** extracción de links/imágenes en
  `inline_parser.py`.
- `enum` — constantes con nombre (`TextType`, `BlockType`). **Por qué:** el
  vocabulario del parser.

### `pyproject.toml` (archivo, no dependencia)
- **Qué es:** el archivo estándar donde un proyecto Python declara quién es:
  nombre, versión, dependencias, comando ejecutable, configuración de
  herramientas. Una sola fuente de verdad.
- **Por qué:** sin él no existiría la instalación `pip install` de la app.

### `setuptools`
- **Qué es:** la herramienta que *lee* `pyproject.toml` y empaqueta el código
  para que `pip` pueda instalarlo.
- **Por qué:** es el empaquetador más difundido de Python. Alternativa
  evaluada y descartada por ahora: `hatch`/`flit` (iguales de válidas,
  agregarían una decisión sin beneficio tangible en esta fase).

### Instalación editable (`pip install -e .`)
- **Qué es:** instala el paquete "apuntando" al código fuente: cambiás un
  archivo y no hay que reinstalar nada.
- **Por qué:** flujo de desarrollo normal. Se documenta en el README (T1.1).

### `ssg` (entry point / comando)
- **Qué es:** un comando ejecutable que `pyproject.toml` registra
  (`[project.scripts]`), apuntando a `static_site_generator.cli:main`.
- **Por qué:** convierte el repo en una *app* que se invoca desde cualquier
  carpeta, no un script que hay que saber dónde está.

### Entorno virtual (`.venv/`)
- **Qué es:** una burbuja de Python privada del proyecto, con sus paquetes
  aislados del sistema.
- **Por qué:** las distros modernas bloquean instalar paquetes al sistema
  directamente; además evita conflictos entre proyectos. Se ignora en git.

### `ruff`
- **Qué es:** *linter* (y formateador) de Python escrito en Rust: revisa el
  código buscando errores probables, imports sin usar, desorden y estilo,
  sin ejecutarlo. Reglas activas: `E` (estilo), `F` (pyflakes/bugs), `I`
  (orden de imports), `UP` (sintaxis moderna), `B` (bugs comunes tipo
  closures en loops).
- **Por qué:** señal de proyecto profesional y detección barata de errores.
  Ya limpió 5 imports en la Fase 0.
- Uso: `.venv/bin/ruff check .` (o `ruff check . --fix` para autocorrecciones).

### `pre-commit`
- **Qué es:** un gestor de *ganchos* de git: antes de cada `git commit` corre
  chequeos (en nuestro caso, `ruff`).
- **Por qué:** atrapa errores antes de llegar a GitHub. Es opcional (la CI
  cubre lo mismo); se activa una sola vez con `pre-commit install`.

### GitHub Actions (`.github/workflows/ci.yml`)
- **Qué es:** la plataforma de automatización de GitHub: cada `push` dispara
  una máquina virtual que instala la app, corre `ruff` y la suite de tests.
- **Por qué:** "no romper nada" garantizado por máquina, no por memoria.
  Verde/rojo visible en el repo (badge para el README en T1.1).

### Scripts del repositorio
- `main.sh` — atajo: `python3 -m static_site_generator build` + servidor
  local (`http.server`, integrado en Python, sirve `site/` en el puerto 8888).
- `test.sh` — atajo: `PYTHONPATH=src python3 -m unittest discover -s tests`.
- **Por qué:** no obligar a memorizar los comandos largos; el `PYTHONPATH`
  permite desarrollar **sin** instalar nada.

## Propuestas para próximas fases (todavía NO instaladas)

| Herramienta | Para qué la usaremos | Entra en |
| --- | --- | --- |
| `Jinja2` | Motor de plantillas: los layouts del sitio (header/main/footer) con variables, `if` y `for` reales. Es el estándar de facto en Python (lo usan Flask, Django, Pelican). | F2 |
| `PyYAML` | Leer/escribir `site.yaml` (configuración de cada proyecto). YAML es el formato de config legible más usado; Python stdlib no incluye parser. | F2 |
| `python-frontmatter` | Separar los metadatos (`title`, `date`, `tags`) del cuerpo en cada `.md`. Es un parser de ~30 líneas, pero ya testeado por terceros. | F2 |
| `watchdog` | Detectar cambios en archivos para `ssg serve --watch` (usa APIs nativas de cada OS; hacerlo a mano con polling sería lento y torpe). | F5 |
| `textual` | Framework para la interfaz TUI (menús, wizard, dashboard) en la terminal. Hecho por Textualize, el mismo equipo detrás de `ruff`; permite testear la UI en texto puro. | F6 |

> Cada vez que instalemos una de estas, sube al estado ✅, se agrega su
> justificación arriba y se registra en `docs/decisions.md`.
