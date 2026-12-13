from PathEngine.Blog.BaseSettings import *

DEBUG = False
TEMPLATE_DEBUG = DEBUG

ADMINS = (
    ('Thomas Young', 'thomas@pathengine.com'),
    ('Thomas Young', 'thomasyoung@free.fr'),
)

ALLOWED_HOSTS = ['localhost', 'upcoder.com', 'www.upcoder.com', 'staging.upcoder.com']

CACHE_MIDDLEWARE_SECONDS = 60 * 5
