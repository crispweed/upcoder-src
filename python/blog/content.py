"""Loads posts and series from the site's content directory (siteData)."""

import datetime
import os
import re
import unicodedata
from dataclasses import dataclass
from os import path

# Characters that can't appear in a directory name, encoded in post directory names.
_TITLE_ESCAPES = (
    ('__questionmark__', '?'),
    ('__forwardslash__', '/'),
    ('__colon__', ':'),
)

_PUBLISHED_DATE_FORMAT = '%Y-%m-%d_%H.%M.%S'

# A post's body is either one Markdown file, served beside the page with its detached signature if
# it has one, or the older pair of files split at the front page's break.
_SOURCE_FILE = 'post.md'
_SIGNATURE_FILE = 'post.md.sig'
_BEFORE_BREAK_FILE = 'before_break.txt'
_AFTER_BREAK_FILE = 'after_break.txt'

_PREVIEW_IMAGE_FILE = 'preview_image.txt'
_PREVIEW_IMAGE_TYPES = ('.png', '.jpg', '.jpeg')
# Added to an SVG's name, in place of its extension, for the PNG rendered from it.
_RENDERED_PREVIEW_SUFFIX = '-preview.png'

# A line of its own in post.md, where the front page cuts the post off. As an HTML comment, it
# shows nothing if it ever reaches a Markdown renderer.
_BREAK_MARKER = '<!-- more -->'

# The header of a signed text, which says inside the signed bytes what the text is. README.md
# describes it. The value is what a field must match in a post, besides the subject, which must be
# the post's title.
_SIGNED_TEXT_PREFIX = 'signed-text '
_SIGNED_TEXT_LINE = 'signed-text v1'
_SIGNED_TEXT_FIELDS = (
    ('Type', r'post'),
    ('From', r'\S.*'),
    ('To', r'public'),
    ('Date', r'\d{4}-\d{2}-\d{2}'),
    ('Subject', r'\S.*'),
)


def Slugify(text):
    """URL slug for a title, as Django's slugify made them, since published URLs depend on it."""
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)


@dataclass
class Post:
    id: int
    title: str
    tagline: str | None
    before_break: str
    after_break: str
    # Archived comment markup, included in the page as is. None where the post has no comments.
    comments: str | None
    # Naive local time (Europe/Paris).
    created: datetime.datetime
    published: bool
    # Files served beside the page, exactly as they are. None where the post has no such file.
    source_path: str | None
    signature_path: str | None
    # File name in static/image/posts of the image shown when a link to the post is shared. None
    # where the post has none.
    preview_image: str | None
    # The SVG to render that image from. None where the image is a file of its own.
    preview_image_svg_path: str | None

    @property
    def slug(self):
        return Slugify(self.title)

    @property
    def url(self):
        return '/{}/{}'.format(self.id, self.slug)

    @property
    def source_url(self):
        return '{}/{}'.format(self.url, _SOURCE_FILE)

    @property
    def signature_url(self):
        return '{}/{}'.format(self.url, _SIGNATURE_FILE)

    @property
    def body(self):
        return self.before_break + self.after_break


@dataclass
class Series:
    id: int
    title: str
    # Only posts that are being generated.
    post_ids: list[int]

    @property
    def url(self):
        return '/series/{}/{}'.format(self.id, Slugify(self.title))


def _SplitNumberedName(name):
    number, separator, rest = name.partition('.')
    assert separator, 'expected <number>.<name>: ' + name
    return int(number), rest


def _ReadText(file_path):
    # Plain utf-8, rather than utf-8-sig, keeps any BOM, which published output depends on. Line
    # endings are normalised, so that output doesn't depend on how the files were checked out.
    with open(file_path, encoding='utf-8') as f:
        return f.read()


def _ReadOptionalText(file_path):
    if path.exists(file_path):
        return _ReadText(file_path)
    return None


def _HasSignedTextHeader(text):
    return text.startswith(_SIGNED_TEXT_PREFIX)


def _RemoveSignedTextHeader(text, title, post_dir):
    """The body after the header, which must be well formed. A mistake in it would otherwise only
    come to light once it had been signed."""
    where = ' in ' + path.join(post_dir, _SOURCE_FILE)
    header, separator, body = text.partition('\n\n')
    assert separator, 'no blank line after the signed-text header' + where
    lines = header.split('\n')
    assert lines[0] == _SIGNED_TEXT_LINE, 'expected "{}"{}'.format(_SIGNED_TEXT_LINE, where)
    names = [name for name, _ in _SIGNED_TEXT_FIELDS]
    assert [line.partition(': ')[0] for line in lines[1:]] == names, \
        'expected the header fields {}, in that order{}'.format(', '.join(names), where)
    for line, (name, pattern) in zip(lines[1:], _SIGNED_TEXT_FIELDS):
        value = line.partition(': ')[2]
        assert re.fullmatch(pattern, value), 'unexpected {} "{}"{}'.format(name, value, where)
        if name == 'Subject':
            assert value == title, 'Subject "{}" is not the title "{}"{}'.format(value, title, where)
    return body


def _SplitAtBreak(text, post_dir):
    lines = text.splitlines(keepends=True)
    breaks = [i for i, line in enumerate(lines) if line.rstrip() == _BREAK_MARKER]
    assert len(breaks) == 1, 'expected one {} line in {}'.format(_BREAK_MARKER,
                                                                 path.join(post_dir, _SOURCE_FILE))
    return ''.join(lines[:breaks[0]]), ''.join(lines[breaks[0] + 1:])


