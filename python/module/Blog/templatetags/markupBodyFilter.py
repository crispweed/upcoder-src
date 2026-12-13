import re
from django import template
from django.template.defaultfilters import stringfilter
from django.utils.safestring import mark_safe
from PathEngine.Blog import markupBody

register = template.Library()

@register.filter(is_safe = True)
def markupBodyFilter(value):
    result = markupBody.markupBody(value)
    return mark_safe(result)
