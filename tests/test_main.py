import os
import shutil
import tempfile
import unittest

from static_site_generator.builder import build_project, extract_title
from static_site_generator.project import (
    ProjectError,
    create_project,
    find_project,
    load_site,
)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestExtractTitle(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(extract_title("# Hello"), "Hello")

    def test_strips_extra_whitespace(self):
        self.assertEqual(extract_title("#    Spaced out    "), "Spaced out")

    def test_skips_h2_and_finds_h1(self):
        md = "\n\n## not the title\n\n# the real title\n\ntext below"
        self.assertEqual(extract_title(md), "the real title")

    def test_multiple_h1_returns_first(self):
        md = "# First\n\n# Second"
        self.assertEqual(extract_title(md), "First")

    def test_no_h1_raises(self):
        md = "## only h2 here\n\njust a paragraph"
        with self.assertRaises(ValueError) as context:
            extract_title(md)
        self.assertIn("title", str(context.exception))

    def test_hash_without_space_is_not_h1(self):
        with self.assertRaises(ValueError):
            extract_title("#nospace\ntext")


class TestCreateProject(unittest.TestCase):
    def test_scaffold_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "miositio")
            create_project(dest, title="Mi Sitio")
            for rel in [
                "site.yaml",
                "content/index.md",
                "content/blog/hola-mundo.md",
                "themes/default/theme.yaml",
                "themes/default/templates/base.html.j2",
                "themes/default/templates/partials/header.html.j2",
                "themes/default/static/style.css",
                ".gitignore",
            ]:
                self.assertTrue(
                    os.path.isfile(os.path.join(dest, rel)), f"falta {rel}"
                )
            self.assertIn("title: Mi Sitio", _read(os.path.join(dest, "site.yaml")))
            self.assertNotIn("__TITLE__", _read(os.path.join(dest, "content/index.md")))

    def test_title_defaults_to_folder_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "blog-de-pepe")
            create_project(dest)
            self.assertIn("title: blog-de-pepe", _read(os.path.join(dest, "site.yaml")))

    def test_refuses_nonempty_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "ocupado")
            os.makedirs(dest)
            with open(os.path.join(dest, "algo.txt"), "w") as f:
                f.write("x")
            with self.assertRaises(ProjectError):
                create_project(dest)


class TestLoadSite(unittest.TestCase):
    def _project(self, tmp):
        dest = os.path.join(tmp, "sitio")
        create_project(dest, title="Sitio")
        return dest

    def test_load_ok(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = load_site(self._project(tmp))
            self.assertEqual(site.title, "Sitio")
            self.assertEqual(site.basepath, "/")
            self.assertEqual(site.theme, "default")
            self.assertEqual(site.menu[0]["label"], "Inicio")

    def test_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProjectError):
                load_site(tmp)

    def test_future_version_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            data = _read(os.path.join(root, "site.yaml")).replace(
                "format_version: 1", "format_version: 2"
            )
            with open(os.path.join(root, "site.yaml"), "w", encoding="utf-8") as f:
                f.write(data)
            with self.assertRaises(ProjectError) as ctx:
                load_site(root)
            self.assertIn("format_version", str(ctx.exception))

    def test_missing_title_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            with open(os.path.join(root, "site.yaml"), "w", encoding="utf-8") as f:
                f.write("format_version: 1\n")
            with self.assertRaises(ProjectError):
                load_site(root)

    def test_find_project_walks_upwards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            deep = os.path.join(root, "content", "blog")
            self.assertEqual(find_project(deep), os.path.realpath(root))

    def test_find_project_fails_outside(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProjectError):
                find_project(tmp)


