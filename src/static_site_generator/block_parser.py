import re
from enum import Enum

from static_site_generator.htmlnode import LeafNode, ParentNode
from static_site_generator.inline_parser import text_to_textnodes
from static_site_generator.textnode import text_node_to_html_node


class BlockType(Enum):
    PARAGRAPH = "paragraph"
    HEADING = "heading"
    CODE = "code"
    IMAGE = "image"
    LIST = "list"
    ORDERED_LIST = "ordered_list"
    QUOTE = "quote"


def block_to_block_type(block: str) -> BlockType:
    lines = block.split("\n")

    # Heading: 1 a 6 '#' seguidos de un espacio. El regex {1,6} rechaza
    # automaticamente "####### x" (7 o mas no es heading valido).
    if re.match(r"^#{1,6} ", block):
        return BlockType.HEADING

    # Code multilinea: abre con ``` y salto de linea, cierra con ```
    if block.startswith("```\n") and block.endswith("```"):
        return BlockType.CODE

    # Imagen: un bloque de UNA sola linea que arranca con ![
    if len(lines) == 1 and lines[0].startswith("!["):
        return BlockType.IMAGE

    # Quote: TODAS las lineas empiezan con '>' (el espacio despues es opcional)
    if all(line.startswith(">") for line in lines):
        return BlockType.QUOTE

    # Lista sin orden: todas las lineas empiezan con "- "
    if all(line.startswith("- ") for line in lines):
        return BlockType.LIST

    # Lista ordenada: la linea N debe empezar con "{N}. " (1-based, incrementando)
    if all(line.startswith(f"{i}. ") for i, line in enumerate(lines, start=1)):
        return BlockType.ORDERED_LIST

    return BlockType.PARAGRAPH


def markdown_to_blocks(markdown: str) -> list[str]:
    # Los bloques de markdown se separan por un doble salto de línea
    raw_blocks = markdown.split("\n\n")
    blocks = []
    for raw_block in raw_blocks:
        block = raw_block.strip()
        # descartamos los bloques vacíos generados por saltos de línea extra
        if block:
            blocks.append(block)
    return blocks


def text_to_children(text: str) -> list:
    """Convierte texto markdown inline en una lista de LeafNodes."""
    return [text_node_to_html_node(tn) for tn in text_to_textnodes(text)]


def paragraph_to_node(block: str):
    # los saltos de línea internos se reemplazan por espacios
    text = " ".join(block.split("\n"))
    return ParentNode("p", text_to_children(text))


def heading_to_node(block: str):
    # block_to_block_type ya garantizó N '#' seguidos de un espacio
    num_hashes = block.index(" ")
    text = block[num_hashes + 1 :]
    return ParentNode(f"h{num_hashes}", text_to_children(text))


def code_to_node(block: str):
    # el bloque NO se parsea como markdown inline: el contenido es literal.
    # Se descartan la línea inicial (``` + salto) y la final (```).
    lines = block.split("\n")
    content = "\n".join(lines[1:-1]) + "\n"
    return ParentNode("pre", [LeafNode("code", content)])


def image_to_node(block: str):
    # una imagen sola termina siendo un único LeafNode <img>
    return text_to_children(block)[0]


def quote_to_node(block: str):
    lines = [line.lstrip(">").strip() for line in block.split("\n")]
    return ParentNode("blockquote", text_to_children(" ".join(lines)))


def unordered_list_to_node(block: str):
    items = [
        ParentNode("li", text_to_children(line[len("- ") :]))
        for line in block.split("\n")
    ]
    return ParentNode("ul", items)


def ordered_list_to_node(block: str):
    items = []
    for i, line in enumerate(block.split("\n"), start=1):
        prefix = f"{i}. "
        items.append(ParentNode("li", text_to_children(line[len(prefix) :])))
    return ParentNode("ol", items)


def block_to_node(block: str, block_type: BlockType):
    if block_type == BlockType.HEADING:
        return heading_to_node(block)
    if block_type == BlockType.CODE:
        return code_to_node(block)
    if block_type == BlockType.IMAGE:
        return image_to_node(block)
    if block_type == BlockType.QUOTE:
        return quote_to_node(block)
    if block_type == BlockType.LIST:
        return unordered_list_to_node(block)
    if block_type == BlockType.ORDERED_LIST:
        return ordered_list_to_node(block)
    return paragraph_to_node(block)


def markdown_to_html_node(markdown: str) -> ParentNode:
    blocks = markdown_to_blocks(markdown)
    children = []
    for block in blocks:
        block_type = block_to_block_type(block)
        children.append(block_to_node(block, block_type))
    return ParentNode("div", children)
