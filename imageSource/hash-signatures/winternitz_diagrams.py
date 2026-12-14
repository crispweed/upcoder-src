"""Generates the Winternitz diagrams for "The Oldest Digital Signature": winternitz-pair.svg,
winternitz-checksum.svg and winternitz-checksum-forgery.svg, in the style of winternitz-chain.svg,
whose own source wasn't kept.

Run with Python 3 from the repository root, writing over the published images:

    python imageSource/hash-signatures/winternitz_diagrams.py siteData/static/image/posts

The post's alternative text for each image describes it, so update that with any change here.
"""

import sys

FONT = 'font-family="Arial, sans-serif"'
LINE = "#444444"
TEXT = "#222222"
NODE_TEXT = "#555555"
SIGNED = "#f0a040"
PUBLIC = "#d8e2f0"
EASY = "#2e8b57"
HARD = "#c03030"


def Text(x, y, s, size=13, anchor="middle", weight="normal", style="normal", fill=TEXT):
    return (f'  <text x="{x}" y="{y}" {FONT} font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}">{s}</text>')


def Arrow(x1, y, x2, color=LINE, width=1.2, marker="arrow", dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'  <line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="{width}"'
            f'{dash_attr} marker-end="url(#{marker})"/>')


def Chain(xs, y, labels, fills, r, reverse=False):
    """A chain of nodes at the given x positions, with arrows in the direction of hashing."""
    out = []
    for i in range(len(xs) - 1):
        a, b = xs[i], xs[i + 1]
        if reverse:
            out.append(Arrow(b - r, y, a + r + 1))
        else:
            out.append(Arrow(a + r, y, b - r - 1))
    for x, label, fill in zip(xs, labels, fills):
        out.append(f'  <circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{LINE}" '
                   f'stroke-width="1.2"/>')
        out.append(Text(x, y + 4, label, size=11 if r >= 11 else 10, fill=NODE_TEXT))
    return out


def Bracket(x1, x2, y, up, text, text_y):
    tick = 6 if up else -6
    return [f'  <path d="M {x1} {y + tick} L {x1} {y} L {x2} {y} L {x2} {y + tick}" fill="none" '
            f'stroke="{LINE}" stroke-width="1.2"/>',
            Text((x1 + x2) / 2, text_y, text)]


def Defs():
    def Marker(name, color):
        return (f'    <marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
                f'markerHeight="7" orient="auto-start-reverse">\n'
                f'      <path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/>\n    </marker>')
    return ["  <defs>", Marker("arrow", LINE), Marker("easy", EASY), Marker("hard", HARD),
            "  </defs>"]


def Svg(width, height, body):
    return "\n".join(
        [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
         f'viewBox="0 0 {width} {height}">']
        + Defs()
        + [f'  <rect width="{width}" height="{height}" fill="#ffffff"/>']
        + body + ["</svg>", ""])


def PairOfChains():
    xs = [55 + 46 * i for i in range(16)]
    digit = 5
    top_y, bottom_y = 100, 190
    body = [f'  <rect x="{xs[digit] - 19}" y="{top_y - 19}" width="38" height="{bottom_y - top_y + 38}" '
            f'rx="6" fill="#fdf0dc"/>']
    body += Bracket(xs[digit], xs[15], 60, True, "anyone can hash on from here: the digit is at least 5", 50)
    body += Chain(xs, top_y, [str(i) for i in range(16)],
                  [SIGNED if i == digit else PUBLIC if i == 15 else "#ffffff" for i in range(16)], 11)
    body += [Text(xs[0], top_y + 32, "secret"), Text(xs[15], top_y + 32, "public key")]
    body += [Text(xs[0], bottom_y - 22, "public key"), Text(xs[15], bottom_y - 22, "secret")]
    body += Chain(xs, bottom_y, [str(i) for i in range(16)],
                  [SIGNED if i == digit else PUBLIC if i == 0 else "#ffffff" for i in range(16)], 11,
                  reverse=True)
    body += Bracket(xs[0], xs[digit], 230, False, "anyone can hash on from here: the digit is at most 5", 250)
    return Svg(800, 270, body)


def Checksum(forgery):
    """The message's chains and the reverse chains of its checksum, the sum of its digits.
    With forgery, also what a forger raising the first digit would need."""
    xs = [190 + 38 * i for i in range(16)]
    r = 10
    # (group heading, signed value, value the forger needs, reverse chain)
    rows = [
        ("message", 5, 12, False),
        (None, 12, 12, False),
        (None, 0, 0, False),
        (None, 9, 9, False),
        ("checksum 26 → 33" if forgery else "checksum 26", 1, 2, True),
        (None, 10, 1, True),
    ]
    row_ys = [70, 110, 150, 190, 290, 345]
    body = []
    for (group, signed, needed, reverse), y in zip(rows, row_ys):
        if not forgery:
            needed = signed
        if group:
            heading_y = y - 40
            body.append(Text(20, heading_y, group, anchor="start", style="italic", fill=NODE_TEXT))
            ends = ("public key", "secret") if reverse else ("secret", "public key")
            body += [Text(xs[0], heading_y, ends[0]), Text(xs[15], heading_y, ends[1])]
        label = str(signed) if needed == signed else f"{signed} → {needed}"
        body.append(Text(20, y + 5, label, anchor="start"))
        public = 0 if reverse else 15
        body += Chain(xs, y, [str(i) for i in range(16)],
                      [SIGNED if i == signed else PUBLIC if i == public else "#ffffff"
                       for i in range(16)], r, reverse=reverse)
        if needed != signed:
            easy = (needed > signed) != reverse
            color, marker = (EASY, "easy") if easy else (HARD, "hard")
            body.append(f'  <circle cx="{xs[needed]}" cy="{y}" r="{r + 4}" fill="none" stroke="{color}" '
                        f'stroke-width="2" stroke-dasharray="4 3"/>')
            # An arc above the chain, from the signed value to the one the forger needs.
            x1, x2 = xs[signed], xs[needed]
            dash = "" if easy else 'stroke-dasharray="5 3" '
            body.append(f'  <path d="M {x1} {y - r - 2} C {x1} {y - 32}, {x2} {y - 32}, '
                        f'{x2} {y - r - 5}" fill="none" stroke="{color}" stroke-width="1.6" '
                        f'{dash}marker-end="url(#{marker})"/>')
            note = "hashing forwards: easy" if easy else "hashing backwards: reversing the hash"
            if max(x1, x2) > 600:
                body.append(Text(min(x1, x2) - 24, y - 16, note, anchor="end", weight="bold",
                                 fill=color))
            else:
                body.append(Text(max(x1, x2) + 24, y - 16, note, anchor="start", weight="bold",
                                 fill=color))
    return Svg(800, 370, body)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    for name, svg in [("winternitz-pair", PairOfChains()),
                      ("winternitz-checksum", Checksum(forgery=False)),
                      ("winternitz-checksum-forgery", Checksum(forgery=True))]:
        with open(f"{out_dir}/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
