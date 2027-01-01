"""Converts post bodies, written in Markdown, to HTML."""

import html
import re
import xml.etree.ElementTree as etree

import markdown
from markdown.extensions import Extension
from markdown.treeprocessors import Treeprocessor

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


class _NotesAsQuotesProcessor(Treeprocessor):
    """Turns boxed notes into block quotes, with the kind of note and its title in bold."""

    def run(self, root):
        for note in root.iter('div'):
            classes = note.get('class', '').split()
            if 'admonition' not in classes:
                continue
            kind = classes[1].capitalize()
            note.tag = 'blockquote'
            del note.attrib['class']
            title = note.find("p[@class='admonition-title']")
            if title is None:
                continue
            del title.attrib['class']
            strong = etree.Element('strong')
            # A note written without a title has its kind as the title.
            label = 'Side note' if kind == 'Note' else kind
            strong.text = label if title.text == kind else '{}: {}'.format(label, title.text or '')
            strong.extend(list(title))
            for child in list(title):
                title.remove(child)
            title.text = None
            title.append(strong)


class _NotesAsQuotesExtension(Extension):
    def extendMarkdown(self, md):
        # After inline markup is processed (20), so that a title's own markup is kept, and before
        # the output is laid out in lines (10).
        md.treeprocessors.register(_NotesAsQuotesProcessor(md), 'notes_as_quotes', 12)


class _SiteLinksProcessor(Treeprocessor):
    """Puts a prefix before links to the site's own pages, which posts write from the site's root."""

    def __init__(self, md, url_prefix):
        super().__init__(md)
        self.url_prefix_ = url_prefix

    def run(self, root):
        for link in root.iter('a'):
            href = link.get('href', '')
            # Two slashes start a link to another site.
            if href.startswith('/') and not href.startswith('//'):
                link.set('href', self.url_prefix_ + href)


class _SiteLinksExtension(Extension):
    def __init__(self, url_prefix):
        super().__init__()
        self.url_prefix_ = url_prefix

    def extendMarkdown(self, md):
        # After inline markup is processed (20), which is what makes the links.
        md.treeprocessors.register(_SiteLinksProcessor(md, self.url_prefix_), 'site_links', 11)


def MarkupBody(text, url_prefix='', styled=True):
    """HTML for a post body. url_prefix goes before the URLs of images and of links to the site's
    own pages, for use outside the site. Without styled, the HTML is for showing without the site's
    style sheet, as feed readers do."""
    # Admonitions are boxed notes set apart from the main text, such as a note on a series.
    extensions = ['admonition', 'codehilite', 'fenced_code', 'footnotes', 'tables', 'toc']
    if not styled:
        extensions.append(_NotesAsQuotesExtension())
    if url_prefix:
        extensions.append(_SiteLinksExtension(url_prefix))
    return markdown.markdown(
        _ExpandImageReferences(text, url_prefix),
        extensions=extensions,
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
