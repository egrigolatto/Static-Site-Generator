#!/usr/bin/env bash
# Corre la suite de tests. Usa el .venv del repo si existe (la app tiene
# dependencias: Jinja2, PyYAML, python-frontmatter); si no, intenta con el
# python del sistema + PYTHONPATH=src (requiere esas libs instaladas).
if [ -x ".venv/bin/python" ]; then
    PY=".venv/bin/python"
else
    PY="python3"
    export PYTHONPATH=src
fi
$PY -m unittest discover -s tests
