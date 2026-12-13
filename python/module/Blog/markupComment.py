import re
import markdown
import bleach

tagsWhiteList = ('h1', 'h2', 'h3', 'h4', 'p', 'blockquote', 'div', 'pre', 'code', 'span')

def markupComment(beforeMarkup):
    afterMarkup = markdown.markdown(beforeMarkup, ['codehilite'])
    return bleach.clean(afterMarkup, tags=tagsWhiteList)
