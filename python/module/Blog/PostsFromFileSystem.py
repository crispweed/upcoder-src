import time, os, datetime
import codecs
from os import path
from PathEngine.common import FileHelpers, DateTimeStrings
from PathEngine.Blog.models import Post

def PostsFromFileSystem(includeUnpublished):
	posts = []
	rootSourceDir = path.join('siteData', 'posts')
	for entry in os.listdir(rootSourceDir):
		sourceDir = path.join(rootSourceDir, entry)
		if not path.isdir(sourceDir):
			continue
		pos = entry.find('.')
		assert pos != -1
		title = entry[pos+1:]
		title = title.replace('?', "** bad character: '?' **")
		title = title.replace('__questionmark__', '?')
		title = title.replace('__forwardslash__', '/')
		title = title.replace('__colon__', ':')
		with codecs.open(path.join(sourceDir, "before_break.txt"), 'r', 'utf-8') as f:
			before_break = f.read()
		with codecs.open(path.join(sourceDir, "after_break.txt"), 'r', 'utf-8') as f:
			after_break = f.read()
		comments = ''
		has_comments = False
		commentsFile = path.join(sourceDir, "comments.xml")
		if path.exists(commentsFile):
			with codecs.open(commentsFile, 'r', 'utf-8') as f:
				comments = f.read()
				has_comments = True
		taglineFile = path.join(sourceDir, "tagline.txt")
		tagline = None
		if path.exists(taglineFile):
			with codecs.open(taglineFile, 'r', 'utf-8') as f:
				tagline = f.read()
		publishedDateFile = path.join(sourceDir, "published_date.txt")
		if path.exists(publishedDateFile):
			timeString = FileHelpers.readFile_Text(publishedDateFile)
			created = DateTimeStrings.dateTimeFromString(timeString)
		elif includeUnpublished:
			created = datetime.datetime.utcnow()
		else:
			continue
		post = Post(title = title, tagline = tagline, before_break = before_break, after_break = after_break, created = created, has_comments = has_comments, comments = comments)
		post.id = int(entry[:pos])
		posts.append(post)
	posts.sort(key = lambda post:post.created)
	return posts

def PostsAndSeriesListFromFileSystem(includeUnpublished):
	posts = PostsFromFileSystem(includeUnpublished)
	postIDs = set()
	for post in posts:
		postIDs.add(post.id)
	seriesList = []
	rootSourceDir = path.join('siteData', 'series')
	for entry in os.listdir(rootSourceDir):
		if not entry.endswith('.txt'):
			continue
		pos = entry.find('.')
		assert pos != -1
		id = int(entry[:pos])
		title = entry[pos + 1:-4]
		pathedEntry = path.join(rootSourceDir, entry)
		postsInSeries = []
		with open(pathedEntry, 'rU') as f:
			for line in f:
				strippedLine = line.strip()
				if strippedLine != '':
					postID = int(strippedLine)
					if postID in postIDs:
						postsInSeries.append(postID)
		seriesList.append((id, title, postsInSeries))
	seriesList.reverse()	
	return posts, seriesList
