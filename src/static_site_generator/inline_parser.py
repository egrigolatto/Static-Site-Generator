import re

from static_site_generator.textnode import TextNode, TextType


def extract_markdown_images(text: str) -> list[tuple[str, str]]:
    # ![alt](url)  ->  [(alt, url), ...]
    pattern = r"!\[(.*?)\]\((.*?)\)"
    return re.findall(pattern, text)


def extract_markdown_links(text: str) -> list[tuple[str, str]]:
    # [anchor](url) -> [(anchor, url), ...]
    # (?<!!) = lookbehind negativo: evita casar la parte [alt](url) de una imagen
    pattern = r"(?<!!)\[(.*?)\]\((.*?)\)"
    return re.findall(pattern, text)


def split_nodes_delimiter(
    old_nodes: list[TextNode], delimiter: str, text_type: TextType
) -> list[TextNode]:
    new_nodes: list[TextNode] = []
    for old_node in old_nodes:
        # Solo intentamos dividir nodos de texto plano; el resto pasa tal cual
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
            continue
        parts = old_node.text.split(delimiter)
        # Un texto con N delimitadores se parte en N+1 pedazos.
        # Cantidades impares de pedazos => delimitadores sin cerrar.
        if len(parts) % 2 == 0:
            raise ValueError(
                f"Invalid markdown syntax: unmatched delimiter '{delimiter}'"
                f" in text '{old_node.text}'"
            )
        for index, part in enumerate(parts):
            # índices pares son texto normal, impares son los que quedaron
            # entre dos delimitadores => el tipo buscado (code, bold, etc.)
            if index % 2 == 0:
                new_nodes.append(TextNode(part, TextType.TEXT))
            else:
                new_nodes.append(TextNode(part, text_type))
    return new_nodes


def split_nodes_image(old_nodes: list[TextNode]) -> list[TextNode]:
    new_nodes: list[TextNode] = []
    for old_node in old_nodes:
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
            continue
        images = extract_markdown_images(old_node.text)
        if not images:
            new_nodes.append(old_node)
            continue
        remaining = old_node.text
        for alt, url in images:
            # corto en la primer ocurrencia de ESTA imagen exacta
            pieces = remaining.split(f"![{alt}]({url})", 1)
            if pieces[0]:
                new_nodes.append(TextNode(pieces[0], TextType.TEXT))
            new_nodes.append(TextNode(alt, TextType.IMAGE, url))
            remaining = pieces[1]
        if remaining:
            new_nodes.append(TextNode(remaining, TextType.TEXT))
    return new_nodes


def split_nodes_link(old_nodes: list[TextNode]) -> list[TextNode]:
    new_nodes: list[TextNode] = []
    for old_node in old_nodes:
        if old_node.text_type != TextType.TEXT:
            new_nodes.append(old_node)
            continue
        links = extract_markdown_links(old_node.text)
        if not links:
            new_nodes.append(old_node)
            continue
        remaining = old_node.text
        for anchor, url in links:
            pieces = remaining.split(f"[{anchor}]({url})", 1)
            if pieces[0]:
                new_nodes.append(TextNode(pieces[0], TextType.TEXT))
            new_nodes.append(TextNode(anchor, TextType.LINK, url))
            remaining = pieces[1]
        if remaining:
            new_nodes.append(TextNode(remaining, TextType.TEXT))
    return new_nodes


def text_to_textnodes(text: str) -> list[TextNode]:
    nodes = [TextNode(text, TextType.TEXT)]
    # Orden con fundamentos:
    # 1. imágenes y links PRIMERO: aíslan sus URLs en nodos propios, y así
    #    los delimitadores de texto (` ** _) que aparezcan dentro de una URL
    #    (p.ej. "https://x.com/a_b_c") no se re-procesan por error.
    # 2. code antes que bold/italic: un `**literal**` en código no termina
    #    convirtiéndose en negrita por el mismo motivo.
    # 3. bold e italic entre sí son independientes (delimitadores distintos).
    nodes = split_nodes_image(nodes)
    nodes = split_nodes_link(nodes)
    nodes = split_nodes_delimiter(nodes, "`", TextType.CODE)
    nodes = split_nodes_delimiter(nodes, "**", TextType.BOLD)
    nodes = split_nodes_delimiter(nodes, "_", TextType.ITALIC)
    return nodes
