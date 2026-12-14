"""Generates the preview, serves it locally, and regenerates it when the content changes.

Serves at http://localhost:8006/ by default. Every response tells the browser not to cache it, so
that a plain refresh after a regeneration also shows changed images and other files a page loads.
Changes to the generator's own code need a restart.
"""

import argparse
import functools
import os
import threading
import time
import traceback
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from GenerateSite import PREVIEW_OUTPUT_DIR, SITE_DATA_DIR, Generate

POLL_SECONDS = 1


class NoCacheHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, format, *args):
        # Request logging would bury the regeneration messages.
        pass


def ContentSnapshot():
    """What identifies the current state of the content: each file with its time and size."""
    snapshot = set()
    for dir_path, _, file_names in os.walk(SITE_DATA_DIR):
        for file_name in file_names:
            file_path = os.path.join(dir_path, file_name)
            try:
                status = os.stat(file_path)
            except FileNotFoundError:
                continue
            snapshot.add((file_path, status.st_mtime_ns, status.st_size))
    return snapshot


def GeneratePreview():
    try:
        Generate(PREVIEW_OUTPUT_DIR, include_unpublished=True)
        print(f'{time.strftime("%H:%M:%S")} Generated the preview')
    except Exception:
        # Keep serving the last good preview, and try again on the next change.
        traceback.print_exc()


def WatchContent(snapshot):
    while True:
        time.sleep(POLL_SECONDS)
        current = ContentSnapshot()
        if current != snapshot:
            snapshot = current
            GeneratePreview()


def Main():
    parser = argparse.ArgumentParser(
        description='Generate the preview, serve it locally, and regenerate it on changes.')
    parser.add_argument('--port', type=int, default=8006)
    args = parser.parse_args()

    snapshot = ContentSnapshot()
    GeneratePreview()
    threading.Thread(target=WatchContent, args=(snapshot,), daemon=True).start()

    handler = functools.partial(NoCacheHandler, directory=PREVIEW_OUTPUT_DIR)
    with ThreadingHTTPServer(('localhost', args.port), handler) as server:
        print(f'Serving the preview at http://localhost:{args.port}/ (Ctrl+C to stop)')
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    Main()
