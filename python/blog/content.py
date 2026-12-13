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

    @property
    def slug(self):
        return Slugify(self.title)

    @property
    def url(self):
        return '/{}/{}'.format(self.id, self.slug)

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
            if not path.exists(path.join(post_dir, 'before_break.txt')):
                print('Skipping unpublished post without before_break.txt: ' + entry)
                continue
        if published:
            created = datetime.datetime.strptime(published_date.strip()[:19], _PUBLISHED_DATE_FORMAT)
        else:
            created = datetime.datetime.now().replace(microsecond=0)
        posts.append(Post(
            id=post_id,
            title=title,
            tagline=_ReadOptionalText(path.join(post_dir, 'tagline.txt')),
            before_break=_ReadText(path.join(post_dir, 'before_break.txt')),
            after_break=_ReadText(path.join(post_dir, 'after_break.txt')),
            comments=_ReadOptionalText(path.join(post_dir, 'comments.xml')),
            created=created,
            published=published,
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
