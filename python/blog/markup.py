"""Converts post bodies, written in Markdown, to HTML."""

import re

import markdown

# Posts refer to an image in static/image/posts by its file name between double percent signs.
_IMAGE_REFERENCE = re.compile(r'%%(.*?)%%', re.DOTALL)


def _ExpandImageReferences(text, url_prefix):
    def Replace(match):
        return '![(inline image)]({}/static/image/posts/{})'.format(url_prefix, match.group(1))
    return _IMAGE_REFERENCE.sub(Replace, text)


def MarkupBody(text, url_prefix=''):
    """HTML for a post body. url_prefix goes before image URLs, for use outside the site."""
    return markdown.markdown(
        _ExpandImageReferences(text, url_prefix),
        extensions=['codehilite', 'fenced_code', 'toc'],
        # Posts use '#' for their top level of heading, which goes under the page's h1 title.
        extension_configs={'toc': {'baselevel': 2}},
    )
