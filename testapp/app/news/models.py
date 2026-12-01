from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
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
        (FAVORITE, _('Favorite')),
        (LIKE, _('Like')),
        (UP_VOTE, _('Up Vote')),
        (DOWN_VOTE, _('Down Vote')),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name=_('user'), on_delete=models.CASCADE)
    activity_type = models.CharField(_('activity type'), max_length=1, choices=ACTIVITY_TYPES)
    date = models.DateTimeField(_('date'), auto_now_add=True)
    image = BatonAiImageField(_('image'), upload_to='activity/img', alt_field='image_alt', subject_location_field='image_subject_location', null=True, blank=True)
    image_alt = models.CharField(_('image alt'), max_length=50, blank=True, null=True)
    image_subject_location = models.CharField(_('image subject location'), max_length=7, blank=True, null=True, default='50,50')

    # Below the mandatory fields for generic relation
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey()

    def __str__(self):
        # the kind of activity and its user, not "Activity object (1)"
        return f"{self.get_activity_type_display()} ({self.user})"

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activities")


class Category(models.Model):
    name = models.CharField(_('name'), max_length=50)
    position = models.PositiveIntegerField(_('position'), default=1)
    # edited with TinyMCE in the admin: an example of an editor adapter
    description = models.TextField(_('description'), blank=True)

    class Meta:
        ordering = ('position', 'pk')
        verbose_name = _("category")
        verbose_name_plural = _("categories")

    def __str__(self):
        return "{0}".format(self.name)


class Tag(models.Model):
    name = models.CharField(_('name'), max_length=80, unique=True)

    class Meta:
        verbose_name = _("tag")
        verbose_name_plural = _("tags")

    def __str__(self):
        return "{0}".format(self.name)


class News(models.Model):
    class Status(models.IntegerChoices):
        DRAFT = 1, _("draft")
        REVIEWED = 2, _("reviewed")
        READY = 3, _("ready")
        PUBLISHED = 5, _("published")
        ARCHIVED = 4, _("archived")

    category = models.ForeignKey(
        Category,
        verbose_name=_('category'),
        on_delete=models.CASCADE,
        related_name='news',
    )
    date = models.DateField(_('date'))
    datetime = models.DateTimeField(_('datetime'), blank=True, null=True, help_text=_('insert date'))
    title = models.CharField(_('title'), max_length=50, help_text=_('please insert a cool title'))
    link = models.URLField(_('link'), blank=True, null=True)
    image = BatonAiImageField(_('image'), upload_to='news/img', alt_field='image_alt', subject_location_field='image_subject_location', null=True, blank=True)
    image_alt = models.CharField(_('image alt'), max_length=50, blank=True, null=True)
    image_subject_location = models.CharField(_('image subject location'), max_length=7, blank=True, null=True, default='50,50')
    # Editor.js fields, used to test django-baton AI integration with django-editor-js.
    # `body` is translatable (translation + correction); `body_summary` is a
    # summarization target (set via Baton AI).
    body = EditorJSField(_('body'), blank=True, null=True)
    body_summary = EditorJSField(_('body summary'), blank=True, null=True)
    tags = models.ManyToManyField(Tag, verbose_name=_('tags'), blank=True)
    share = models.BooleanField(_('share'), default=False)
    attachments_summary = models.TextField(_('attachments summary'), blank=True)
    videos_summary = models.TextField(_('videos summary'), blank=True)
    favorites = GenericRelation(Activity)
    status = models.IntegerField(_('status'), choices=Status.choices, blank=True, null=True)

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
    file = models.FileField(_('file'), upload_to='news/img')
    caption = models.TextField(_('caption'))
    position = models.PositiveIntegerField(_('position'), default=0)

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
    code = models.CharField(_('video code'), max_length=50)
    caption = models.TextField(_('caption'))
    author_email = models.EmailField(_('author email'), blank=True, null=True)
    # the order of the stacked inline, set by dragging its rows
    position = models.PositiveIntegerField(_('position'), default=0)

    class Meta:
        verbose_name = _("video")
        verbose_name_plural = _("videos")
        ordering = ("position",)

    def __str__(self):
        return '{0}'.format(self.caption)
