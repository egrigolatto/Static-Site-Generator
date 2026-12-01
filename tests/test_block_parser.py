import unittest

from static_site_generator.block_parser import (
    BlockType,
    block_to_block_type,
    markdown_to_blocks,
    markdown_to_html_node,
)


class TestMarkdownToBlocks(unittest.TestCase):
    def test_markdown_to_blocks(self):
        md = """
This is **bolded** paragraph

This is another paragraph with _italic_ text and `code` here
This is the same paragraph on a new line

- This is a list
- with items
"""
        blocks = markdown_to_blocks(md)
        self.assertEqual(
            blocks,
            [
                "This is **bolded** paragraph",
                "This is another paragraph with _italic_ text and `code` here\n"
                "This is the same paragraph on a new line",
                "- This is a list\n- with items",
            ],
        )

    def test_heading_paragraph_list(self):
        md = """# This is a heading

This is a paragraph of text. It has some **bold** and _italic_ words inside of it.

- This is the first list item in a list block
- This is a list item
- This is another list item
"""
        blocks = markdown_to_blocks(md)
        self.assertEqual(
            blocks,
            [
                "# This is a heading",
                "This is a paragraph of text. It has some **bold**"
                " and _italic_ words inside of it.",
                "- This is the first list item in a list block\n"
                "- This is a list item\n"
                "- This is another list item",
            ],
        )

    def test_strips_leading_trailing_whitespace(self):
        md = "   \n\n  hello  \n\n\n\ttabs too\t\n\n  "
        self.assertEqual(markdown_to_blocks(md), ["hello", "tabs too"])

    def test_excessive_newlines_removed(self):
        md = "first\n\n\n\n\nsecond"
        # 5 saltos = separadores "\n\n" que dejan bloques vacíos por el medio
        self.assertEqual(markdown_to_blocks(md), ["first", "second"])

    def test_single_newline_stays_inside_block(self):
        md = "line one\nline two"
        self.assertEqual(markdown_to_blocks(md), ["line one\nline two"])

    def test_empty_string(self):
        self.assertEqual(markdown_to_blocks(""), [])

    def test_only_whitespace(self):
        self.assertEqual(markdown_to_blocks("\n \n\n\t\n"), [])

    def test_single_block(self):
        self.assertEqual(
            markdown_to_blocks("just a paragraph"), ["just a paragraph"]
        )


class TestBlockToBlockType(unittest.TestCase):
    def test_heading_h1(self):
        self.assertEqual(
            block_to_block_type("# Big heading"), BlockType.HEADING
        )

    def test_heading_h6(self):
        self.assertEqual(block_to_block_type("###### Small"), BlockType.HEADING)

    def test_heading_seven_hashes_is_paragraph(self):
        self.assertEqual(
            block_to_block_type("####### too many"), BlockType.PARAGRAPH
        )

    def test_heading_without_space_is_paragraph(self):
        self.assertEqual(block_to_block_type("#hashtag"), BlockType.PARAGRAPH)

    def test_code_block(self):
        block = "```\ndef hello():\n    print('hi')\n```"
        self.assertEqual(block_to_block_type(block), BlockType.CODE)

    def test_code_block_unclosed_is_paragraph(self):
        block = "```\nno closing fence"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_image_block(self):
        block = "![obi wan](https://i.imgur.com/fJRm4Vk.jpeg)"
        self.assertEqual(block_to_block_type(block), BlockType.IMAGE)

    def test_image_mixed_with_text_is_paragraph(self):
        block = "![alt](https://x.com/a.png)\nmore lines"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_quote(self):
        block = "> to be\n> or not to be"
        self.assertEqual(block_to_block_type(block), BlockType.QUOTE)

    def test_quote_without_space(self):
        block = ">no space is allowed too\n>and here"
        self.assertEqual(block_to_block_type(block), BlockType.QUOTE)

    def test_quote_one_line_missing_gt_is_paragraph(self):
        block = "> quoted\n> also\nnot quoted"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_unordered_list(self):
        block = "- first\n- second\n- third"
        self.assertEqual(block_to_block_type(block), BlockType.LIST)

    def test_unordered_list_missing_dash_space_is_paragraph(self):
        block = "- ok\n-nospace"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_ordered_list(self):
        block = "1. one\n2. two\n3. three"
        self.assertEqual(block_to_block_type(block), BlockType.ORDERED_LIST)

    def test_ordered_list_not_starting_at_one(self):
        block = "2. two\n3. three"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_ordered_list_not_incrementing(self):
        block = "1. one\n3. three"
        self.assertEqual(block_to_block_type(block), BlockType.PARAGRAPH)

    def test_ordered_double_digit(self):
        lines = "\n".join(f"{i}. item {i}" for i in range(1, 12))
        self.assertEqual(block_to_block_type(lines), BlockType.ORDERED_LIST)

    def test_plain_paragraph(self):
        self.assertEqual(
            block_to_block_type("Just some normal text"), BlockType.PARAGRAPH
        )