def _HasBody(post_dir):
    return (path.exists(path.join(post_dir, _SOURCE_FILE))
            or path.exists(path.join(post_dir, _BEFORE_BREAK_FILE)))


def _LoadPreviewImage(site_data_dir, post_dir):
    """The preview image's file name, and the path of the SVG to render it from, each None where there
    is none."""
    name = _ReadOptionalText(path.join(post_dir, _PREVIEW_IMAGE_FILE))
    if name is None:
        return None, None
    name = name.strip()
    images_dir = path.join(site_data_dir, 'static', 'image', 'posts')
    image_path = path.join(images_dir, name)
    assert path.isfile(image_path), 'no preview image at ' + image_path
    stem, extension = path.splitext(name)
    if extension.lower() == '.svg':
        rendered_name = stem + _RENDERED_PREVIEW_SUFFIX
        # Copying the static files would write over the rendered image.
        assert not path.exists(path.join(images_dir, rendered_name)), \
            '{} is rendered from {}, but is also in {}'.format(rendered_name, name, images_dir)
        return rendered_name, image_path
    assert extension.lower() in _PREVIEW_IMAGE_TYPES, \
        'preview image not SVG, PNG or JPEG: ' + image_path
    return name, None


def LoadPosts(site_data_dir, include_unpublished):
    """Posts in order of creation. Unpublished posts are dated now."""
    posts = []
    posts_dir = path.join(site_data_dir, 'posts')
    for entry in os.listdir(posts_dir):
        post_dir = path.join(posts_dir, entry)
        if not path.isdir(post_dir):
            continue
        post_id, title = _SplitNumberedName(entry)
        for encoded, character in _TITLE_ESCAPES:
            title = title.replace(encoded, character)
        published_date = _ReadOptionalText(path.join(post_dir, 'published_date.txt'))
        published = published_date is not None
        if not published:
            if not include_unpublished:
                continue
            if not _HasBody(post_dir):
                print('Skipping unpublished post without {} or {}: {}'.format(
                    _SOURCE_FILE, _BEFORE_BREAK_FILE, entry))
                continue
        if published:
            created = datetime.datetime.strptime(published_date.strip()[:19], _PUBLISHED_DATE_FORMAT)
        else:
            created = datetime.datetime.now().replace(microsecond=0)
        source_path = path.join(post_dir, _SOURCE_FILE)
        signature_path = path.join(post_dir, _SIGNATURE_FILE)
        if path.exists(source_path):
            assert not path.exists(path.join(post_dir, _BEFORE_BREAK_FILE)), \
                'both {} and {} in {}'.format(_SOURCE_FILE, _BEFORE_BREAK_FILE, post_dir)
            text = _ReadText(source_path)
            if _HasSignedTextHeader(text):
                text = _RemoveSignedTextHeader(text, title, post_dir)
            else:
                assert not path.exists(signature_path), \
                    '{} for a {} with no signed-text header in {}'.format(
                        _SIGNATURE_FILE, _SOURCE_FILE, post_dir)
            before_break, after_break = _SplitAtBreak(text, post_dir)
        else:
            assert not path.exists(signature_path), \
                '{} without {} in {}'.format(_SIGNATURE_FILE, _SOURCE_FILE, post_dir)
            source_path = None
            before_break = _ReadText(path.join(post_dir, _BEFORE_BREAK_FILE))
            after_break = _ReadText(path.join(post_dir, _AFTER_BREAK_FILE))
        preview_image, preview_image_svg_path = _LoadPreviewImage(site_data_dir, post_dir)
        posts.append(Post(
            id=post_id,
            title=title,
            tagline=_ReadOptionalText(path.join(post_dir, 'tagline.txt')),
            before_break=before_break,
            after_break=after_break,
            comments=_ReadOptionalText(path.join(post_dir, 'comments.xml')),
            created=created,
            published=published,
            source_path=source_path,
            signature_path=signature_path if path.exists(signature_path) else None,
            preview_image=preview_image,
            preview_image_svg_path=preview_image_svg_path,
        ))
    posts.sort(key=lambda post: post.created)
    return posts


def LoadSeries(site_data_dir, posts):
    """Series, most recent first, each listing only those of its posts that are in posts."""
    post_ids = {post.id for post in posts}
    series_list = []
    series_dir = path.join(site_data_dir, 'series')
    for entry in os.listdir(series_dir):
        if not entry.endswith('.txt'):
            continue
        series_id, title = _SplitNumberedName(entry[:-len('.txt')])
        with open(path.join(series_dir, entry), encoding='utf-8') as f:
            ids = [int(line) for line in f if line.strip()]
        series_list.append(Series(series_id, title, [i for i in ids if i in post_ids]))
    series_list.sort(key=lambda series: series.id, reverse=True)
    return series_list


def LoadBlogRoll(site_data_dir):
    """(name, address) pairs, the address without its scheme."""
    blog_roll = []
    with open(path.join(site_data_dir, 'blog_roll.txt'), encoding='utf-8') as f:
        for line in f:
            if line.strip():
                name, address = line.strip().split(':', 1)
                blog_roll.append((name, address))
    return blog_roll