class TestBuildProject(unittest.TestCase):
    def _project(self, tmp):
        dest = os.path.join(tmp, "sitio")
        create_project(dest, title="Mi Sitio")
        return dest

    def test_generates_pages_and_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            stats = build_project(root)
            # index + hola-mundo + 2 páginas de tag + hub de tags
            self.assertEqual(stats["generated"], 5)
            index_html = _read(os.path.join(root, "site", "index.html"))
            # layout completo: header + main + footer
            self.assertIn('<header class="site-header">', index_html)
            self.assertIn("Mi Sitio", index_html)
            self.assertIn('<footer class="site-footer">', index_html)
            # contenido markdown convertido (el parser emite <b>, no <strong>)
            self.assertIn("<b>negrita</b>", index_html)
            self.assertIn('<img src="/images"', index_html)  # imagen interna
            self.assertIn('href="https://example.com"', index_html)  # externo intacto
            # css del theme copiado a la raíz de site/
            self.assertTrue(os.path.isfile(os.path.join(root, "site", "style.css")))

    def test_post_layout_uses_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            build_project(root)
            post = _read(os.path.join(root, "site", "blog", "hola-mundo.html"))
            self.assertIn('<article class="post">', post)
            self.assertIn("2026-12-02", post)  # fecha del front matter
            self.assertIn('<a class="tag" href="/tags/primer-post/">primer-post</a>', post)
            # páginas no-home llevan el título del sitio como sufijo
            self.assertIn("<title>Hola, mundo · Mi Sitio</title>", post)

    def test_basepath_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            build_project(root, basepath="mi-repo")
            index_html = _read(os.path.join(root, "site", "index.html"))
            # assets y navegación cuelgan del basepath...
            self.assertIn('href="/mi-repo/style.css"', index_html)
            self.assertIn('href="/mi-repo/"', index_html)  # logo/menu inicio
            # ...el contenido rewrite también...
            self.assertIn('<img src="/mi-repo/images"', index_html)
            # ...y lo externo no se toca
            self.assertIn('href="https://example.com"', index_html)

    def test_drafts_skipped_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            with open(
                os.path.join(root, "content", "secreto.md"), "w", encoding="utf-8"
            ) as f:
                f.write("---\ntitle: Secreto\ndraft: true\n---\n\nhola")
            stats = build_project(root)
            self.assertEqual(stats["skipped_drafts"], 1)
            self.assertFalse(os.path.exists(os.path.join(root, "site", "secreto.html")))
            stats = build_project(root, include_drafts=True)
            self.assertEqual(stats["skipped_drafts"], 0)
            self.assertTrue(os.path.isfile(os.path.join(root, "site", "secreto.html")))

    def test_title_fallback_to_h1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            with open(
                os.path.join(root, "content", "sin-fm.md"), "w", encoding="utf-8"
            ) as f:
                f.write("# Desde el H1\n\nsin front matter")
            build_project(root)
            page = _read(os.path.join(root, "site", "sin-fm.html"))
            self.assertIn("<title>Desde el H1 · Mi Sitio</title>", page)
            self.assertIn("<div><h1>Desde el H1</h1>", page)

    def test_page_without_title_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            with open(
                os.path.join(root, "content", "roto.md"), "w", encoding="utf-8"
            ) as f:
                f.write("ni front matter ni encabezado")
            with self.assertRaises(ValueError):
                build_project(root)

    def test_rebuild_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            build_project(root)
            junk = os.path.join(root, "site", "basura.html")
            with open(junk, "w", encoding="utf-8") as f:
                f.write("x")
            build_project(root)
            self.assertFalse(os.path.exists(junk))

    def test_missing_content_dir_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(tmp)
            shutil.rmtree(os.path.join(root, "content"))
            with self.assertRaises(ProjectError):
                build_project(root)


