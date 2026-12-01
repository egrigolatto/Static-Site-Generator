"""Interfaz de línea de comandos de la app.

Modo transitorio (Fase 0): un único subcomando `build`. En fases posteriores
el CLI crece (`serve`, `new`, `open`) y se le suma la interfaz TUI.
"""

import argparse
from pathlib import Path

from .builder import build_site


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ssg",
        description="Generador de sitios estáticos desde Markdown.",
    )
    subparsers = parser.add_subparsers(dest="command")

    build = subparsers.add_parser(
        "build",
        help="genera el sitio estático (static/ y content/ -> site/)",
    )
    build.add_argument(
        "--basepath",
        default="/",
        help="prefijo para las URLs absolutas del sitio, ej: /mi-repo/",
    )
    build.add_argument(
        "--root",
        default=".",
        help="carpeta raíz del proyecto a construir (por defecto, la actual)",
    )

    args = parser.parse_args(argv)

    if args.command == "build":
        build_site(str(Path(args.root).resolve()), args.basepath)
    else:
        parser.print_help()
        raise SystemExit(1)
