"""The site's RSS 2.0 feed, in the form Django's syndication framework produced it."""

import email.utils
import html
import io
import zoneinfo
from xml.sax.saxutils import XMLGenerator

from blog.markup import MarkupBody

SITE_URL = 'https://upcoder.com'
FEED_URL = SITE_URL + '/feed'
_ITEM_COUNT = 5
# Post dates are local times here.
_TIME_ZONE = zoneinfo.ZoneInfo('Europe/Paris')


def _Rfc2822(naive_local_time):
    return email.utils.format_datetime(naive_local_time.replace(tzinfo=_TIME_ZONE))


def _AddElement(generator, name, text):
    generator.startElement(name, {})
    generator.characters(text)
    generator.endElement(name)


def _AddPreviewImage(generator, image_name):
    """Media RSS elements, for feed readers that show an image beside a post in their lists. Which of
    the two a reader looks for varies."""
    url = '{}/static/image/posts/{}'.format(SITE_URL, image_name)
    # Loading the posts checks that a preview image is one or the other.
    image_type = 'image/png' if image_name.lower().endswith('.png') else 'image/jpeg'
    generator.startElement('media:content', {'url': url, 'medium': 'image', 'type': image_type})
    generator.endElement('media:content')
    generator.startElement('media:thumbnail', {'url': url})
    generator.endElement('media:thumbnail')


def _FeedPosts(posts):
    """The most recent posts, leaving out the About the Author page."""
    return [post for post in reversed(posts) if post.id != 0][:_ITEM_COUNT]


def FeedPreviewHtml(posts):
    """A page showing the unpublished posts, then those in the published feed, with no style sheet,
    roughly as a feed reader does. Images come from the preview rather than the live site, which
    lacks those of unpublished posts."""
    unpublished = [post for post in reversed(posts) if not post.published]
    published = [post for post in posts if post.published]
    parts = ['<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
             '<title>Feed preview</title>\n</head>\n<body>\n']
    for post in unpublished + _FeedPosts(published):
        parts.append('<h1>{}</h1>\n{}\n<hr>\n'.format(
            html.escape(post.title), MarkupBody(post.body, styled=False)))
    parts.append('</body>\n</html>\n')
    return ''.join(parts)


def FeedXml(posts):
    """The feed's bytes."""
    items = _FeedPosts(posts)
    out = io.BytesIO()
    generator = XMLGenerator(out, 'utf-8', short_empty_elements=False)
    generator.startDocument()
    generator.startElement('rss', {'version': '2.0', 'xmlns:atom': 'http://www.w3.org/2005/Atom',
                                   'xmlns:media': 'http://search.yahoo.com/mrss/'})
    generator.startElement('channel', {})
    _AddElement(generator, 'title', 'Upcoder')
    _AddElement(generator, 'link', FEED_URL)
    _AddElement(generator, 'description', 'Upcoder blog posts')
    generator.startElement('atom:link', {'rel': 'self', 'href': FEED_URL})
    generator.endElement('atom:link')
    _AddElement(generator, 'language', 'en-us')
    if items:
        _AddElement(generator, 'lastBuildDate', _Rfc2822(max(post.created for post in items)))
    for post in items:
        link = SITE_URL + post.url
        generator.startElement('item', {})
        _AddElement(generator, 'title', post.title)
        _AddElement(generator, 'link', link)
        _AddElement(generator, 'description', MarkupBody(post.body, SITE_URL, styled=False))
        _AddElement(generator, 'pubDate', _Rfc2822(post.created))
        _AddElement(generator, 'guid', link)
        if post.preview_image is not None:
            _AddPreviewImage(generator, post.preview_image)
        generator.endElement('item')
    generator.endElement('channel')
    generator.endElement('rss')
    generator.endDocument()
    return out.getvalue()
