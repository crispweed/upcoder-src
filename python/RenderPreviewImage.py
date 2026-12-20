r"""Renders an SVG image as a PNG for a post's link preview, using Microsoft Edge in headless mode.

Sites that show a preview of a shared link, such as LinkedIn, don't accept SVG, and show images at
an aspect ratio of about 1.91 to 1. This trims the image's own blank borders, so that its text is as
large as possible, and centres it on a white background of that shape.
Run from the repository root, for example:

    .venv\Scripts\python.exe python/RenderPreviewImage.py siteData/static/image/posts/lamport-signature.svg siteData/static/image/posts/lamport-signature-preview.png

Then name the PNG in the post's preview_image.txt.
"""

import os
import subprocess
import sys
import tempfile
from os import path
from pathlib import Path

EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
WIDTH = 1200
HEIGHT = 628
MARGIN = 24

# A background rectangle filling the whole image would count as content, so it goes first.
TRIM_SCRIPT = """
const svg = document.querySelector('svg');
const view = svg.viewBox.baseVal;
for (const rect of svg.querySelectorAll(':scope > rect')) {
    const box = rect.getBBox();
    if (box.width >= view.width && box.height >= view.height) rect.remove();
}
const content = svg.getBBox();
svg.setAttribute('viewBox', [content.x, content.y, content.width, content.height].join(' '));
"""


def Main():
    svg_path, png_path = (path.abspath(argument) for argument in sys.argv[1:3])
    with open(svg_path, encoding='utf-8') as f:
        svg = f.read()
    # The SVG is inline, so that the script can measure it. Its viewBox is scaled to fit, and centred.
    page = ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'body { margin: 0; background: #ffffff; } '
            f'body > svg {{ display: block; margin: {MARGIN}px; overflow: visible; '
            f'width: {WIDTH - 2 * MARGIN}px; height: {HEIGHT - 2 * MARGIN}px; }}'
            f'</style></head><body>{svg}<script>{TRIM_SCRIPT}</script></body></html>')
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = path.join(temp_dir, 'page.html')
        with open(page_path, 'w', encoding='utf-8') as f:
            f.write(page)
        subprocess.run([EDGE, '--headless', '--disable-gpu', '--hide-scrollbars',
                        f'--window-size={WIDTH},{HEIGHT}', f'--screenshot={png_path}',
                        Path(page_path).as_uri()], check=True, capture_output=True)
    assert os.path.isfile(png_path), 'Edge wrote no screenshot'
    print('Wrote ' + png_path)


if __name__ == '__main__':
    Main()
