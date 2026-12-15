"""Renders an SVG image as a PNG for a post's link preview, using Microsoft Edge in headless mode.

Sites that show a preview of a shared link, such as LinkedIn, don't accept SVG, and show images at
an aspect ratio of about 1.91 to 1. This centres the image on a white background of that shape.
Run with Python 3 from the repository root, for example:

    python imageSource/RenderPreviewImage.py siteData/static/image/posts/lamport-signature.svg siteData/static/image/posts/lamport-signature-preview.png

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
MARGIN = 40


def Main():
    svg_path, png_path = (path.abspath(argument) for argument in sys.argv[1:3])
    page = (f'<html><body style="margin:0; width:{WIDTH}px; height:{HEIGHT}px; display:flex; '
            f'align-items:center; justify-content:center; background:#ffffff">'
            f'<img src="{Path(svg_path).as_uri()}" style="max-width:{WIDTH - 2 * MARGIN}px; '
            f'max-height:{HEIGHT - 2 * MARGIN}px; width:100%; height:auto; object-fit:contain"/>'
            f'</body></html>')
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
