#!/usr/bin/env bash
# Atajo de desarrollo: genera el sitio de ejemplo y lo sirve en localhost:8888
# (equivalente a `ssg build` + servidor, sin necesidad de instalar el paquete)
PYTHONPATH=src python3 -m static_site_generator build
cd site && python3 -m http.server 8888
