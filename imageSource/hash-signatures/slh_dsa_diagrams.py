"""Generates top-tree.svg, tree-of-trees.svg, tree-of-trees-key.svg and shared-tree.svg, for "A Tree
of Trees: Signing Without State", and slh-hypertree.svg, slh-digest.svg and slh-fors.svg, for the draft "SLH-DSA:
Signatures Without State", in the style of the Merkle tree diagrams.

Run with Python 3 from the repository root, writing over the published images:

    python imageSource/hash-signatures/slh_dsa_diagrams.py siteData/static/image/posts

The post's alternative text for each image describes it, so update that with any change here.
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


def Line(x1, y1, x2, y2, color=LINE, width=1.4, arrow=False, dashed=False):
    extra = ' marker-end="url(#arrow)"' if arrow else ""
    if dashed:
        extra += ' stroke-dasharray="5 4"'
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


# The tree of trees: three layers of trees with four leaves each, a small stand-in for SLH-DSA's
# eight layers of trees with 256 leaves each.

MINI_LEAF_SPACING = 26
MINI_LEVEL_GAP = 28
MINI_R = 6
TREE_XS = [220, 370, 520, 670]
TOP_X = sum(TREE_XS) / len(TREE_XS)
LAYER_YS = [40, 170, 300]
FORS_Y = 420


def MiniLeafX(cx, i):
    return cx + (i - 1.5) * MINI_LEAF_SPACING


def MiniLeafY(top_y):
    return top_y + 2 * MINI_LEVEL_GAP


def MiniTree(cx, top_y, computed, chosen_leaf=None, fill=COMPUTED):
    """A tree of four one-time keys, drawn solid if it is computed, and faint if not, with the
    one-time key that signs highlighted."""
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
    for i, x in enumerate(level_xs[0]):
        if i == chosen_leaf:
            body.append(Box(x - 8, leaf_y - 8, 16, 16, SIGNED, LINE, 1.6, rx=2))
        else:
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


def TreeLinks():
    """Dashed lines: each one-time key in a tree signs the root of a tree in the layer below."""
    body = []
    for layer, tree_x in [(0, TOP_X), (1, TREE_XS[CHOSEN[0]])]:
        for i in range(4):
            on_path = i == CHOSEN[layer]
            body.append(Line(MiniLeafX(tree_x, i), MiniLeafY(LAYER_YS[layer]) + 8, TREE_XS[i],
                             LAYER_YS[layer + 1] - MINI_R - 2, LINE if on_path else FAINT,
                             1.4 if on_path else 1.2, dashed=True))
    return body


def TreeLayers(top_fill=COMPUTED, root_fill=PUBLIC, signing_arrows=False):
    """The three layers of trees and the links between them, without what the bottom layer signs. The
    links are plain lines from highlighted keys, or signing arrows, which need SIGNING_MARKERS."""
    chosen = CHOSEN
    marked = [None] * 3 if signing_arrows else chosen
    if signing_arrows:
        body = SigningArrows(TOP_X, 0) + SigningArrows(TREE_XS[chosen[0]], 1)
    else:
        body = TreeLinks()
    body += MiniTree(TOP_X, LAYER_YS[0], True, marked[0], top_fill)
    for i, x in enumerate(TREE_XS):
        body += MiniTree(x, LAYER_YS[1], i == chosen[0], marked[1] if i == chosen[0] else None)
    for i, x in enumerate(TREE_XS):
        body += MiniTree(x, LAYER_YS[2], i == chosen[1], marked[2] if i == chosen[1] else None)

    body += PublicRoot(root_fill)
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


def TreeOfTrees():
    """The first signature: the top tree is already built, and one tree in each layer below is built
    to sign. The bottom layer's key signs the message's digest."""
    frame_w = 330
    frame_y = LAYER_YS[0] - 22
    body = SIGNING_MARKERS + [
        Box(TOP_X - frame_w / 2, frame_y, frame_w, MiniLeafY(LAYER_YS[0]) + 18 - frame_y,
            "#ffffff", FRAME, 2, rx=12)]
    body += TreeLayers(top_fill=BUILT_EARLIER, root_fill=PUBLIC_ROOT, signing_arrows=True)
    body.append(Text(TOP_X + frame_w / 2 + 14, LAYER_YS[0] + MINI_LEVEL_GAP + 5, "already built",
                     anchor="start", weight="bold", fill=FRAME))
    x = MiniLeafX(TREE_XS[CHOSEN[1]], CHOSEN[2])
    digest_y = 420
    w, h = 170, 28
    body += SigningArrow(x, MiniLeafY(LAYER_YS[2]), x, digest_y - h / 2)
    body.append(Box(x - w / 2, digest_y - h / 2, w, h, "#ffffff", LINE, 1.4))
    body.append(Text(x, digest_y + 5, "the message digest"))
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


def Hypertree():
    """The bottom layer's keys sign few-time keys, as in SLH-DSA."""
    body = TreeLayers()
    bottom_x = TREE_XS[CHOSEN[1]]
    bottom_leaf_y = MiniLeafY(LAYER_YS[2]) + 8
    for i in range(4):
        on_path = i == CHOSEN[2]
        x = MiniLeafX(bottom_x, i)
        fors_x = bottom_x + (i - 1.5) * 44
        body.append(Line(x, bottom_leaf_y, fors_x, FORS_Y - 10, LINE if on_path else FAINT,
                         1.4 if on_path else 1.2, dashed=True))
        if on_path:
            body.append(Box(fors_x - 17, FORS_Y - 10, 34, 20, SIGNED, LINE, 1.6))
        else:
            body.append(Box(fors_x - 15, FORS_Y - 9, 30, 18, "#ffffff", FAINT))
        body.append(Text(fors_x, FORS_Y + 4, "FORS", size=10,
                         fill=TEXT if on_path else FAINT))
    body.append(Text(20, FORS_Y + 5, "few-time keys", anchor="start", style="italic",
                     fill=NODE_TEXT))

    legend_y = 480
    body += Legend(190, legend_y, [
        (COMPUTED, LINE, "a tree computed for this signature"),
        ("#ffffff", FAINT, "a tree this signature doesn't need"),
        (SIGNED, LINE, "the keys that sign, chosen by the message's digest"),
    ])
    body.append(Line(190, legend_y + 78, 212, legend_y + 78, LINE, 1.4, dashed=True))
    body.append(Text(224, legend_y + 82, "a one-time key signs the root of a tree below it, "
                     "or a few-time key", anchor="start"))
    return Svg(WIDTH, legend_y + 104, body)


