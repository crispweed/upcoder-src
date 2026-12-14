"""Generates lamport-signature.svg, for "The Oldest Digital Signature".

Run with Python 3 from the repository root, writing over the published image:

    python imageSource/hash-signatures/lamport_diagram.py siteData/static/image/posts/lamport-signature.svg

The post's alternative text for the image describes it, so update that with any change here.
"""

import sys

FONT = 'font-family="Arial, sans-serif"'
BITS = [1, 0, 1, 1, 0, 0, 1, 0]
FIRST = 170
PITCH = 84
WIDTH = FIRST + PITCH * len(BITS) + 10
HEIGHT = 250


def Text(x, y, s, size=11, anchor="middle", weight="normal", style="normal", fill="#555555"):
    return (f'  <text x="{x}" y="{y}" {FONT} font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" font-style="{style}" fill="{fill}">{s}</text>')


def Box(x, y, fill, label, h=28):
    return [f'  <rect x="{x}" y="{y}" width="30" height="{h}" rx="3" fill="{fill}" stroke="#444444" '
            f'stroke-width="1.2"/>', Text(x + 15, y + 18, label)]


def Arrow(x):
    return (f'  <line x1="{x}" y1="100" x2="{x}" y2="150" stroke="#444444" stroke-width="1.2" '
            f'marker-end="url(#arrow)"/>')


out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
       f'viewBox="0 0 {WIDTH} {HEIGHT}">',
       '  <defs>',
       '    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"',
       '        orient="auto-start-reverse">',
       '      <path d="M 0 0 L 10 5 L 0 10 z" fill="#444444"/>',
       '    </marker>',
       '  </defs>',
       f'  <rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>']

# Faint separators between the columns, one per digest bit, and before the ellipsis.
for i in range(1, len(BITS) + 1):
    x = FIRST + PITCH * i - PITCH // 2
    out.append(f'  <line x1="{x}" y1="8" x2="{x}" y2="188" stroke="#bbbbbb" stroke-width="1"/>')

out += [Text(20, 38, "digest bits", size=14, anchor="start", fill="#222222"),
        Text(20, 88, "private key", size=14, anchor="start", fill="#222222"),
        Text(20, 130, "hash each", size=14, anchor="start", style="italic"),
        Text(20, 172, "public key", size=14, anchor="start", fill="#222222")]

for i, bit in enumerate(BITS):
    c = FIRST + PITCH * i
    out.append(Text(c, 42, str(bit), size=20, weight="bold", fill="#222222"))
    out += Box(c - 33, 70, "#f0a040" if bit == 0 else "#ffffff", "s0")
    out += Box(c + 3, 70, "#f0a040" if bit == 1 else "#ffffff", "s1")
    out += [Arrow(c - 18), Arrow(c + 18)]
    out += Box(c - 33, 152, "#d8e2f0", "h0")
    out += Box(c + 3, 152, "#d8e2f0", "h1")

ellipsis = FIRST + PITCH * len(BITS) - 12
out += [Text(ellipsis, 90, "…", size=20, fill="#222222"),
        Text(ellipsis, 172, "…", size=20, fill="#222222")]
out += Box(FIRST - 33, 205, "#f0a040", "", h=22)
out.append(Text(FIRST + 5, 221, "revealed in the signature: the secret for each bit", size=14,
                anchor="start", fill="#222222"))
out += ["</svg>", ""]

with open(sys.argv[1], "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out))
