import os
import sys
from os import path
scriptPath = path.dirname(path.abspath(__file__))
sys.path.append(path.join(scriptPath, '..', 'module'))
from django.conf import settings

os.chdir(path.join(scriptPath, '..', '..', 'blog'))

# Set the DJANGO_SETTINGS_MODULE environment variable
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "PathEngine.Blog.ProductionSettings")

# Import the settings module
settings_module = os.environ['DJANGO_SETTINGS_MODULE']
module = __import__(settings_module, fromlist=[''])

# Manually configure Django with the settings from the module
if not settings.configured:
    settings.configure(
        DEBUG=getattr(module, 'DEBUG', False),
        INSTALLED_APPS=getattr(module, 'INSTALLED_APPS', []),
        TEMPLATE_LOADERS=getattr(module, 'TEMPLATE_LOADERS', []),
        DATABASES=getattr(module, 'DATABASES', {}),
        STATIC_URL=getattr(module, 'STATIC_URL', ''),
        TEMPLATE_DIRS=getattr(module, 'TEMPLATE_DIRS', ''),
        ROOT_URLCONF=getattr(module, 'ROOT_URLCONF', ''),
        # Add other necessary settings as required
    )

# Setup Django
import django
django.setup()

from PathEngine.Blog.PostsFromFileSystem import PostsFromFileSystem, PostsAndSeriesListFromFileSystem

from django.template import Context, loader
from django.template.defaultfilters import slugify

def render_template_to_string(template_name, context_dict):
    # Load the template from the template_name
    template = loader.get_template(template_name)

    context = Context(context_dict)    
    # Render the template with the context and return the result as a string
    return template.render(context)

def __lookupPost(posts, id):
	for post in posts:
		if post.id == id:
			return post
	return None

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

def save_to_file(content, file_path):
    # Save the content to a file
    with open(file_path, 'w', encoding='utf-8') as file:
        file.write(content)

output_root = path.join(scriptPath, '..', '..', '..', 'upcoder')

posts, seriesList = PostsAndSeriesListFromFileSystem(False)

for post in posts:
    d = dict()
    d['post'] = post
    d['isDebugServer'] = False
    __addSidebarData(posts, seriesList, d)
    #d.update(csrf(request))
    d['tagLine'] = 'Up, coder!'
    html_content = render_template_to_string("singlePostFullText.html", d)
    output_dir = path.join(output_root, str(post.id))
    #os.mkdir(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    output_dir = path.join(output_dir, post.title_slug())
    #os.mkdir(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    output_file_path = path.join(output_dir, 'index.html')
    save_to_file(html_content, output_file_path)

for (seriesID, title, postsInSeries) in seriesList:
	d = dict()
	__addSidebarData(posts, seriesList, d)
	seriesPosts = []
	for postID in postsInSeries:
		post = __lookupPost(posts, postID)
		if post != None:
			seriesPosts.append(post)
	d['seriesTitle'] = title
	d['posts'] = seriesPosts
	d['tagLine'] = 'down dale'
	html_content = render_template_to_string("listOfPostsInSeries.html", d)
	output_dir = path.join(output_root, 'series', str(seriesID))
	#os.mkdir(output_dir)
	os.makedirs(output_dir, exist_ok=True)
	output_dir = path.join(output_dir, slugify(title))
	#os.mkdir(output_dir)
	os.makedirs(output_dir, exist_ok=True)
	output_file_path = path.join(output_dir, 'index.html')
	save_to_file(html_content, output_file_path)

d = dict()
__addSidebarData(posts, seriesList, d)
d['posts'] = reversed(posts)
d['isDebugServer'] = False
d['tagLine'] = 'Up, coder!'
html_content = render_template_to_string("listOfAllPosts.html", d)
output_file_path = path.join(output_root, 'index.html')
save_to_file(html_content, output_file_path)
