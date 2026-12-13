from django.conf.urls import patterns
from PathEngine.Blog.feeds import AllEntries

urlpatterns = patterns('PathEngine.Blog.views',
   (r"^(\d+)/([-\w]+)/$", "singlePostFullText"),
   (r"^(\d+)/([-\w]+)$", "singlePostFullText"),
   (r"^series/(\d+)/([-\w]+)/$", "listOfPostsInSeries"),
   (r"^series/(\d+)/([-\w]+)$", "listOfPostsInSeries"),
   (r'^feed$', AllEntries()),
   (r"", "listOfAllPosts"),
)

## looks like, with newer versions of django, this becomes:

#from django.conf.urls import url
#from PathEngine.Blog import feeds,views

#urlpatterns = [
#   url(r"^(\d+)/([-\w]+)/$", views.singlePostFullText),
#   url(r"^(\d+)/([-\w]+)$", views.singlePostFullText),
#   url(r"^series/(\d+)/([-\w]+)/$", views.listOfPostsInSeries),
#   url(r"^series/(\d+)/([-\w]+)$", views.listOfPostsInSeries),
#   url(r'^feed$', views.AllEntries),
#   url(r"", views.listOfAllPosts),
#]
