from django.db import models
from django.template.defaultfilters import slugify

class Post(models.Model):
    title = models.CharField(max_length=60)
    tagline = models.CharField(max_length=80)
    before_break = models.TextField()
    after_break = models.TextField()
    comments = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    has_comments = models.BooleanField()

    def __unicode__(self):
        return self.title
    def title_slug(self):
        return slugify(self.title)

