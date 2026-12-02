# Contribuir

Gracias por interesarte. El proyecto está en plena evolución (ver
CHANGELOG.md); si querés sumar, coordinemos primero la idea en un issue.

## Setup en 4 comandos

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"   # la app + ruff (linter)
./test.sh                           # 123 tests, todo en verde antes de tocar nada
.venv/bin/pre-commit install        # opcional: lint automático en cada commit
```

## Reglas de estilo

- **Lint**: `ruff check .` (config en `pyproject.toml`, reglas E/F/I/UP/B).
  `ruff check . --fix` resuelve imports y detalles solos.
- **Ancho de línea**: 100.
- **Python**: compatible con ≥3.10; `src/` layout; sin dependencias de
  runtime nuevas sin discutirlas (la política es "pocas y buenas", ver
  el README).
- **Commits**: mensaje imperativo y acotado (`f2: agregar site.yaml`). En
  ramas: se desarrolla en `develop`; `main` solo vía merge.

## Cómo se prueba el código

- Tests unitarios: `tests/test_<modulo>.py`, framework `unittest` (sin
  pytest, sin dependencias). Cada módulo del parser tiene su archivo.
- Lo que toca filesystem se testa con `tempfile.TemporaryDirectory()`
  (ejemplos en `tests/test_main.py`) — nunca sobre el repo real.
- Flujo nuevo de desarrollo: 1) escribir el test que falla, 2) implementar,
  3) `./test.sh` + `ruff check .` verdes, 4) actualizar `CHANGELOG.md` si
  el cambio es visible para usuarios.

## Definición de "listo" (tarea)

Código funcionando + tests pasando + `CHANGELOG.md` actualizado +
sin regresiones en CI ( Actions en verde en `develop`).
