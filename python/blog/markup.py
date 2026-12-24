"""Converts post bodies, written in Markdown, to HTML."""

import html
import re

import markdown

# Posts refer to an image in static/image/posts by its file name between double percent signs,
# optionally followed by '|' and a description of the image, as its alternative text. The
# description may run over several lines, as wrapped prose does.
_IMAGE_REFERENCE = re.compile(r'%%(.*?)%%', re.DOTALL)
_DEFAULT_ALT_TEXT = '(inline image)'


def _ExpandImageReferences(text, url_prefix):
    def Replace(match):
        file_name, separator, alt_text = match.group(1).partition('|')
        alt_text = ' '.join(alt_text.split()) if separator else _DEFAULT_ALT_TEXT
        assert alt_text, 'empty image description: ' + match.group(0)
        # Brackets would end Markdown's image syntax early.
        assert '[' not in alt_text and ']' not in alt_text, \
            'brackets in image description: ' + match.group(0)
        return '![{}]({}/static/image/posts/{})'.format(alt_text, url_prefix, file_name.strip())
    return _IMAGE_REFERENCE.sub(Replace, text)


def MarkupBody(text, url_prefix=''):
    """HTML for a post body. url_prefix goes before image URLs, for use outside the site."""
    return markdown.markdown(
        _ExpandImageReferences(text, url_prefix),
        # Admonitions are boxed notes set apart from the main text, such as a note on a series.
        extensions=['admonition', 'codehilite', 'fenced_code', 'footnotes', 'toc'],
        extension_configs={
            # In brackets, as in older posts' hand-written footnotes.
            'footnotes': {'SUPERSCRIPT_TEXT': '[{}]'},
            # Posts use '#' for their top level of heading, which goes under the page's h1 title.
            'toc': {'baselevel': 2},
        },
    )


_PARAGRAPH = re.compile(r'<p>(.*?)</p>', re.DOTALL)
_TAG = re.compile(r'<[^>]*>')
# Link previews show only two or three lines of a description.
_SUMMARY_LENGTH = 300


def PlainTextSummary(text):
    """The first paragraph of a post body, as plain text, for link previews."""
    match = _PARAGRAPH.search(MarkupBody(text))
    if match is None:
        return ''
    summary = ' '.join(html.unescape(_TAG.sub('', match.group(1))).split())
    if len(summary) > _SUMMARY_LENGTH:
        summary = summary[:_SUMMARY_LENGTH].rsplit(' ', 1)[0] + '…'
    return summary
