#!/usr/bin/env bash
# Corre la suite de tests. PYTHONPATH=src permite ejecutar sin instalar el
# paquete; una vez instalado (`pip install -e .`) alcanza con `ssg` y pytest.
PYTHONPATH=src python3 -m unittest discover -s tests
