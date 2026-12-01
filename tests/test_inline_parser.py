import unittest

from static_site_generator.inline_parser import (
    extract_markdown_images,
    extract_markdown_links,
    split_nodes_delimiter,
    split_nodes_image,
    split_nodes_link,
    text_to_textnodes,
)
from static_site_generator.textnode import TextNode, TextType, text_node_to_html_node


class TestSplitNodesDelimiter(unittest.TestCase):
    def test_code_backtick(self):
        node = TextNode("This is text with a `code block` word", TextType.TEXT)
        new_nodes = split_nodes_delimiter([node], "`", TextType.CODE)
        expected = [
            TextNode("This is text with a ", TextType.TEXT),
            TextNode("code block", TextType.CODE),
            TextNode(" word", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, expected)

    def test_bold_double_asterisk(self):
        node = TextNode("This is **very** important", TextType.TEXT)
        new_nodes = split_nodes_delimiter([node], "**", TextType.BOLD)
        expected = [
            TextNode("This is ", TextType.TEXT),
            TextNode("very", TextType.BOLD),
            TextNode(" important", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, expected)

    def test_italic_underscore(self):
        node = TextNode("This is _really_ cool", TextType.TEXT)
        new_nodes = split_nodes_delimiter([node], "_", TextType.ITALIC)
        expected = [
            TextNode("This is ", TextType.TEXT),
            TextNode("really", TextType.ITALIC),
            TextNode(" cool", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, expected)

    def test_multiple_delimiters_in_one_node(self):
        node = TextNode("**one** and **two**", TextType.TEXT)
        new_nodes = split_nodes_delimiter([node], "**", TextType.BOLD)
        expected = [
            TextNode("", TextType.TEXT),
            TextNode("one", TextType.BOLD),
            TextNode(" and ", TextType.TEXT),
            TextNode("two", TextType.BOLD),
            TextNode("", TextType.TEXT),
        ]
        self.assertEqual(new_nodes, expected)

    def test_no_delimiter_returns_same_content(self):
        node = TextNode("just plain text", TextType.TEXT)
        new_nodes = split_nodes_delimiter([node], "**", TextType.BOLD)
        self.assertEqual(new_nodes, [TextNode("just plain text", TextType.TEXT)])

    def test_non_text_nodes_pass_through_unchanged(self):
        link_node = TextNode("Boot.dev", TextType.LINK, "https://www.boot.dev")
        bold_node = TextNode("already bold", TextType.BOLD)
        new_nodes = split_nodes_delimiter([link_node, bold_node], "`", TextType.CODE)
        # Los delimitadores dentro de un link no deben tocarse
        self.assertEqual(new_nodes, [link_node, bold_node])

    def test_list_of_mixed_nodes(self):
        nodes = [
            TextNode("plain", TextType.TEXT),
            TextNode("a `code` b", TextType.TEXT),
            TextNode("link", TextType.LINK, "https://example.com"),
        ]
        new_nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)
        expected = [
            TextNode("plain", TextType.TEXT),
            TextNode("a ", TextType.TEXT),
            TextNode("code", TextType.CODE),
            TextNode(" b", TextType.TEXT),
            TextNode("link", TextType.LINK, "https://example.com"),
        ]
        self.assertEqual(new_nodes, expected)

    def test_unmatched_delimiter_raises(self):
        node = TextNode("This has `one backtick only", TextType.TEXT)
        with self.assertRaises(ValueError) as context:
            split_nodes_delimiter([node], "`", TextType.CODE)
        self.assertIn("unmatched delimiter", str(context.exception))

    def test_unmatched_bold_delimiter_raises(self):
        node = TextNode("broken **bold syntax", TextType.TEXT)
        with self.assertRaises(ValueError):
            split_nodes_delimiter([node], "**", TextType.BOLD)

    def test_chained_calls(self):
        # Así se usa en la práctica: una llamada por cada delimitador,
        # alimentando la salida de la anterior. El orden importa: el code
        # se procesa primero y así el ** de su interior NO se re-procesa,
        # porque split_nodes_delimiter solo toca nodos TEXT.
        nodes = [TextNode("use `print(**args)` and **bold** together", TextType.TEXT)]
        nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)
        nodes = split_nodes_delimiter(nodes, "**", TextType.BOLD)
        expected = [
            TextNode("use ", TextType.TEXT),
            TextNode("print(**args)", TextType.CODE),
            TextNode(" and ", TextType.TEXT),
            TextNode("bold", TextType.BOLD),
            TextNode(" together", TextType.TEXT),
        ]
        self.assertEqual(nodes, expected)


class TestExtractMarkdownImages(unittest.TestCase):
    def test_extract_markdown_images(self):
        matches = extract_markdown_images(
            "This is text with an ![image](https://i.imgur.com/zjjcJKZ.png)"
        )
        self.assertListEqual(
            [("image", "https://i.imgur.com/zjjcJKZ.png")], matches
        )

    def test_extract_markdown_images_multiple(self):
        text = (
            "This is text with a ![rick roll](https://i.imgur.com/aKaOqIh.gif)"
            " and ![obi wan](https://i.imgur.com/fJRm4Vk.jpeg)"
        )
        matches = extract_markdown_images(text)
        self.assertListEqual(
            [
                ("rick roll", "https://i.imgur.com/aKaOqIh.gif"),
                ("obi wan", "https://i.imgur.com/fJRm4Vk.jpeg"),
            ],
            matches,
        )

    def test_extract_markdown_images_none(self):
        text = "This text has no images at all, just a [link](https://example.com)"
        self.assertListEqual([], extract_markdown_images(text))

    def test_extract_markdown_images_empty_alt(self):
        matches = extract_markdown_images("Look: ![](https://example.com/x.png)")
        self.assertListEqual([("", "https://example.com/x.png")], matches)


class TestExtractMarkdownLinks(unittest.TestCase):
    def test_extract_markdown_links(self):
        text = (
            "This is text with a link [to boot dev](https://www.boot.dev)"
            " and [to youtube](https://www.youtube.com/@bootdotdev)"
        )
        matches = extract_markdown_links(text)
        self.assertListEqual(
            [
                ("to boot dev", "https://www.boot.dev"),
                ("to youtube", "https://www.youtube.com/@bootdotdev"),
            ],
            matches,
        )

    def test_extract_markdown_links_single(self):
        matches = extract_markdown_links("Visit [my site](https://example.com) now")
        self.assertListEqual([("my site", "https://example.com")], matches)

    def test_extract_markdown_links_none(self):
        text = "No links here, just an ![image](https://example.com/a.png)"
        self.assertListEqual([], extract_markdown_links(text))

    def test_links_do_not_match_images(self):
        # El lookbehind negativo es la clave: la parte visible de una imagen
        # "![alt](url)" también luce un link "[alt](url)"; no debe casar.
        text = "a ![foto](https://x.com/f.png) b [web](https://x.com) c"
        self.assertListEqual([("web", "https://x.com")], extract_markdown_links(text))


class TestSplitNodesImage(unittest.TestCase):
    def test_single_image(self):
        nodes = [
            TextNode("look: ![alt text](https://x.com/i.png) done", TextType.TEXT)
        ]
        new_nodes = split_nodes_image(nodes)
        self.assertEqual(
            new_nodes,
            [
                TextNode("look: ", TextType.TEXT),
                TextNode("alt text", TextType.IMAGE, "https://x.com/i.png"),
                TextNode(" done", TextType.TEXT),
            ],
        )

    def test_two_images(self):
        nodes = [
            TextNode(
                "a ![one](https://x.com/1.png) b ![two](https://x.com/2.png) c",
                TextType.TEXT,
            )
        ]
        new_nodes = split_nodes_image(nodes)
        self.assertEqual(
            new_nodes,
            [
                TextNode("a ", TextType.TEXT),
                TextNode("one", TextType.IMAGE, "https://x.com/1.png"),
                TextNode(" b ", TextType.TEXT),
                TextNode("two", TextType.IMAGE, "https://x.com/2.png"),
                TextNode(" c", TextType.TEXT),
            ],
        )

    def test_image_at_start_has_no_empty_node(self):
        nodes = [TextNode("![x](https://x.com/a.png) tail", TextType.TEXT)]
        new_nodes = split_nodes_image(nodes)
        self.assertEqual(
            new_nodes,
            [
                TextNode("x", TextType.IMAGE, "https://x.com/a.png"),
                TextNode(" tail", TextType.TEXT),
            ],
        )

    def test_no_image_returns_same_node(self):
        node = TextNode("plain text", TextType.TEXT)
        new_nodes = split_nodes_image([node])
        self.assertEqual(new_nodes, [node])

    def test_non_text_nodes_pass_through(self):
        node = TextNode("b old", TextType.BOLD)
        self.assertEqual(split_nodes_image([node]), [node])


class TestSplitNodesLink(unittest.TestCase):
    def test_single_link(self):
        nodes = [TextNode("go to [boot.dev](https://boot.dev) now", TextType.TEXT)]
        new_nodes = split_nodes_link(nodes)
        self.assertEqual(
            new_nodes,
            [
                TextNode("go to ", TextType.TEXT),
                TextNode("boot.dev", TextType.LINK, "https://boot.dev"),
                TextNode(" now", TextType.TEXT),
            ],
        )

    def test_two_links(self):
        nodes = [
            TextNode(
                "text with a link [to boot dev](https://www.boot.dev)"
                " and [to youtube](https://www.youtube.com/@bootdotdev)",
                TextType.TEXT,
            )
        ]
        new_nodes = split_nodes_link(nodes)
        self.assertEqual(
            new_nodes,
            [
                TextNode("text with a link ", TextType.TEXT),
                TextNode("to boot dev", TextType.LINK, "https://www.boot.dev"),
                TextNode(" and ", TextType.TEXT),
                TextNode(
                    "to youtube",
                    TextType.LINK,
                    "https://www.youtube.com/@bootdotdev",
                ),
            ],
        )

    def test_no_link_returns_same_node(self):
        node = TextNode("plain text", TextType.TEXT)
        self.assertEqual(split_nodes_link([node]), [node])


class TestTextToTextNodes(unittest.TestCase):
    def test_full_course_example(self):
        text = (
            "This is **text** with an _italic_ word and a `code block`"
            " and an ![obi wan image](https://i.imgur.com/fJRm4Vk.jpeg)"
            " and a [link](https://boot.dev)"
        )
        nodes = text_to_textnodes(text)
        self.assertEqual(
            nodes,
            [
                TextNode("This is ", TextType.TEXT),
                TextNode("text", TextType.BOLD),
                TextNode(" with an ", TextType.TEXT),
                TextNode("italic", TextType.ITALIC),
                TextNode(" word and a ", TextType.TEXT),
                TextNode("code block", TextType.CODE),
                TextNode(" and an ", TextType.TEXT),
                TextNode(
                    "obi wan image",
                    TextType.IMAGE,
                    "https://i.imgur.com/fJRm4Vk.jpeg",
                ),
                TextNode(" and a ", TextType.TEXT),
                TextNode("link", TextType.LINK, "https://boot.dev"),
            ],
        )

    def test_plain_text(self):
        self.assertEqual(
            text_to_textnodes("nothing fancy here"),
            [TextNode("nothing fancy here", TextType.TEXT)],
        )

    def test_only_a_link(self):
        self.assertEqual(
            text_to_textnodes("[solo link](https://x.com)"),
            [TextNode("solo link", TextType.LINK, "https://x.com")],
        )

    def test_underscores_in_url_are_not_split(self):
        # Gracias a que links/imagenes se extraen ANTES de dividir por "_",
        # los guiones bajos dentro de una URL no se interpretan como itálica
        nodes = text_to_textnodes("see [my page](https://x.com/a_b_c) now")
        self.assertEqual(
            nodes,
            [
                TextNode("see ", TextType.TEXT),
                TextNode("my page", TextType.LINK, "https://x.com/a_b_c"),
                TextNode(" now", TextType.TEXT),
            ],
        )

    def test_bold_markers_inside_code_are_not_split(self):
        # code se extrae antes que bold: el ** literal queda dentro del CODE
        nodes = text_to_textnodes("run `a ** b` ok")
        self.assertEqual(
            nodes,
            [
                TextNode("run ", TextType.TEXT),
                TextNode("a ** b", TextType.CODE),
                TextNode(" ok", TextType.TEXT),
            ],
        )

    def test_output_roundtrips_to_html(self):
        # Humo: todo lo devuelto debe ser convertible a HTML sin errores.
        # Ojo: el texto del link NO se parsea recursivamente en este proyecto
        # (boot.dev tampoco lo hace), por eso "_info_" sale literal.
        text = "Hello **world** from `boot.dev` [_info_](https://x.com)"
        html = "".join(
            text_node_to_html_node(n).to_html() for n in text_to_textnodes(text)
        )
        self.assertEqual(
            html,
            'Hello <b>world</b> from <code>boot.dev</code>'
            ' <a href="https://x.com">_info_</a>',
        )


if __name__ == "__main__":
    unittest.main()
