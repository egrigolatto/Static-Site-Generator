import os
import shutil

from static_site_generator.block_parser import markdown_to_html_node


def copy_directory(src, dst):
    if os.path.exists(dst):
        print(f"Deleting existing destination: {dst}")
        shutil.rmtree(dst)
    os.mkdir(dst)
    for item in os.listdir(src):
        src_path = os.path.join(src, item)
        dst_path = os.path.join(dst, item)
        if os.path.isfile(src_path):
            shutil.copy(src_path, dst_path)
            print(f"Copied {src_path} -> {dst_path}")
        else:
            # es un subdirectorio: recrearlo y copiar su contenido, recursivamente
            copy_directory(src_path, dst_path)


def extract_title(markdown: str) -> str:
    for line in markdown.split("\n"):
        line = line.strip()
        # startswith("# ") excluye h2+ ("## x" no arranca con "# ")
        # y headings sin espacio ("#x").
        if line.startswith("# "):
            return line[2:].strip()
    raise ValueError("markdown document has no h1 heading")


def generate_page(from_path, template_path, dest_path, basepath="/"):
    print(
        f"Generating page from {from_path} to {dest_path}"
        f" using {template_path} (basepath: {basepath})"
    )

    with open(from_path, encoding="utf-8") as f:
        markdown = f.read()
    with open(template_path, encoding="utf-8") as f:
        template = f.read()

    content = markdown_to_html_node(markdown).to_html()
    title = extract_title(markdown)

    html = template.replace("{{ Title }}", title).replace("{{ Content }}", content)
    # reescribimos las rutas absolutas del sitio para que cuelguen del
    # basepath (GitHub Pages sirve el sitio bajo /usuario/repo/).
    # Los links externos (href="https://...") no casan porque exigen la
    # barra inmediatamente despues de la comilla.
    html = html.replace('href="/', f'href="{basepath}')
    html = html.replace('src="/', f'src="{basepath}')

    dest_dir = os.path.dirname(dest_path)
    if dest_dir:
        os.makedirs(dest_dir, exist_ok=True)
    with open(dest_path, "w", encoding="utf-8") as f:
        f.write(html)


def generate_pages_recursive(dir_path_content, template_path, dest_dir_path, basepath="/"):
    for filename in os.listdir(dir_path_content):
        file_path = os.path.join(dir_path_content, filename)
        if os.path.isfile(file_path):
            if filename.endswith(".md"):
                # index.md -> index.html, manteniendo la estructura de carpetas
                dest_file = os.path.join(dest_dir_path, filename[:-3] + ".html")
                generate_page(file_path, template_path, dest_file, basepath)
        else:
            # es un directorio: bajar recursivamente creando su espejo en docs/
            generate_pages_recursive(
                file_path,
                template_path,
                os.path.join(dest_dir_path, filename),
                basepath,
            )


def build_site(basedir, basepath="/"):
    """Genera el sitio de ejemplo del repositorio: static/ y content/ -> site/.

    Modo transitorio (F0): hasta la Fase 2 la app no maneja "proyectos de
    sitio" genéricos, y buildea el contenido de ejemplo que vive en el repo.
    """
    # normalizar: siempre terminar en "/" (y no colapsar a "//")
    basepath = basepath.rstrip("/") + "/"
    print(f"Building site with basepath: {basepath}")

    copy_directory(
        os.path.join(basedir, "static"), os.path.join(basedir, "site")
    )
    generate_pages_recursive(
        os.path.join(basedir, "content"),
        os.path.join(basedir, "template.html"),
        os.path.join(basedir, "site"),
        basepath,
    )
