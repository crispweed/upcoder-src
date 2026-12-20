"""Generates the diagrams for "Merkle Trees: One Key for Many Signatures": merkle-tree.svg and
merkle-path.svg, in the style of the Winternitz diagrams.

Run with Python 3 from the repository root, writing over the published images:

    python imageSource/hash-signatures/merkle_diagrams.py siteData/static/image/posts

The post's alternative text for each image describes it, so update that with any change here.
"""

import sys

FONT = 'font-family="Arial, sans-serif"'
LINE = "#444444"
FAINT = "#bbbbbb"
TEXT = "#222222"
NODE_TEXT = "#555555"
SIGNED = "#f0a040"
COMPUTED = "#fdf0dc"
PATH = "#a8d5b5"
PUBLIC = "#d8e2f0"

LEAVES = 8
WIDTH = 800
KEY_Y = 340
LEVEL_YS = [270, 195, 120, 50]
R = 15


def Text(x, y, s, size=13, anchor="middle", weight="normal", style="normal", fill=TEXT):
    return (f'  <text x="{x}" y="{y}" {FONT} font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}">{s}</text>')


def Svg(width, height, body):
    marker = ('    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
              'markerHeight="7" orient="auto-start-reverse">\n'
              f'      <path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/>\n    </marker>')
    return "\n".join(
        [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}">', "  <defs>", marker, "  </defs>",
         f'  <rect width="{width}" height="{height}" fill="#ffffff"/>']
        + body + ["</svg>", ""])


def NodeX(level, index):
    """Leaves are evenly spaced, and each node sits midway above its two children."""
    span = 2 ** level
    first = 190 + 80 * index * span
    last = 190 + 80 * (index * span + span - 1)
    return (first + last) / 2


def Toward(x1, y1, x2, y2, distance):
    """The point at the given distance from (x2, y2), on the way from (x1, y1)."""
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    return x2 - (x2 - x1) * distance / length, y2 - (y2 - y1) * distance / length


def Tree(key_fill, node_fill, edge_color, root_label, highlighted_key=None):
    """The tree of eight one-time keys. key_fill(i) and node_fill(level, index) give fills;
    edge_color(level, index) gives the color of the edge from a node up to its parent."""
    body = []
    # Edges first, so that nodes are drawn over them.
    for level in range(len(LEVEL_YS) - 1):
        for index in range(LEAVES >> level):
            x1, y1 = NodeX(level, index), LEVEL_YS[level]
            x2, y2 = NodeX(level + 1, index // 2), LEVEL_YS[level + 1]
            x1, y1 = Toward(x2, y2, x1, y1, R)
            x2, y2 = Toward(x1, y1, x2, y2, R + 2)
            body.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                        f'stroke="{edge_color(level, index)}" stroke-width="1.4" '
                        f'marker-end="url(#arrow)"/>')
    for i in range(LEAVES):
        x = NodeX(0, i)
        body.append(f'  <line x1="{x}" y1="{KEY_Y - 16}" x2="{x}" y2="{LEVEL_YS[0] + R + 2}" '
                    f'stroke="{edge_color(-1, i)}" stroke-width="1.4" marker-end="url(#arrow)"/>')
        stroke_width = 2.4 if i == highlighted_key else 1.2
        body.append(f'  <rect x="{x - 32}" y="{KEY_Y - 16}" width="64" height="32" rx="5" '
                    f'fill="{key_fill(i)}" stroke="{LINE}" stroke-width="{stroke_width}"/>')
        body.append(Text(x, KEY_Y + 5, f"key {i}", size=12, fill=NODE_TEXT))
    for level, y in enumerate(LEVEL_YS):
        for index in range(LEAVES >> level):
            fill = node_fill(level, index)
            stroke, stroke_width = (SIGNED, 2.4) if fill == COMPUTED else (LINE, 1.2)
            body.append(f'  <circle cx="{NodeX(level, index)}" cy="{y}" r="{R}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{stroke_width}"/>')
    for i in range(LEAVES):
        body.append(Text(NodeX(0, i), LEVEL_YS[0] + 4, i, size=12, fill=NODE_TEXT))
    root_x = NodeX(len(LEVEL_YS) - 1, 0)
    body.append(Text(root_x + R + 10, LEVEL_YS[-1] + 5, root_label, anchor="start", weight="bold"))
    body.append(Text(20, LEVEL_YS[0] + 5, "leaves", anchor="start", style="italic", fill=NODE_TEXT))
    body.append(Text(20, KEY_Y - 4, "one-time", anchor="start", style="italic", fill=NODE_TEXT))
    body.append(Text(20, KEY_Y + 12, "public keys", anchor="start", style="italic",
                     fill=NODE_TEXT))
    return body


def WholeTree():
    root = len(LEVEL_YS) - 1
    body = Tree(key_fill=lambda i: "#ffffff",
                node_fill=lambda level, index: PUBLIC if level == root else "#ffffff",
                edge_color=lambda level, index: LINE,
                root_label="root: the public key")
    return Svg(WIDTH, 380, body)


def PathTree(signed):
    """The tree as a verifier sees it, checking a signature by one-time key `signed`."""
    on_path = {(level, signed >> level) for level in range(len(LEVEL_YS))}
    siblings = {(level, (signed >> level) ^ 1) for level in range(len(LEVEL_YS) - 1)}

    def NodeFill(level, index):
        if (level, index) in on_path:
            return COMPUTED
        if (level, index) in siblings:
            return PATH
        return "#ffffff"

    def EdgeColor(level, index):
        if level < 0:
            return LINE if index == signed else FAINT
        return LINE if (level, index) in on_path or (level, index) in siblings else FAINT

    body = Tree(key_fill=lambda i: SIGNED if i == signed else "#ffffff",
                node_fill=NodeFill, edge_color=EdgeColor,
                root_label="compare with the public key", highlighted_key=signed)
    legend_y = 400
    items = [(SIGNED, "the one-time public key, from the signature"),
             (PATH, "the authentication path, from the signature"),
             (COMPUTED, "computed by the verifier")]
    for i, (fill, label) in enumerate(items):
        y = legend_y + 26 * i
        stroke, stroke_width = (SIGNED, 2) if fill == COMPUTED else (LINE, 1)
        body.append(f'  <rect x="190" y="{y - 11}" width="22" height="16" rx="3" fill="{fill}" '
                    f'stroke="{stroke}" stroke-width="{stroke_width}"/>')
        body.append(Text(224, y + 2, label, anchor="start"))
    return Svg(WIDTH, legend_y + 70, body)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    for name, svg in [("merkle-tree", WholeTree()), ("merkle-path", PathTree(5))]:
        with open(f"{out_dir}/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
