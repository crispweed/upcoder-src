"""Renders an SVG image as a PNG for a post's link preview, using a headless browser.

The browser is Microsoft Edge, Chromium or Google Chrome, which all take the same options.

Sites that show a preview of a shared link, such as LinkedIn, don't accept SVG, and show images at
an aspect ratio of about 1.91 to 1. This trims the image's own blank borders, so that its text is as
large as possible, and centres it on a white background of that shape.
"""

import hashlib
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from os import path
from pathlib import Path

# Edge isn't on the path on Windows. The others are the commands their Linux packages install.
_BROWSERS = (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
             'chromium', 'google-chrome', 'microsoft-edge')
_TIMEOUT_SECONDS = 60
_WIDTH = 1200
_HEIGHT = 628
_MARGIN = 24

# A background rectangle filling the whole image would count as content, so it goes first.
_TRIM_SCRIPT = """
const svg = document.querySelector('svg');
const view = svg.viewBox.baseVal;
for (const rect of svg.querySelectorAll(':scope > rect')) {
    const box = rect.getBBox();
    if (box.width >= view.width && box.height >= view.height) rect.remove();
}
const content = svg.getBBox();
svg.setAttribute('viewBox', [content.x, content.y, content.width, content.height].join(' '));
"""

_PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
# The length, type, data and checksum of the header chunk, which always comes first.
_PNG_HEADER_CHUNK_SIZE = 4 + 4 + 13 + 4
_HASH_KEYWORD = b'Source-SHA256'


def _Page(svg):
    # The SVG is inline, so that the script can measure it. Its viewBox is scaled to fit, and centred.
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
            'body { margin: 0; background: #ffffff; } '
            f'body > svg {{ display: block; margin: {_MARGIN}px; overflow: visible; '
            f'width: {_WIDTH - 2 * _MARGIN}px; height: {_HEIGHT - 2 * _MARGIN}px; }}'
            f'</style></head><body>{svg}<script>{_TRIM_SCRIPT}</script></body></html>')


def _HashChunk(page):
    """A PNG text chunk recording what the image was rendered from."""
    typed_data = b'tEXt' + _HASH_KEYWORD + b'\0' + hashlib.sha256(page.encode()).hexdigest().encode()
    return (struct.pack('>I', len(typed_data) - 4) + typed_data
            + struct.pack('>I', zlib.crc32(typed_data)))


def _FindBrowser():
    for browser in _BROWSERS:
        found = shutil.which(browser)
        if found is not None:
            return found
    raise SystemExit('Rendering a preview image needs one of these browsers: ' + ', '.join(_BROWSERS))


def _Render(page):
    """The bytes of a PNG screenshot of the page."""
    browser = _FindBrowser()
    with tempfile.TemporaryDirectory() as temp_dir:
        page_path = path.join(temp_dir, 'page.html')
        png_path = path.join(temp_dir, 'page.png')
        with open(page_path, 'w', encoding='utf-8') as f:
            f.write(page)
        subprocess.run([browser, '--headless', '--disable-gpu', '--hide-scrollbars',
                        f'--window-size={_WIDTH},{_HEIGHT}', f'--screenshot={png_path}',
                        Path(page_path).as_uri()],
                       check=True, capture_output=True, timeout=_TIMEOUT_SECONDS)
        assert path.isfile(png_path), 'the browser wrote no screenshot'
        with open(png_path, 'rb') as f:
            return f.read()


def UpdatePreviewImage(svg_path, png_path):
    """Renders the SVG to the PNG, unless the PNG there was already rendered from the same source.

    A browser may write different bytes for the same picture on another machine or after an update, so
    rendering every time would show changes in the published site where there are none."""
    with open(svg_path, encoding='utf-8') as f:
        page = _Page(f.read())
    hash_chunk = _HashChunk(page)
    chunk_start = len(_PNG_SIGNATURE) + _PNG_HEADER_CHUNK_SIZE
    if path.isfile(png_path):
        with open(png_path, 'rb') as f:
            existing = f.read(chunk_start + len(hash_chunk))
        if existing[chunk_start:] == hash_chunk:
            return
    png = _Render(page)
    assert png.startswith(_PNG_SIGNATURE), 'the browser wrote something other than a PNG'
    os.makedirs(path.dirname(png_path), exist_ok=True)
    with open(png_path, 'wb') as f:
        f.write(png[:chunk_start] + hash_chunk + png[chunk_start:])
    print('Rendered ' + png_path)