class TestMarkdownToHtmlNode(unittest.TestCase):
    def test_paragraphs(self):
        md = """
This is **bolded** paragraph
text in a p
tag here

This is another paragraph with _italic_ text and `code` here

"""
        node = markdown_to_html_node(md)
        html = node.to_html()
        self.assertEqual(
            html,
            "<div><p>This is <b>bolded</b> paragraph text in a p tag"
            " here</p><p>This is another paragraph with <i>italic</i>"
            " text and <code>code</code> here</p></div>",
        )

    def test_codeblock(self):
        md = """
```
This is text that _should_ remain
the **same** even with inline stuff
```
"""
        node = markdown_to_html_node(md)
        html = node.to_html()
        self.assertEqual(
            html,
            "<div><pre><code>This is text that _should_ remain"
            "\nthe **same** even with inline stuff\n</code></pre></div>",
        )

    def test_headings(self):
        md = """
# H1 with **bold**

###### H6 plain
"""
        html = markdown_to_html_node(md).to_html()
        self.assertEqual(
            html,
            "<div><h1>H1 with <b>bold</b></h1><h6>H6 plain</h6></div>",
        )

    def test_unordered_list(self):
        md = """
- first **item**
- second item
"""
        html = markdown_to_html_node(md).to_html()
        self.assertEqual(
            html,
            "<div><ul><li>first <b>item</b></li><li>second item</li></ul></div>",
        )

    def test_ordered_list(self):
        md = """
1. one
2. **two**
3. three
"""
        html = markdown_to_html_node(md).to_html()
        self.assertEqual(
            html,
            "<div><ol><li>one</li><li><b>two</b></li><li>three</li></ol></div>",
        )

    def test_quote(self):
        md = """
> to be, **or not** to be
> that is the question
"""
        html = markdown_to_html_node(md).to_html()
        self.assertEqual(
            html,
            "<div><blockquote>to be, <b>or not</b> to be"
            " that is the question</blockquote></div>",
        )

    def test_image_block(self):
        md = """
![obi wan](https://i.imgur.com/fJRm4Vk.jpeg)
"""
        html = markdown_to_html_node(md).to_html()
        # nota: LeafNode añade </img> (void element); los browsers lo ignoran
        self.assertEqual(
            html,
            '<div><img src="https://i.imgur.com/fJRm4Vk.jpeg"'
            " alt=\"obi wan\"></img></div>",
        )

    def test_mixed_document(self):
        md = """
# My Blog

Here's a [link](https://boot.dev) and an image:

- point one
- point two

> a wise quote
"""
        html = markdown_to_html_node(md).to_html()
        self.assertEqual(
            html,
            "<div><h1>My Blog</h1>"
            '<p>Here\'s a <a href="https://boot.dev">link</a> and an image:</p>'
            "<ul><li>point one</li><li>point two</li></ul>"
            "<blockquote>a wise quote</blockquote></div>",
        )

    def test_empty_document(self):
        # un documento sin bloques no puede renderizarse (ParentNode exige
        # children); el generador nunca debería pasarle markdown vacío
        node = markdown_to_html_node("")
        self.assertEqual(node.tag, "div")
        self.assertEqual(node.children, [])
        with self.assertRaises(ValueError):
            node.to_html()


if __name__ == "__main__":
    unittest.main()
