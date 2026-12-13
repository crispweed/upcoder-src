import re
import markdown
#import mistletoe
#from mistletoe import HTMLRenderer
#from pygments import highlight
#from pygments.styles import get_style_by_name as get_style
#from pygments.lexers import get_lexer_by_name as get_lexer, guess_lexer
#from pygments.formatters.html import HtmlFormatter

#class PygmentsRenderer(HTMLRenderer):
    #formatter = HtmlFormatter()
    #formatter.noclasses = True

    #def __init__(self, *extras, style='default'):
        #super().__init__(*extras)
        #self.formatter.style = get_style(style)


    #def render_block_code(self, token):
        #code = token.children[0].content
        #lexer = get_lexer(token.language) if token.language else guess_lexer(code)
        #return highlight(code, lexer, self.formatter)

imgRegex = re.compile(r'%%(.*?)%%', re.DOTALL)

def markupImages(beforeMarkup, prefixForFullURLs):
    last_end = 0
    to_return = ''
    for match_obj in imgRegex.finditer(beforeMarkup):
        imageName = match_obj.group(1)
        replacementString = r'''![(inline image)](''' + prefixForFullURLs + r'''/static/image/posts/''' + imageName + ')'
        to_return = to_return + beforeMarkup[last_end:match_obj.start(0)] + replacementString
        last_end = match_obj.end(0)
    return to_return + beforeMarkup[last_end:]

tagsWhiteList = ('h1', 'h2', 'h3', 'h4', 'p', 'blockquote', 'div', 'pre', 'code', 'span')

def markupBody(beforeMarkup, prefixForFullURLs = ""):
    withImageMarkup = markupImages(beforeMarkup, prefixForFullURLs)
    afterMarkup = markdown.markdown(withImageMarkup, extensions=['codehilite', 'fenced_code', 'headerid(level=2)'])
    #afterMarkup = mistletoe.markdown(withImageMarkup, renderer=PygmentsRenderer)
    return afterMarkup
