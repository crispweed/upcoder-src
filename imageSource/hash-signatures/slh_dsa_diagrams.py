"""Generates top-tree.svg, tree-of-trees.svg, tree-of-trees-key.svg and shared-tree.svg, for "A Tree
of Trees: Signing Without State"; slh-fors-share.svg, slh-fors-repeat.svg and slh-fors.svg, for
"Surviving Key Reuse with a Forest of Secrets"; and slh-tree-of-trees.svg, for "SLH-DSA: Putting It All
Together". They are in the style of the Merkle tree diagrams.

Run with Python 3 from the repository root, writing over the published images:

    python imageSource/hash-signatures/slh_dsa_diagrams.py siteData/static/image/posts

The posts' alternative text for each image describes it, so update that with any change here.
"""

import math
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
BUILT_EARLIER = "#d8e2f0"
PUBLIC_ROOT = "#7fa3d1"
FRAME = "#4a74a8"
SIGNING = "#c0392b"
KEY_BACKGROUND = "#f3f6fa"
KEY_BORDER = "#d5dde8"
WIDTH = 800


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


def Line(x1, y1, x2, y2, color=LINE, width=1.4, arrow=False, dotted=False):
    extra = ' marker-end="url(#arrow)"' if arrow else ""
    if dotted:
        extra += ' stroke-dasharray="2 3"'
    return (f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{width}"{extra}/>')


def Circle(x, y, r, fill, stroke=LINE, stroke_width=1.2):
    return (f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{stroke_width}"/>')


def Box(x, y, w, h, fill, stroke=LINE, stroke_width=1.2, rx=3):
    return (f'  <rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{stroke_width}"/>')


def Legend(x, y, items):
    body = []
    for i, (fill, stroke, label) in enumerate(items):
        row_y = y + 26 * i
        stroke_width = 2 if stroke == SIGNED else 1
        body.append(Box(x, row_y - 11, 22, 16, fill, stroke, stroke_width))
        body.append(Text(x + 34, row_y + 2, label, anchor="start"))
    return body


# The tree of trees: three layers of trees with four leaves each, a small stand-in for the real ones.

MINI_LEAF_SPACING = 26
MINI_LEVEL_GAP = 28
MINI_R = 6
TREE_XS = [220, 370, 520, 670]
TOP_X = sum(TREE_XS) / len(TREE_XS)
LAYER_YS = [40, 170, 300]


def MiniLeafX(cx, i):
    return cx + (i - 1.5) * MINI_LEAF_SPACING


def MiniLeafY(top_y):
    return top_y + 2 * MINI_LEVEL_GAP


def MiniTree(cx, top_y, computed, fill=COMPUTED):
    """A tree of four one-time keys, drawn solid if it is computed, and faint if not."""
    color = LINE if computed else FAINT
    if not computed:
        fill = "#ffffff"
    level_xs = [[MiniLeafX(cx, i) for i in range(4)]]
    level_xs.append([(level_xs[0][2 * i] + level_xs[0][2 * i + 1]) / 2 for i in range(2)])
    level_xs.append([cx])
    body = []
    for level in range(2):
        y1 = top_y + (2 - level) * MINI_LEVEL_GAP
        y2 = y1 - MINI_LEVEL_GAP
        for i, x1 in enumerate(level_xs[level]):
            body.append(Line(x1, y1, level_xs[level + 1][i // 2], y2, color, 1.2))
    for level in (1, 2):
        y = top_y + (2 - level) * MINI_LEVEL_GAP
        for x in level_xs[level]:
            body.append(Circle(x, y, MINI_R, fill, color))
    leaf_y = MiniLeafY(top_y)
    for x in level_xs[0]:
        body.append(Box(x - 7, leaf_y - 7, 14, 14, fill, color, 1.2, rx=2))
    return body


CHOSEN = [2, 1, 3]  # the leaf used in the top, middle and bottom trees


def PublicRoot(fill):
    return [Box(TOP_X - MINI_R - 1, LAYER_YS[0] - MINI_R - 1, 2 * MINI_R + 2, 2 * MINI_R + 2,
                fill, LINE, 1.6, rx=7),
            Text(TOP_X + 16, LAYER_YS[0] + 5, "root: the public key", anchor="start",
                 weight="bold")]


SIGNING_RING_R = 13


def SigningMarker(name, color):
    return (f'  <defs>\n    <marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" '
            'markerWidth="6" markerHeight="6" orient="auto">\n'
            f'      <path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/>\n    </marker>\n  </defs>')


SIGNING_MARKERS = [SigningMarker("signing-arrow", SIGNING), SigningMarker("faint-arrow", FAINT)]


def SigningArrow(key_x, key_y, x, y, ring_r=SIGNING_RING_R, signs=True):
    """A ring around a one-time key, and an arrow from it to what the key signs. The colour sets signing
    apart from the plain lines within a tree, which are hashing. If the key doesn't sign here, the arrow
    is faint, and starts where it would with a ring, but the ring is left out. Needs SIGNING_MARKERS in
    the image."""
    length = math.hypot(x - key_x, y - key_y)
    start_x = key_x + (x - key_x) * ring_r / length
    start_y = key_y + (y - key_y) * ring_r / length
    color, width, marker = ((SIGNING, 1.8, "signing-arrow") if signs else
                            (FAINT, 1.4, "faint-arrow"))
    body = [Circle(key_x, key_y, ring_r, "none", SIGNING, 2.2)] if signs else []
    body.append(f'  <line x1="{start_x:.1f}" y1="{start_y:.1f}" x2="{x:.1f}" y2="{y:.1f}" '
                f'stroke="{color}" stroke-width="{width}" stroke-dasharray="5 4" '
                f'marker-end="url(#{marker})"/>')
    return body


def SigningArrows(tree_x, layer):
    """The arrows from each key of a tree to the roots of the trees in the layer below."""
    body = []
    for i in range(4):
        body += SigningArrow(MiniLeafX(tree_x, i), MiniLeafY(LAYER_YS[layer]),
                             TREE_XS[i], LAYER_YS[layer + 1] - MINI_R - 2, signs=i == CHOSEN[layer])
    return body


def TreeLayers():
    """The three layers of trees and the signing arrows between them, without what the bottom layer
    signs. Needs SIGNING_MARKERS in the image."""
    body = SigningArrows(TOP_X, 0) + SigningArrows(TREE_XS[CHOSEN[0]], 1)
    body += MiniTree(TOP_X, LAYER_YS[0], True, BUILT_EARLIER)
    for layer in (1, 2):
        for i, x in enumerate(TREE_XS):
            body += MiniTree(x, LAYER_YS[layer], i == CHOSEN[layer - 1])

    body += PublicRoot(PUBLIC_ROOT)
    for label, y in [("top layer", LAYER_YS[0]), ("middle layer", LAYER_YS[1]),
                     ("bottom layer", LAYER_YS[2])]:
        body.append(Text(20, y + MINI_LEVEL_GAP + 5, label, anchor="start", style="italic",
                         fill=NODE_TEXT))
    return body


def TopTree():
    """The top tree alone, as built to make the key. It is drawn as it is in the tree of trees, so that
    the reader recognises it there."""
    body = MiniTree(TOP_X, LAYER_YS[0], True, fill=BUILT_EARLIER)
    body += PublicRoot(PUBLIC_ROOT)
    body.append(Text(TOP_X, MiniLeafY(LAYER_YS[0]) + 30, "one-time keys", size=12, style="italic",
                     fill=NODE_TEXT))
    return Svg(WIDTH, MiniLeafY(LAYER_YS[0]) + 46, body)


def BuiltLayers():
    """The layers of trees when signing: the top tree, framed, is already built, and one tree in each
    layer below is built to sign."""
    frame_w = 330
    frame_y = LAYER_YS[0] - 22
    body = SIGNING_MARKERS + [
        Box(TOP_X - frame_w / 2, frame_y, frame_w, MiniLeafY(LAYER_YS[0]) + 18 - frame_y,
            "#ffffff", FRAME, 2, rx=12)]
    body += TreeLayers()
    body.append(Text(TOP_X + frame_w / 2 + 14, LAYER_YS[0] + MINI_LEVEL_GAP + 5, "already built",
                     anchor="start", weight="bold", fill=FRAME))
    return body


def DigestBox(x, y):
    w, h = 170, 28
    return [Box(x - w / 2, y - h / 2, w, h, "#ffffff", LINE, 1.4),
            Text(x, y + 5, "the message digest")]


def TreeOfTrees():
    """The bottom layer's key signs the message's digest."""
    x = MiniLeafX(TREE_XS[CHOSEN[1]], CHOSEN[2])
    digest_y = 420
    body = BuiltLayers()
    body += SigningArrow(x, MiniLeafY(LAYER_YS[2]), x, digest_y - 14)
    body += DigestBox(x, digest_y)
    return Svg(WIDTH, digest_y + 32, body)


def TreeOfTreesWithFors():
    """The bottom layer's keys each sign a few-time key, and the few-time key signs the digest."""
    bottom_x = TREE_XS[CHOSEN[1]]
    fors_y, digest_y = 428, 500
    w, h = 56, 26
    body = BuiltLayers()
    for i in range(4):
        chosen = i == CHOSEN[2]
        x = bottom_x + (i - 1.5) * 70
        body += SigningArrow(MiniLeafX(bottom_x, i), MiniLeafY(LAYER_YS[2]), x, fors_y - h / 2 - 1,
                             signs=chosen)
        body.append(Box(x - w / 2, fors_y - h / 2, w, h, SIGNED if chosen else "#ffffff",
                        LINE if chosen else FAINT, 1.6 if chosen else 1.2))
        body.append(Text(x, fors_y + 4.5, "FORS", weight="bold" if chosen else "normal",
                         fill=TEXT if chosen else FAINT))
        if chosen:
            body += SigningArrow(x, fors_y, x, digest_y - 14, ring_r=h / 2)[1:]
            body += DigestBox(x, digest_y)
    body.append(Text(20, fors_y + 5, "few-time keys", anchor="start", style="italic", fill=NODE_TEXT))
    return Svg(WIDTH, digest_y + 32, body)


def TreeOfTreesKey():
    """The key to the tree of trees, as an image of its own, so that a preview image made from the
    diagram doesn't include it."""
    x, y, w, h = 80, 4, 640, 68
    row_y = y + 24
    body = SIGNING_MARKERS + [Box(x, y, w, h, KEY_BACKGROUND, KEY_BORDER, 1, rx=8)]
    body += Legend(x + 24, row_y, [
        (COMPUTED, LINE, "built now to sign this message"),
        ("#ffffff", FAINT, "not needed, not yet built"),
    ])
    signing_x, signing_y = x + 300, row_y - 3
    body += SigningArrow(signing_x, signing_y, signing_x + 32, signing_y, ring_r=7)
    body.append(Text(signing_x + 42, row_y + 2, "one-time key signs another root, or the digest",
                     anchor="start"))
    return Svg(WIDTH, y + h + 4, body)


# Two signatures whose paths share a middle tree. Trees below the top one are drawn as boxes, naming
# what they are generated from in place of their structure.

SHARED_TOP_Y = 24
SHARED_MIDDLE_Y = 156
SHARED_BOTTOM_Y = 284
SHARED_DIGEST_Y = 404
SHARED_SECOND_PATH = [2, 3, 0]
BOX_TREE_W = 156
BOX_TREE_H = 58
BOX_LEAF_SPACING = 32
SHARED_BAND = "#eaf5ee"


def BoxLeafX(cx, i):
    return cx + (i - 1.5) * BOX_LEAF_SPACING


def KeyNumbers(xs, y):
    return [Text(x, y + 3.5, str(i), size=10) for i, x in enumerate(xs)]


def BoxTree(cx, top_y, position):
    """A generated tree: its root on the top edge of a box, and its one-time keys along the bottom."""
    leaf_xs = [BoxLeafX(cx, i) for i in range(4)]
    leaf_y = top_y + BOX_TREE_H
    body = [Box(cx - BOX_TREE_W / 2, top_y, BOX_TREE_W, BOX_TREE_H, COMPUTED, LINE, 1.4, rx=8),
            Circle(cx, top_y, MINI_R, COMPUTED),
            Text(cx, top_y + 29, f"seed + position {position}", size=12.5, weight="bold")]
    for x in leaf_xs:
        body.append(Box(x - 8, leaf_y - 8, 16, 16, "#ffffff", LINE, 1.2, rx=2))
    return body + KeyNumbers(leaf_xs, leaf_y)


def SharedPath(cx, path, digest_label):
    """One signature, from the top tree to the digest. The bottom tree is placed to the side of the
    middle tree that its key is on, so that the two paths visibly part."""
    top_key, middle_key, bottom_key = path
    middle_x = cx + 20
    bottom_x = middle_x + (middle_key - 1.5) * 36
    top_leaf_xs = [MiniLeafX(cx, i) for i in range(4)]
    digest_x = BoxLeafX(bottom_x, bottom_key)
    w, h = 176, 28

    body = MiniTree(cx, SHARED_TOP_Y, True, fill=BUILT_EARLIER)
    body += KeyNumbers(top_leaf_xs, MiniLeafY(SHARED_TOP_Y))
    body.append(Circle(cx, SHARED_TOP_Y, MINI_R + 1, PUBLIC_ROOT, LINE, 1.6))
    body.append(Text(cx + 16, SHARED_TOP_Y + 5, "root: the public key", size=12, anchor="start"))
    body += BoxTree(middle_x, SHARED_MIDDLE_Y, f"[{top_key}]")
    body += BoxTree(bottom_x, SHARED_BOTTOM_Y, f"[{top_key}, {middle_key}]")
    body += SigningArrow(top_leaf_xs[top_key], MiniLeafY(SHARED_TOP_Y),
                         middle_x, SHARED_MIDDLE_Y - MINI_R - 2)
    body += SigningArrow(BoxLeafX(middle_x, middle_key), SHARED_MIDDLE_Y + BOX_TREE_H,
                         bottom_x, SHARED_BOTTOM_Y - MINI_R - 2)
    body += SigningArrow(digest_x, SHARED_BOTTOM_Y + BOX_TREE_H, digest_x, SHARED_DIGEST_Y - h / 2)
    body.append(Box(digest_x - w / 2, SHARED_DIGEST_Y - h / 2, w, h, "#ffffff", LINE, 1.4))
    body.append(Text(digest_x, SHARED_DIGEST_Y + 5, digest_label))
    return body


def SharedTree():
    band_y = SHARED_MIDDLE_Y - 20
    body = SIGNING_MARKERS + [
        Box(20, band_y, WIDTH - 40, BOX_TREE_H + 40, SHARED_BAND, PATH, 1.4, rx=12)]
    body += SharedPath(190, CHOSEN, "one message digest")
    body += SharedPath(590, SHARED_SECOND_PATH, "another message digest")
    body.append(Text(410, SHARED_MIDDLE_Y + 24, "same seed and position,", size=14, weight="bold"))
    body.append(Text(410, SHARED_MIDDLE_Y + 43, "so the same root", size=14, weight="bold"))
    return Svg(WIDTH, SHARED_DIGEST_Y + 30, body)


# A few-time signature: three trees of eight secrets, a small stand-in for the post's 16 trees of 65,536.

FORS_TREES_X = [150, 400, 650]
FORS_LEAF_SPACING = 30
FORS_SECRET_Y = 330
FORS_LEVEL_YS = [270, 210, 150, 90]
FORS_PK_Y = 30
FORS_R = 11


def ForsNodeX(cx, level, index):
    span = 2 ** level
    first = cx + (index * span - 3.5) * FORS_LEAF_SPACING
    last = cx + (index * span + span - 1 - 3.5) * FORS_LEAF_SPACING
    return (first + last) / 2


def ForsTree(cx, revealed):
    on_path = {(level, revealed >> level) for level in range(4)}
    siblings = {(level, (revealed >> level) ^ 1) for level in range(3)}
    body = []
    for level in range(3):
        for index in range(8 >> level):
            color = LINE if (level, index) in on_path or (level, index) in siblings else FAINT
            body.append(Line(ForsNodeX(cx, level, index), FORS_LEVEL_YS[level] - FORS_R,
                             ForsNodeX(cx, level + 1, index // 2),
                             FORS_LEVEL_YS[level + 1] + FORS_R + 2, color, 1.2, arrow=True))
    for i in range(8):
        x = ForsNodeX(cx, 0, i)
        color = LINE if i == revealed else FAINT
        body.append(Line(x, FORS_SECRET_Y - 10, x, FORS_LEVEL_YS[0] + FORS_R + 2, color, 1.2,
                         arrow=True))
        if i == revealed:
            body.append(Box(x - 11, FORS_SECRET_Y - 10, 22, 20, SIGNED, LINE, 2))
        else:
            body.append(Box(x - 10, FORS_SECRET_Y - 9, 20, 18, "#ffffff", FAINT))
        body.append(Text(x, FORS_SECRET_Y + 30, str(i), size=11, fill=NODE_TEXT))
    for level, y in enumerate(FORS_LEVEL_YS):
        for index in range(8 >> level):
            if (level, index) in on_path:
                fill, stroke, width = COMPUTED, SIGNED, 2.2
            elif (level, index) in siblings:
                fill, stroke, width = PATH, LINE, 1.2
            else:
                fill, stroke, width = "#ffffff", FAINT, 1.2
            body.append(Circle(ForsNodeX(cx, level, index), y, FORS_R, fill, stroke, width))
    bits = format(revealed, "03b")
    body.append(Text(cx, FORS_SECRET_Y + 58, f"digest bits {' '.join(bits)}: secret {revealed}"))
    return body


def Fors():
    revealed = [5, 3, 6]
    pk_w, pk_h = 150, 30
    body = []
    for cx in FORS_TREES_X:
        body.append(Line(cx, FORS_LEVEL_YS[3] - FORS_R, 400 + (cx - 400) * 0.3,
                         FORS_PK_Y + pk_h / 2 + 2, LINE, 1.2, arrow=True))
    for cx, index in zip(FORS_TREES_X, revealed):
        body += ForsTree(cx, index)
    body.append(Box(400 - pk_w / 2, FORS_PK_Y - pk_h / 2, pk_w, pk_h, COMPUTED, SIGNED, 2.2, 5))
    body.append(Text(400, FORS_PK_Y + 5, "FORS public key", weight="bold"))
    legend_y = 430
    body += Legend(190, legend_y, [
        (SIGNED, LINE, "a revealed secret, from the signature"),
        (PATH, LINE, "the authentication path, from the signature"),
        (COMPUTED, SIGNED, "computed by the verifier"),
    ])
    return Svg(WIDTH, legend_y + 70, body)


# The same 16 bits of digest, signed with Lamport's pairs of secrets and with one FORS set. All of the
# set's secrets are drawn to scale, too small to make out, with a few of them magnified below.

SHARE_BITS = "1011001001100101"  # starts like the digest in the Lamport diagram
SHARE_BIT_XS = [400 + (i - (len(SHARE_BITS) - 1) / 2) * 41 for i in range(len(SHARE_BITS))]
GRID_COLUMNS = 512
GRID_ROWS = 2 ** len(SHARE_BITS) // GRID_COLUMNS
GRID_CELL = 1.25
ZOOM_COLUMNS = 15
ZOOM_ROWS = 5
ZOOM_CELL = 18


def ShareBits(y):
    return [Text(x, y, bit, size=15, weight="bold") for x, bit in zip(SHARE_BIT_XS, SHARE_BITS)]


def GridLines(x0, y0, columns, rows, cell, width):
    lines = [f"M{x0 + i * cell:g} {y0:g}v{rows * cell:g}" for i in range(columns + 1)]
    lines += [f"M{x0:g} {y0 + i * cell:g}h{columns * cell:g}" for i in range(rows + 1)]
    return f'  <path d="{"".join(lines)}" fill="none" stroke="{FAINT}" stroke-width="{width}"/>'


def ForsShare():
    grid_w, grid_h = GRID_COLUMNS * GRID_CELL, GRID_ROWS * GRID_CELL
    left = 400 - grid_w / 2
    count = len(SHARE_BITS)
    body = [Text(left, 26, "Lamport: a pair of secrets for each bit", size=15, anchor="start",
                 weight="bold")]
    body += ShareBits(56)
    for x, bit in zip(SHARE_BIT_XS, SHARE_BITS):
        for value in "01":
            y = 80 + 22 * int(value)
            revealed = value == bit
            body.append(Box(x - 13, y - 9, 26, 18, SIGNED if revealed else "#ffffff",
                            LINE if revealed else FAINT, 1.2, rx=2))
            body.append(Text(x, y + 4, value, size=11, fill=TEXT if revealed else NODE_TEXT))
    body.append(Text(400, 138, f"reveals {count} secrets out of {2 * count}"))
    body.append(Line(20, 158, WIDTH - 20, 158, FAINT, 1.2))

    body.append(Text(left, 188, f"FORS: one set of {2 ** count:,} secrets for all {count} bits", size=15,
                     anchor="start", weight="bold"))
    body += ShareBits(218)
    x1, x2, y = SHARE_BIT_XS[0] - 10, SHARE_BIT_XS[-1] + 10, 230
    body += [Line(x1, y, x2, y, LINE, 1.2), Line(x1, y, x1, y - 6, LINE, 1.2),
             Line(x2, y, x2, y - 6, LINE, 1.2)]
    number = int(SHARE_BITS, 2)
    grid_y = 266
    body.append(Text(400, 251, f"the number {number:,}"))
    body.append(GridLines(left, grid_y, GRID_COLUMNS, GRID_ROWS, GRID_CELL, 0.4))
    row, column = divmod(number, GRID_COLUMNS)

    zoom_w, zoom_h = ZOOM_COLUMNS * ZOOM_CELL, ZOOM_ROWS * ZOOM_CELL
    zoom_x, zoom_y = 400 - zoom_w / 2, grid_y + grid_h + 34
    source_x = left + (column - ZOOM_COLUMNS // 2) * GRID_CELL
    source_y = grid_y + (row - ZOOM_ROWS // 2) * GRID_CELL
    source_w, source_h = ZOOM_COLUMNS * GRID_CELL, ZOOM_ROWS * GRID_CELL
    body += [Line(source_x, source_y + source_h, zoom_x, zoom_y, LINE, 1),
             Line(source_x + source_w, source_y + source_h, zoom_x + zoom_w, zoom_y, LINE, 1),
             Box(source_x, source_y, source_w, source_h, "#ffffff", LINE, 1, rx=0),
             Box(left + column * GRID_CELL, grid_y + row * GRID_CELL, GRID_CELL, GRID_CELL, SIGNED,
                 SIGNED, 0.5, rx=0),
             Box(zoom_x, zoom_y, zoom_w, zoom_h, "#ffffff", LINE, 1.4, rx=0),
             GridLines(zoom_x, zoom_y, ZOOM_COLUMNS, ZOOM_ROWS, ZOOM_CELL, 1),
             Box(zoom_x + ZOOM_COLUMNS // 2 * ZOOM_CELL, zoom_y + ZOOM_ROWS // 2 * ZOOM_CELL, ZOOM_CELL,
                 ZOOM_CELL, SIGNED, LINE, 1.4, rx=1),
             Text(zoom_x + zoom_w + 16, zoom_y + zoom_h / 2 + 5, "magnified", anchor="start",
                  style="italic", fill=NODE_TEXT)]
    end_y = zoom_y + zoom_h
    body.append(Text(400, end_y + 26, f"reveals 1 secret out of {2 ** count:,}"))
    return Svg(WIDTH, int(end_y + 42), body)


# What a repeat gives away: the secrets revealed by two signatures with the same FORS key, and what a
# forger would need for another message.

REPEAT_SETS_X = [300, 490, 680]
REPEAT_SPACING = 21
REPEAT_FIRST = [5, 3, 6]
REPEAT_SECOND = [1, 7, 2]
REPEAT_NEEDED = [1, 3, 4]
REPEAT_FIRST_Y = 50
REPEAT_SECOND_Y = 92
REPEAT_NEEDED_Y = 164
REPEAT_RING_R = 15
ALREADY_REVEALED = "#fbe0bd"  # fainter than SIGNED: known from an earlier signature, not revealed here


def RepeatSecretX(s, i):
    return REPEAT_SETS_X[s] + (i - 3.5) * REPEAT_SPACING


def SecretRow(y, label, chosen, fill=SIGNED, ringed=None):
    """One row of the three sets of secrets. chosen holds the highlighted ones in each set. ringed, if
    given, holds one in each set that a forger needs: in red if it isn't highlighted."""
    body = [Text(20, y + 5, label, anchor="start")]
    for s in range(len(REPEAT_SETS_X)):
        for i in range(8):
            x = RepeatSecretX(s, i)
            known = i in chosen[s]
            body.append(Box(x - 9, y - 9, 18, 18, fill if known else "#ffffff",
                            LINE if known else FAINT, 1.2, rx=2))
            body.append(Text(x, y + 4, str(i), size=11, fill=TEXT if known else NODE_TEXT))
        if ringed:
            x = RepeatSecretX(s, ringed[s])
            known = ringed[s] in chosen[s]
            body.append(Circle(x, y, REPEAT_RING_R, "none", LINE if known else SIGNING, 2.4))
            body.append(Text(x, y + 32, "has it" if known else "missing", size=12, weight="bold",
                             fill=TEXT if known else SIGNING))
    return body


def ForsRepeat():
    known = [{a, b} for a, b in zip(REPEAT_FIRST, REPEAT_SECOND)]
    body = [Text(cx, 24, f"set {s + 1}", style="italic", fill=NODE_TEXT)
            for s, cx in enumerate(REPEAT_SETS_X)]
    body.append(Line(20, 122, WIDTH - 20, 122, FAINT, 1.2))
    # Drawn before the rows, so that the first signature's arrows pass behind the second's boxes.
    for y, revealed in [(REPEAT_FIRST_Y, REPEAT_FIRST), (REPEAT_SECOND_Y, REPEAT_SECOND)]:
        for s, i in enumerate(revealed):
            x = RepeatSecretX(s, i)
            top = REPEAT_RING_R + 1 if i == REPEAT_NEEDED[s] else 9
            body.append(Line(x, y + 9, x, REPEAT_NEEDED_Y - top - 1, LINE, 1.4, arrow=True, dotted=True))
    body += SecretRow(REPEAT_FIRST_Y, "first signature reveals", [{i} for i in REPEAT_FIRST])
    body += SecretRow(REPEAT_SECOND_Y, "second signature reveals", [{i} for i in REPEAT_SECOND])
    body += SecretRow(REPEAT_NEEDED_Y, "a forger's message needs", known, ALREADY_REVEALED,
                      REPEAT_NEEDED)
    return Svg(WIDTH, REPEAT_NEEDED_Y + 48, body)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    for name, svg in [("top-tree", TopTree()), ("tree-of-trees", TreeOfTrees()),
                      ("tree-of-trees-key", TreeOfTreesKey()), ("shared-tree", SharedTree()),
                      ("slh-tree-of-trees", TreeOfTreesWithFors()), ("slh-fors", Fors()),
                      ("slh-fors-share", ForsShare()), ("slh-fors-repeat", ForsRepeat())]:
        with open(f"{out_dir}/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
