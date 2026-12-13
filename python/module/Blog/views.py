import time, os, random
from calendar import month_name

from django.http import HttpResponseRedirect, HttpResponse
from django.shortcuts import get_object_or_404, render_to_response
from django.contrib.auth.decorators import login_required
from django.core.context_processors import csrf
from django.core.paginator import Paginator, InvalidPage, EmptyPage
from django.core.urlresolvers import reverse
from django.utils.safestring import mark_safe
from django.forms import ModelForm
from django.utils import timezone
from django.template.defaultfilters import slugify
from django.http import Http404
from django.conf import settings

from PathEngine.common import FileHelpers, DateTimeStrings
from PathEngine.Blog.models import Post
from PathEngine.Blog.PostsFromFileSystem import PostsFromFileSystem, PostsAndSeriesListFromFileSystem

def __addSidebarData(posts, seriesList, d):
	postRefs = []
	for post in posts[::-1]:
		postRefs.append((post.title, post.id, post.title_slug()))
	d['postRefs'] = postRefs
	seriesRefs = []
	for seriesInfo in seriesList:
		title = seriesInfo[1]
		seriesRefs.append((title, seriesInfo[0], slugify(title)))
	d['seriesRefs'] = seriesRefs
	blogLinks = []
	with open(os.path.join('siteData', 'blog_roll.txt'),'r') as fp:
		for line in fp:
			blogLinks.append(line.strip().split(':'))
	d['blogLinks'] = blogLinks

def __addTagLine(d):
	tagLines = (
	    'code it Up!',
	    'code it Up!',
	    'code it Up!',
	    'code it Up!',
	    'Up, coder!',
	    'Up, coder!',
	    'Up, coder!',
	    'carry on up the coder',
	    'the only way is up... coder',
	    'down dale',
	    )
	d['tagLine'] = random.choice(tagLines)

def __lookupPost(posts, id):
	for post in posts:
		if post.id == id:
			return post
	return None
def __lookupSeries(seriesList, id):
	for seriesInfo in seriesList:
		if seriesInfo[0] == id:
			return seriesInfo
	return None

def singlePostFullText(request, pk, title_slug):
	#(unpublished articles disabled for generation of static pages)
	#posts, seriesList = PostsAndSeriesListFromFileSystem(settings.DEBUG)
	posts, seriesList = PostsAndSeriesListFromFileSystem(False)
	d = dict()
	id = int(pk)
	post = __lookupPost(posts, id)
	if post == None:
		raise Http404
	d['post'] = post
	d['isDebugServer'] = settings.DEBUG
	__addSidebarData(posts, seriesList, d)
	d.update(csrf(request))
	__addTagLine(d)
	return render_to_response("singlePostFullText.html", d)

def listOfAllPosts(request):
	#(unpublished articles disabled for generation of static pages)
	#posts, seriesList = PostsAndSeriesListFromFileSystem(settings.DEBUG)
	posts, seriesList = PostsAndSeriesListFromFileSystem(False)
	d = dict()
	__addSidebarData(posts, seriesList, d)
	posts.reverse()
	d['posts'] = posts
	d['isDebugServer'] = settings.DEBUG
	d.update(csrf(request))
	__addTagLine(d)
	return render_to_response("listOfAllPosts.html", d)

def listOfPostsInSeries(request, seriesIDString, title_slug):
	seriesID = int(seriesIDString)
	#(unpublished articles disabled for generation of static pages)
	#posts, seriesList = PostsAndSeriesListFromFileSystem(settings.DEBUG)
	posts, seriesList = PostsAndSeriesListFromFileSystem(False)
	seriesInfo = __lookupSeries(seriesList, seriesID)
	if seriesInfo == None:
		raise Http404
	d = dict()
	__addSidebarData(posts, seriesList, d)
	seriesPosts = []
	for id in seriesInfo[2]:
		post = __lookupPost(posts, id)
		if post != None:
			seriesPosts.append(post)
	d['seriesTitle'] = seriesInfo[1]
	d['posts'] = seriesPosts
	d.update(csrf(request))
	__addTagLine(d)
	return render_to_response("listOfPostsInSeries.html", d)