# How the digest is split up, for SLH-DSA-SHAKE-256s.

def Digest():
    body = []
    x0, y, h = 40, 70, 44
    fors_w, layer_w = 312, 52
    body.append(Box(x0, y, fors_w, h, COMPUTED, LINE, 1.4, rx=0))
    body.append(Text(x0 + fors_w / 2, y + 19, "22 FORS indices", weight="bold"))
    body.append(Text(x0 + fors_w / 2, y + 36, "of 14 bits each: 308 bits", size=12,
                     fill=NODE_TEXT))
    for i in range(8):
        layer = 7 - i
        x = x0 + fors_w + i * layer_w
        body.append(Box(x, y, layer_w, h, "#ffffff", LINE, 1.4, rx=0))
        body.append(Text(x + layer_w / 2, y + 19, str(layer), weight="bold"))
        body.append(Text(x + layer_w / 2, y + 36, "8 bits", size=11, fill=NODE_TEXT))
    layers_x = x0 + fors_w
    layers_end = layers_x + 8 * layer_w
    body.append(Text(x0 + fors_w / 2, y - 14, "which few-time secrets to reveal"))
    body.append(Line(layers_x + 2, y - 10, layers_end - 2, y - 10, LINE, 1.2))
    body.append(Line(layers_x + 2, y - 10, layers_x + 2, y - 4, LINE, 1.2))
    body.append(Line(layers_end - 2, y - 10, layers_end - 2, y - 4, LINE, 1.2))
    body.append(Text((layers_x + layers_end) / 2, y - 18, "which leaf in each layer, "
                     "from the top (7) to the bottom (0)"))
    body.append(Text(layers_x + 4 * layer_w, y + h + 24, "the path through the tree of trees: "
                     "64 bits", size=12, style="italic", fill=NODE_TEXT))
    return Svg(WIDTH, y + h + 40, body)


# A few-time signature: three trees of eight secrets, a small stand-in for SLH-DSA-SHAKE-256s's
# 22 trees of 16,384.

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
    body = []
    pk_w, pk_h = 150, 30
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


if __name__ == "__main__":
    out_dir = sys.argv[1]
    for name, svg in [("top-tree", TopTree()), ("tree-of-trees", TreeOfTrees()),
                      ("tree-of-trees-key", TreeOfTreesKey()), ("shared-tree", SharedTree()),
                      ("slh-hypertree", Hypertree()), ("slh-digest", Digest()), ("slh-fors", Fors())]:
        with open(f"{out_dir}/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)
