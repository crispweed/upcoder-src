
import os
from django.contrib.syndication.views import Feed
from django.core.urlresolvers import reverse
from django.utils import timezone
from django.conf import settings
from PathEngine.common import FileHelpers, DateTimeStrings
from PathEngine.Blog.models import Post
from PathEngine.Blog.markupBody import markupBody
from PathEngine.Blog.PostsFromFileSystem import PostsFromFileSystem

class AllEntries(Feed):
	title = "Upcoder"
	link = "https://upcoder.com/feed"
	feed_url = "https://upcoder.com/feed"
	description = "Upcoder blog posts"
	author_name = 'Thomas Young'
	prefixForFullURLs = 'https://upcoder.com'

	def get_object(self, request):
		return request

	def items(self, request):
		posts = PostsFromFileSystem(False)
		posts.reverse()
		def hasNonZeroID(post):
			return post.id != 0
		posts = list(filter(hasNonZeroID, posts))
		posts = posts[:5]
		return posts

	def item_author(self, item):
		return 'Thomas Young'

	def item_title(self, item):
		return item.title

	def item_pubdate(self, item):
		return item.created

	def item_description(self, item):
		return markupBody(item.before_break + item.after_break, self.prefixForFullURLs)

	def item_link(self, item):
		#return reverse("PathEngine.Blog.views.singlePostFullText", args=[item.id, item.title_slug()])
		return self.prefixForFullURLs + '/' + str(item.id) + '/' + item.title_slug()
	