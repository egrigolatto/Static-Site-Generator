import os
import tempfile
import unittest

from static_site_generator.builder import extract_title, generate_page, generate_pages_recursive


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
        self.assertIn("h1", str(context.exception))

    def test_hash_without_space_is_not_h1(self):
        with self.assertRaises(ValueError):
            extract_title("#nospace\ntext")


class TestGeneratePage(unittest.TestCase):
    def test_generates_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            from_path = os.path.join(tmp, "index.md")
            template_path = os.path.join(tmp, "template.html")
            dest_path = os.path.join(tmp, "does", "not", "exist", "page.html")

            with open(from_path, "w", encoding="utf-8") as f:
                f.write("# My Page\n\nHello **world**!\n")
            with open(template_path, "w", encoding="utf-8") as f:
                f.write(
                    "<html><head><title>{{ Title }}</title></head>"
                    "<body><article>{{ Content }}</article></body></html>"
                )

            generate_page(from_path, template_path, dest_path)

            with open(dest_path, encoding="utf-8") as f:
                html = f.read()
            # nota: el h1 queda TANTO en el <title> como en el contenido
            # (extract_title lee, no consume), igual que el curso
            self.assertEqual(
                html,
                "<html><head><title>My Page</title></head>"
                "<body><article><div><h1>My Page</h1>"
                "<p>Hello <b>world</b>!</p></div>"
                "</article></body></html>",
            )

    def test_creates_missing_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            from_path = os.path.join(tmp, "in.md")
            template_path = os.path.join(tmp, "t.html")
            dest_path = os.path.join(tmp, "a", "b", "c", "out.html")
            with open(from_path, "w", encoding="utf-8") as f:
                f.write("# T\n\ntext")
            with open(template_path, "w", encoding="utf-8") as f:
                f.write("{{ Title }}|{{ Content }}")
            generate_page(from_path, template_path, dest_path)
            self.assertTrue(os.path.isfile(dest_path))

    def test_missing_title_raises_before_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            from_path = os.path.join(tmp, "in.md")
            template_path = os.path.join(tmp, "t.html")
            dest_path = os.path.join(tmp, "out.html")
            with open(from_path, "w", encoding="utf-8") as f:
                f.write("no heading at all")
            with open(template_path, "w", encoding="utf-8") as f:
                f.write("{{ Title }}|{{ Content }}")
            with self.assertRaises(ValueError):
                generate_page(from_path, template_path, dest_path)
            self.assertFalse(os.path.exists(dest_path))


class TestGeneratePagesRecursive(unittest.TestCase):
    def _write(self, path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def test_generates_nested_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = os.path.join(tmp, "content")
            public = os.path.join(tmp, "public")
            template = os.path.join(tmp, "template.html")

            self._write(os.path.join(content, "index.md"), "# Home\n\nhello")
            self._write(
                os.path.join(content, "blog", "post-a", "index.md"),
                "# Post A\n\nbody a",
            )
            self._write(
                os.path.join(content, "blog", "post-b", "index.md"),
                "# Post B\n\nbody b",
            )
            self._write(template, "T={{ Title }}|C={{ Content }}")

            generate_pages_recursive(content, template, public)

            with open(os.path.join(public, "index.html"), encoding="utf-8") as f:
                self.assertEqual(
                    f.read(), "T=Home|C=<div><h1>Home</h1><p>hello</p></div>"
                )
            for post, title, body in [("a", "Post A", "body a"), ("b", "Post B", "body b")]:
                dest = os.path.join(public, "blog", f"post-{post}", "index.html")
                self.assertTrue(os.path.isfile(dest))
                with open(dest, encoding="utf-8") as f:
                    self.assertEqual(
                        f.read(),
                        f"T={title}|C=<div><h1>{title}</h1><p>{body}</p></div>",
                    )

    def test_skips_non_markdown_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = os.path.join(tmp, "content")
            public = os.path.join(tmp, "public")
            template = os.path.join(tmp, "t.html")
            self._write(os.path.join(content, "index.md"), "# H\n\nx")
            self._write(os.path.join(content, "notes.txt"), "ignore me")
            self._write(os.path.join(content, "style.css"), "body{}")
            self._write(template, "{{ Title }}|{{ Content }}")

            generate_pages_recursive(content, template, public)

            self.assertTrue(os.path.isfile(os.path.join(public, "index.html")))
            self.assertEqual(
                sorted(os.listdir(public)), ["index.html"], "solo debe generarse el .md"
            )

    def test_mixed_names_not_only_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = os.path.join(tmp, "content")
            public = os.path.join(tmp, "public")
            template = os.path.join(tmp, "t.html")
            self._write(os.path.join(content, "about.md"), "# About\n\nhi")
            self._write(template, "{{ Title }}|{{ Content }}")

            generate_pages_recursive(content, template, public)

            self.assertTrue(os.path.isfile(os.path.join(public, "about.html")))

    def test_empty_content_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "content"))
            self._write(os.path.join(tmp, "t.html"), "x")
            # no debe explotar ni crear nada
            generate_pages_recursive(
                os.path.join(tmp, "content"), os.path.join(tmp, "t.html"), tmp
            )


class TestBasepath(unittest.TestCase):
    TEMPLATE = (
        '<link href="/index.css" />'
        '<a href="/">home</a>'
        '<a href="/blog/tom">post</a>'
        '<a href="https://boot.dev">ext</a>'
        '<img src="/static/images/x.png" />'
        "|{{ Title }}|{{ Content }}"
    )

    def _generate(self, basepath):
        with tempfile.TemporaryDirectory() as tmp:
            from_path = os.path.join(tmp, "in.md")
            template_path = os.path.join(tmp, "t.html")
            dest_path = os.path.join(tmp, "out.html")
            self._write = lambda p, t: open(p, "w", encoding="utf-8").write(t)
            self._write(from_path, "# T\n\nhello")
            self._write(template_path, self.TEMPLATE)
            generate_page(from_path, template_path, dest_path, basepath)
            with open(dest_path, encoding="utf-8") as f:
                return f.read()

    def test_basepath_rewrites_internal_links(self):
        html = self._generate("/Static-Site-Generator/")
        self.assertIn('href="/Static-Site-Generator/index.css"', html)
        self.assertIn('href="/Static-Site-Generator/"', html)
        self.assertIn('href="/Static-Site-Generator/blog/tom"', html)
        self.assertIn('src="/Static-Site-Generator/static/images/x.png"', html)

    def test_external_links_untouched(self):
        html = self._generate("/Static-Site-Generator/")
        self.assertIn('href="https://boot.dev"', html)

    def test_default_basepath_keeps_root_paths(self):
        html = self._generate("/")
        self.assertIn('href="/index.css"', html)
        self.assertIn('href="/"', html)
        self.assertIn('href="/blog/tom"', html)

    def test_recursive_passes_basepath(self):
        with tempfile.TemporaryDirectory() as tmp:
            content = os.path.join(tmp, "content", "sub")
            public = os.path.join(tmp, "out")
            template = os.path.join(tmp, "t.html")
            os.makedirs(content)
            with open(os.path.join(content, "index.md"), "w", encoding="utf-8") as f:
                f.write("# Sub\n\nhi")
            with open(template, "w", encoding="utf-8") as f:
                f.write("{{ Title }}|{{ Content }}")
            generate_pages_recursive(
                os.path.join(tmp, "content"), template, public, "/repo/"
            )
            with open(os.path.join(public, "sub", "index.html"), encoding="utf-8") as f:
                self.assertEqual(f.read(), "Sub|<div><h1>Sub</h1><p>hi</p></div>")


if __name__ == "__main__":
    unittest.main()