class TestBlogFeatures(unittest.TestCase):
    def _project(self, tmp, posts=None):
        dest = os.path.join(tmp, "sitio")
        create_project(dest, title="Blog")
        if posts is not None:
            blog = os.path.join(dest, "content", "blog")
            shutil.rmtree(blog)  # arrancamos de cero, sin el post scaffold
            os.makedirs(blog)
        for name, body in (posts or {}).items():
            with open(os.path.join(blog, name), "w", encoding="utf-8") as f:
                f.write(body)
        return dest

    def test_home_lists_posts_sorted_by_date(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {
                    "viejo.md": "---\ntitle: Viejo\ndate: 2026-01-01\n---\n\nintro vieja",
                    "nuevo.md": "---\ntitle: Nuevo\ndate: 2026-05-01\n---\n\nintro nueva",
                    "sin-fecha.md": "---\ntitle: Sin fecha\n---\n\nhola",
                },
            )
            build_project(root)
            home = _read(os.path.join(root, "site", "index.html"))
            self.assertIn("Últimas entradas", home)
            self.assertLess(home.index("Nuevo"), home.index("Viejo"))
            self.assertLess(home.index("Viejo"), home.index("Sin fecha"))  # null al final

    def test_summary_is_first_paragraph_trimmed(self):
        with tempfile.TemporaryDirectory() as tmp:
            long_text = "palabra " * 60
            root = self._project(
                tmp,
                {
                    "p.md": (
                        f"---\ntitle: Post\ndate: 2026-03-03\n---\n\n{long_text}\n"
                        "\notro parrafo"
                    ),
                },
            )
            build_project(root)
            home = _read(os.path.join(root, "site", "index.html"))
            self.assertIn("class=\"post-summary\"", home)
            self.assertIn("palabra palabra", home)
            self.assertNotIn("otro parrafo", home)  # solo el primer párrafo
            self.assertIn("…", home)  # recortado con elipsis

    def test_tag_page_and_hub(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {
                    "a.md": "---\ntitle: Alpha\ndate: 2026-02-01\ntags: [python, web]\n---\n\na",
                    "b.md": "---\ntitle: Beta\ndate: 2026-02-02\ntags: [python]\n---\n\nb",
                },
            )
            stats = build_project(root)
            self.assertEqual(stats["tags"], 2)  # python + web
            python = _read(os.path.join(root, "site", "tags", "python", "index.html"))
            self.assertIn("Alpha", python)
            self.assertIn("Beta", python)
            web = _read(os.path.join(root, "site", "tags", "web", "index.html"))
            self.assertIn("Alpha", web)
            self.assertNotIn("Beta", web)
            hub = _read(os.path.join(root, "site", "tags", "index.html"))
            self.assertIn("(2)", hub)  # python tiene 2 posts
            self.assertIn("(1)", hub)  # web tiene 1

    def test_tag_slug_strips_accents(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {"x.md": "---\ntitle: X\ndate: 2026-01-01\ntags: [Análisis profundo]\n---\n\nx"},
            )
            build_project(root)
            self.assertTrue(
                os.path.isfile(
                    os.path.join(root, "site", "tags", "analisis-profundo", "index.html")
                )
            )
            post = _read(os.path.join(root, "site", "blog", "x.html"))
            self.assertIn('href="/tags/analisis-profundo/"', post)

    def test_draft_post_absent_everywhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {
                    "ok.md": "---\ntitle: Visible\ndate: 2026-01-01\ntags: [live]\n---\n\nv",
                    "no.md": "---\ntitle: Secreto\ndate: 2026-01-02\ntags: [secreto]\n---\n\ns",
                },
            )
            # marcar no.md como draft
            path = os.path.join(root, "content", "blog", "no.md")
            data = _read(path).replace("date: 2026-01-02", "date: 2026-01-02\ndraft: true")
            with open(path, "w", encoding="utf-8") as f:
                f.write(data)
            build_project(root)
            home = _read(os.path.join(root, "site", "index.html"))
            self.assertNotIn("Secreto", home)
            self.assertFalse(os.path.exists(os.path.join(root, "site", "tags", "secreto")))
            self.assertFalse(os.path.exists(os.path.join(root, "site", "blog", "no.html")))

    def test_post_deduplicates_h1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {"dup.md": "---\ntitle: Mismo\ndate: 2026-01-01\n---\n\n# Mismo\n\ntexto"},
            )
            build_project(root)
            post = _read(os.path.join(root, "site", "blog", "dup.html"))
            self.assertEqual(post.count("<h1>"), 1)
            self.assertIn("texto", post)

    def test_summary_override_and_literal_lt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp,
                {
                    "a.md": (
                        "---\ntitle: A\ndate: 2026-01-01\n"
                        "summary: Resumen a medida\n---\n\n# A\n\nalgo raro"
                    ),
                    "b.md": "---\ntitle: B\ndate: 2026-01-02\n---\n\n[< Back Home](/)\n\ncuerpo",
                },
            )
            build_project(root)
            home = _read(os.path.join(root, "site", "index.html"))
            self.assertIn("Resumen a medida", home)
            self.assertNotIn("algo raro", home)  # el summary explícito manda
            # el primer párrafo de B tiene un `<` literal: el strip de
            # etiquetas solo quita tags bien formadas, y Jinja lo escapa
            self.assertIn("&lt; Back Home", home)

    def test_theme_without_listing_templates_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._project(
                tmp, {"p.md": "---\ntitle: P\ndate: 2026-01-01\ntags: [t]\n---\n\nhola"}
            )
            tpl = os.path.join(root, "themes", "default", "templates")
            for extra in ("index.html.j2", "tag.html.j2", "tags.html.j2"):
                os.remove(os.path.join(tpl, extra))
            stats = build_project(root)
            self.assertEqual(stats["generated"], 2)  # index + p, sin tags
            home = _read(os.path.join(root, "site", "index.html"))
            self.assertNotIn("Últimas entradas", home)


if __name__ == "__main__":
    unittest.main()
