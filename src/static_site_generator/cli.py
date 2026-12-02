"""Interfaz de línea de comandos de la app.

Comandos:
  ssg new [carpeta] [--theme X]   crea un proyecto (sin path: siembra content/)
  ssg new post <título> [--tags]  crea un post desde la plantilla (--edit abre $EDITOR)
  ssg build                       construye site/ a partir del proyecto
  ssg serve [--port] [--drafts]   preview con watch y recarga automática
  ssg themes                      lista los themes de la app (embebidos + librería)
  ssg theme add|use|list          gestiona themes del proyecto
  ssg theme install|uninstall     administra la librería de themes de usuario
Sin subcomando: se abre la interfaz TUI (F6) con menú, recientes, wizard de
proyectos nuevos y dashboard (build, preview, posts, themes).
"""

import argparse
import os
import subprocess
import sys

from static_site_generator.builder import build_project, create_post
from static_site_generator.project import (
    ProjectError,
    add_theme,
    all_themes,
    create_project,
    find_project,
    install_theme,
    list_project_themes,
    remember_project,
    seed_content,
    uninstall_theme,
    use_theme,
)
from static_site_generator.serve import serve


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="ssg",
        description="Generador de sitios estáticos desde Markdown.",
    )
    subparsers = parser.add_subparsers(dest="command")

    new = subparsers.add_parser(
        "new",
        help="proyecto, `ssg new post <título>`, o sin path siembra content/",
    )
    new.add_argument("path", nargs="?", default=None, help="carpeta destino o 'post'")
    new.add_argument(
        "post_title", nargs="?", default=None, help="título del post (modo post)"
    )
    new.add_argument(
        "--title",
        default=None,
        help="título del sitio (por defecto, el nombre de la carpeta)",
    )
    new.add_argument(
        "--theme",
        default="default",
        help="theme a instalar en el proyecto (ver: ssg themes)",
    )
    new.add_argument("--root", default=None, help="proyecto destino (modo post)")
    new.add_argument("--tags", default=None, help="etiquetas separadas por coma")
    new.add_argument("--draft", action="store_true", help="crear como borrador")
    new.add_argument(
        "--edit",
        action="store_true",
        help="abrir el post en $EDITOR (si la variable está definida)",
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

    subparsers.add_parser("themes", help="lista los themes de la app (embebidos + instalados)")

    theme = subparsers.add_parser("theme", help="gestiona themes del proyecto")
    theme_sub = theme.add_subparsers(dest="theme_command", required=True)
    theme_add = theme_sub.add_parser("add", help="copia un theme de la app al proyecto")
    theme_add.add_argument("name", nargs="?", default=None)
    theme_add.add_argument("--root", default=None)
    theme_use = theme_sub.add_parser("use", help="activa un theme del proyecto")
    theme_use.add_argument("name")
    theme_use.add_argument("--root", default=None)
    theme_list = theme_sub.add_parser("list", help="themes dentro del proyecto (marca el activo)")
    theme_list.add_argument("--root", default=None)
    theme_install = theme_sub.add_parser("install", help="instala un theme desde una carpeta")
    theme_install.add_argument("path")
    theme_uninstall = theme_sub.add_parser("uninstall", help="saca un theme de la librería")
    theme_uninstall.add_argument("name")

    srv = subparsers.add_parser(
        "serve",
        help="preview local con recarga automática al editar (Ctrl-C para salir)",
    )
    srv.add_argument("--root", default=None)
    srv.add_argument("--port", type=int, default=8888)
    srv.add_argument("--drafts", action="store_true", help="previsualizar borradores")

    args = parser.parse_args(argv)

    try:
        if args.command is None:
            # sin subcomando: app TUI (F6). Sin terminal interactiva no tiene
            # sentido renderizar (CI, pipes): ayuda y salida limpia
            if not (sys.stdin.isatty() and sys.stdout.isatty()):
                parser.print_help()
                print("\n(la TUI requiere una terminal interactiva)")
                raise SystemExit(0)
            from static_site_generator.tui import SiteApp

            SiteApp().run()
        elif args.command == "new":
            if args.path == "post":
                if not args.post_title:
                    raise ProjectError("Falta el título: ssg new post \"Mi título\"")
                root = args.root or find_project(".")
                tags = [t.strip() for t in args.tags.split(",")] if args.tags else None
                post = create_post(root, args.post_title, tags=tags, draft=args.draft)
                print(f"Post creado: {post}")
                editor = os.environ.get("EDITOR")
                if args.edit and editor:
                    subprocess.run([editor, post], check=False)
                elif args.edit:
                    print("  (EDITOR no está definido; abrí el archivo a mano)")
            elif args.path is None:
                seeded = seed_content(find_project("."))
                print(f"Content de ejemplo creado en {seeded}")
            else:
                created = create_project(args.path, args.title, args.theme)
                remember_project(created)
                print(f"Proyecto creado en {created} (theme: {args.theme})")
                print("  editá content/index.md y corré: ssg build")
        elif args.command == "build":
            root = args.root or find_project(".")
            build_project(root, basepath=args.basepath, include_drafts=args.drafts)
            remember_project(root)
        elif args.command == "serve":
            root = args.root or find_project(".")
            serve(root, port=args.port, include_drafts=args.drafts)
        elif args.command == "themes":
            print("Themes de la app:")
            for t in all_themes():
                desc = f" — {t['description']}" if t["description"] else ""
                src = "" if t["source"] == "app" else f" [{t['source']}]"
                print(f"  {t['name']:12} v{t['version'] or '?'}{desc}{src}")
        elif args.command == "theme":
            if args.theme_command == "install":
                dest = install_theme(args.path)
                print(f"Theme instalado en la librería: {dest}")
                print("  usalo en un proyecto con: ssg theme add <nombre>")
            elif args.theme_command == "uninstall":
                uninstall_theme(args.name)
                print(f"Theme '{args.name}' quitado de la librería.")
            else:
                root = getattr(args, "root", None) or find_project(".")
                if args.theme_command == "add":
                    if args.name is None:
                        names = ", ".join(t["name"] for t in all_themes())
                        raise ProjectError(f"Falta el nombre. Disponibles: {names}.")
                    dest = add_theme(args.name, root)
                    print(f"Theme '{args.name}' copiado a {dest}")
                    print(f"  activalo con: ssg theme use {args.name}")
                elif args.theme_command == "use":
                    use_theme(args.name, root)
                    print(f"Theme activo: {args.name} (re-corré ssg build)")
                elif args.theme_command == "list":
                    themes = list_project_themes(root)
                    print(f"Themes del proyecto ({root}):")
                    for t in themes:
                        mark = " ← activo" if t["active"] else ""
                        print(f"  {t['name']}{mark}")
                    if not themes:
                        print("  (ninguno; agregá uno con: ssg theme add default)")
        else:
            parser.print_help()
            raise SystemExit(1)
    except ProjectError as e:
        print(f"Error: {e}")
        raise SystemExit(2) from e


if __name__ == "__main__":
    main()
