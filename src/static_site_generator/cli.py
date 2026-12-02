"""Interfaz de línea de comandos de la app.

Comandos:
  ssg new <carpeta>     crea un proyecto de sitio desde el scaffold
  ssg build             construye site/ a partir del proyecto
En F5/F6 se sumarán `serve` (watch) y la interfaz TUI.
"""

import argparse

from static_site_generator.builder import build_project
from static_site_generator.project import ProjectError, create_project, find_project


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ssg",
        description="Generador de sitios estáticos desde Markdown.",
    )
    subparsers = parser.add_subparsers(dest="command")

    new = subparsers.add_parser(
        "new",
        help="crea un proyecto de sitio nuevo (content/, themes/, site.yaml)",
    )
    new.add_argument("path", help="carpeta destino (se crea si no existe)")
    new.add_argument(
        "--title",
        default=None,
        help="título del sitio (por defecto, el nombre de la carpeta)",
    )

    build = subparsers.add_parser("build", help="genera site/ desde el proyecto")
    build.add_argument(
        "--root",
        default=None,
        help="carpeta del proyecto (por defecto: se busca site.yaml hacia arriba)",
    )
    build.add_argument(
        "--basepath",
        default=None,
        help="pisa el basepath de site.yaml para esta corrida, ej: /mi-repo/",
    )
    build.add_argument(
        "--drafts",
        action="store_true",
        help="incluye las páginas marcadas draft: true en el front matter",
    )

    args = parser.parse_args(argv)

    try:
        if args.command == "new":
            created = create_project(args.path, args.title)
            print(f"Proyecto creado en {created}")
            print("  editá content/index.md y corré: ssg build")
        elif args.command == "build":
            root = args.root or find_project(".")
            build_project(root, basepath=args.basepath, include_drafts=args.drafts)
        else:
            parser.print_help()
            raise SystemExit(1)
    except ProjectError as e:
        print(f"Error: {e}")
        raise SystemExit(2) from e


if __name__ == "__main__":
    main()
