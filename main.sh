#!/usr/bin/env bash
# Atajo de desarrollo: construye el proyecto de ejemplo (examples/demo)
# y lo sirve en http://localhost:8888
if [ -x ".venv/bin/python" ]; then
    PY=".venv/bin/python"
else
    PY="python3"
    export PYTHONPATH=src
fi
$PY -m static_site_generator build --root examples/demo
cd examples/demo/site && $PY -m http.server 8888
