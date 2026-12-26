"""Generates the static blog site from siteData.

By default this writes the published site into the upcoder repository's clone, beside this one.
With --preview it also includes unpublished posts, and writes to preview/ in this repository, for
serving locally.
"""

import argparse
import os
import shutil
from os import path

import jinja2
from markupsafe import Markup

from blog.content import LoadBlogRoll, LoadPosts, LoadSeries
from blog.feed import SITE_URL, FeedPreviewHtml, FeedXml
from blog.markup import MarkupBody, PlainTextSummary
from blog.preview_image import UpdatePreviewImage

REPO_ROOT = path.dirname(path.dirname(path.abspath(__file__)))
SITE_DATA_DIR = path.join(REPO_ROOT, 'siteData')
PUBLISHED_OUTPUT_DIR = path.join(path.dirname(REPO_ROOT), 'upcoder')
PREVIEW_OUTPUT_DIR = path.join(REPO_ROOT, 'preview')

# Shown in the page header.
POST_TAG_LINE = 'Up, coder!'
SERIES_TAG_LINE = 'down dale'

# Month abbreviations in Associated Press style, as Django showed dates.
_MONTHS = ('Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.',
           'Dec.')


def FormatDate(value):
    """For example 'Dec. 20, 2013'."""
    return '{} {}, {}'.format(_MONTHS[value.month - 1], value.day, value.year)


def _FormatTime(value):
    if value.minute == 0 and value.hour in (0, 12):
        return 'midnight' if value.hour == 0 else 'noon'
    hour = value.hour % 12 or 12
    minutes = ':{:02d}'.format(value.minute) if value.minute else ''
    return '{}{} {}'.format(hour, minutes, 'a.m.' if value.hour < 12 else 'p.m.')


def FormatDateTime(value):
    """For example 'Dec. 20, 2013, 4:39 p.m.'."""
    return '{}, {}'.format(FormatDate(value), _FormatTime(value))


def _MakeEnvironment():
    environment = jinja2.Environment(
        loader=jinja2.FileSystemLoader(path.join(SITE_DATA_DIR, 'templates')),
        autoescape=True,
        keep_trailing_newline=True,
        undefined=jinja2.StrictUndefined,
    )
    environment.filters['markup'] = lambda text: Markup(MarkupBody(text))
    environment.filters['summary'] = PlainTextSummary
    # Link previews need absolute URLs.
    environment.globals['site_url'] = SITE_URL
    environment.filters['date'] = FormatDate
    environment.filters['datetime'] = FormatDateTime
    return environment


def _WriteFile(file_path, content):
    os.makedirs(path.dirname(file_path), exist_ok=True)
    data = content.encode('utf-8') if isinstance(content, str) else content
    with open(file_path, 'wb') as f:
        f.write(data)


def _PageFile(output_dir, url):
    return path.join(output_dir, *url.strip('/').split('/'), 'index.html')


def Generate(output_dir, include_unpublished):
    posts = LoadPosts(SITE_DATA_DIR, include_unpublished)
    series_list = LoadSeries(SITE_DATA_DIR, posts)
    environment = _MakeEnvironment()
    sidebar = {
        'sidebar_posts': list(reversed(posts)),
        'sidebar_series': series_list,
        'blog_roll': LoadBlogRoll(SITE_DATA_DIR),
    }

    def Render(template_name, **values):
        return environment.get_template(template_name).render(**sidebar, **values)

    for post in posts:
        page = Render('singlePostFullText.html', post=post, tag_line=POST_TAG_LINE)
        page_file = _PageFile(output_dir, post.url)
        _WriteFile(page_file, page)
        # Copied byte for byte, since a signature is over the exact bytes of the source.
        for source_file in (post.source_path, post.signature_path):
            if source_file is not None:
                shutil.copyfile(source_file,
                                path.join(path.dirname(page_file), path.basename(source_file)))

    posts_by_id = {post.id: post for post in posts}
    for series in series_list:
        page = Render(
            'listOfPostsInSeries.html',
            series=series,
            posts=[posts_by_id[post_id] for post_id in series.post_ids],
            tag_line=SERIES_TAG_LINE,
        )
        _WriteFile(_PageFile(output_dir, series.url), page)

    page = Render('listOfAllPosts.html', posts=list(reversed(posts)), tag_line=POST_TAG_LINE)
    _WriteFile(path.join(output_dir, 'index.html'), page)

    _WriteFile(path.join(output_dir, 'feed'), FeedXml(posts))
    if include_unpublished:
        _WriteFile(path.join(output_dir, 'feed-preview.html'), FeedPreviewHtml(posts))
    shutil.copytree(path.join(SITE_DATA_DIR, 'static'), path.join(output_dir, 'static'),
                    dirs_exist_ok=True)
    for post in posts:
        if post.preview_image_svg_path is not None:
            UpdatePreviewImage(post.preview_image_svg_path,
                               path.join(output_dir, 'static', 'image', 'posts', post.preview_image))


def Main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview', action='store_true',
                        help='include unpublished posts, and write to preview/ in this repository')
    args = parser.parse_args()
    output_dir = PREVIEW_OUTPUT_DIR if args.preview else PUBLISHED_OUTPUT_DIR
    if not path.isdir(output_dir) and not args.preview:
        raise SystemExit('No upcoder clone at ' + output_dir)
    Generate(output_dir, include_unpublished=args.preview)
    print('Generated ' + output_dir)


if __name__ == '__main__':
    Main()
