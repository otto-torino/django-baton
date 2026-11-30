from django.db import models
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericRelation
from baton.fields import BatonAiImageField
from editor_js.fields import EditorJSField

class Activity(models.Model):
    FAVORITE = 'F'
    LIKE = 'L'
    UP_VOTE = 'U'
    DOWN_VOTE = 'D'
    ACTIVITY_TYPES = (
        (FAVORITE, 'Favorite'),
        (LIKE, 'Like'),
        (UP_VOTE, 'Up Vote'),
        (DOWN_VOTE, 'Down Vote'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    activity_type = models.CharField(max_length=1, choices=ACTIVITY_TYPES)
    date = models.DateTimeField(auto_now_add=True)
    image = BatonAiImageField(upload_to='activity/img', alt_field='image_alt', subject_location_field='image_subject_location', null=True, blank=True)
    image_alt = models.CharField('image alt', max_length=50, blank=True, null=True)
    image_subject_location = models.CharField('image subject location', max_length=7, blank=True, null=True, default='50,50')

    # Below the mandatory fields for generic relation
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey()

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activities")


class Category(models.Model):
    name = models.CharField('name', max_length=50)
    position = models.PositiveIntegerField('position', default=1)
    # edited with TinyMCE in the admin: an example of an editor adapter
    description = models.TextField('description', blank=True)

    class Meta:
        ordering = ('position', 'pk')
        verbose_name = _("category")
        verbose_name_plural = _("categories")

    def __str__(self):
        return "{0}".format(self.name)


class Tag(models.Model):
    name = models.CharField('name', max_length=80, unique=True)

    class Meta:
        verbose_name = _("tag")
        verbose_name_plural = _("tags")

    def __str__(self):
        return "{0}".format(self.name)


class News(models.Model):
    class Status(models.IntegerChoices):
        DRAFT = 1, "draft"
        REVIEWED = 2, "reviewed"
        READY = 3, "ready"
        ARCHIVED = 4, "archived"

    category = models.ForeignKey(
        Category,
        verbose_name=_('category'),
        on_delete=models.CASCADE,
        related_name='news',
    )
    date = models.DateField('date')
    datetime = models.DateTimeField('datetime', blank=True, null=True, help_text='insert date')
    title = models.CharField('title', max_length=50, help_text='please insert a cool title')
    link = models.URLField('link', blank=True, null=True)
    image = BatonAiImageField(upload_to='news/img', alt_field='image_alt', subject_location_field='image_subject_location', null=True, blank=True)
    image_alt = models.CharField('image alt', max_length=50, blank=True, null=True)
    image_subject_location = models.CharField('image subject location', max_length=7, blank=True, null=True, default='50,50')
    # Editor.js fields, used to test django-baton AI integration with django-editor-js.
    # `body` is translatable (translation + correction); `body_summary` is a
    # summarization target (set via Baton AI).
    body = EditorJSField('body', blank=True, null=True)
    body_summary = EditorJSField('body summary', blank=True, null=True)
    tags = models.ManyToManyField(Tag, verbose_name=_('tags'), blank=True)
    share = models.BooleanField(default=False)
    published = models.BooleanField(default=False)
    attachments_summary = models.TextField('attachments summary', blank=True)
    videos_summary = models.TextField('videos summary', blank=True)
    favorites = GenericRelation(Activity)
    status = models.IntegerField(choices=Status.choices, blank=True, null=True)

    class Meta:
        verbose_name = _("article")
        verbose_name_plural = _("articles")

    def __str__(self):
        return '{0}'.format(self.title)


class Attachment(models.Model):
    news = models.ForeignKey(
        News,
        verbose_name=_('article'),
        on_delete=models.CASCADE,
        related_name='attachments',
    )
    file = models.FileField(upload_to='news/img')
    caption = models.TextField()
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("attachment")
        verbose_name_plural = _("attachments")
        ordering = ("position",)

    def __str__(self):
        return '{0}'.format(self.caption)


class Video(models.Model):
    news = models.ForeignKey(
        News,
        verbose_name=_('article'),
        on_delete=models.CASCADE,
        related_name='videos',
    )
    code = models.CharField('video code', max_length=50)
    caption = models.TextField()
    author_email = models.EmailField(blank=True, null=True)
    # the order of the stacked inline, set by dragging its rows
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = _("video")
        verbose_name_plural = _("videos")
        ordering = ("position",)

    def __str__(self):
        return '{0}'.format(self.caption)
