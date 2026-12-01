import json

from django.contrib import admin
from django.db import models
from tinymce.widgets import TinyMCE
from django.utils.safestring import mark_safe
from django.contrib import messages
from django.utils.translation import gettext_lazy as _, ngettext
from django.contrib.contenttypes.admin import GenericStackedInline
from baton.admin import InputFilter, MultipleChoiceListFilter, BatonListPerPageMixin, BatonSortableMixin
from rangefilter.filters import DateRangeFilter
from modeltranslation.admin import TranslationAdmin

from .forms import ActivityForm
from .models import News, Category, Attachment, Video, Activity, Tag
from import_export import resources
from import_export.admin import ImportExportModelAdmin


class NewsResources(resources.ModelResource):
    class Meta:
        model = News


# Django >= 6.1 can offer an action in the change form too
IN_LIST_AND_FORM = (
    {"location": [admin.ActionLocation.CHANGE_LIST, admin.ActionLocation.CHANGE_FORM]}
    if hasattr(admin, "ActionLocation")
    else {}
)


class TitleFilter(InputFilter):
    parameter_name = "title"
    title = _("title")

    def queryset(self, request, queryset):
        if self.value() is not None:
            search_term = self.value()
            return queryset.filter(title__icontains=search_term)


@admin.register(Category)
class CategoryAdmin(BatonSortableMixin, admin.ModelAdmin):
    list_display = ("name", "position")
    sortable_field = "position"
    search_fields = ("name",)
    # TinyMCE, with its Baton AI adapter (app/static/app/tinymce_baton_adapter.js):
    # an example of an editor other than django-editor-js
    formfield_overrides = {models.TextField: {"widget": TinyMCE(attrs={"cols": 80, "rows": 12})}}

    class Media:
        js = ("app/tinymce_baton_adapter.js",)


@admin.register(Tag)
class TagAdmin(TranslationAdmin):
    list_display = ("name",)
    search_fields = ("name",)


class AttachmentsInline(admin.TabularInline):
    model = Attachment
    extra = 1


class VideosInline(admin.StackedInline):
    model = Video
    extra = 1
    fieldsets = (
        (
            _("Code"),
            {
                "fields": ("code",),
            },
        ),
        (
            _("Meta"),
            {
                "fields": (
                    "caption",
                    "author_email",
                    # an example of a stacked inline ordered by dragging
                    "position",
                ),
            },
        ),
    )


class ActivitiesInline(GenericStackedInline):
    model = Activity
    # form = ActivityForm
    extra = 1
    classes = (
        "collapse-entry",
        "expand-first",
    )


class StatusListFilter(MultipleChoiceListFilter):
    title = _("status")
    parameter_name = "status__in"

    def lookups(self, request, model_admin):
        return News.Status.choices


@admin.register(News)
class NewsAdmin(BatonListPerPageMixin, ImportExportModelAdmin, TranslationAdmin):
    list_per_page = 2
    list_per_page_choices = [2, 5, 10]
    list_display = (
        "title",
        "date",
        "datetime",
        "get_category",
        "status",
        "published",
    )
    baton_cl_hidden_columns = ("datetime",)
    baton_tab_icons = {
        "main-tab": "calendar",
        "fs-content": "file-text",
        "fs-flags": "flag",
        "group-fs-attachments--inline-attachments": "paperclip",
        "group-fs-videos--inline-videos": "video",
        "inline-news-activity-content_type-object_id": "activity",
    }
    list_filter = (
        TitleFilter,
        ("category", admin.RelatedOnlyFieldListFilter),
        ("date", DateRangeFilter),
        StatusListFilter,
        "published",
    )
    search_fields = ("title",)
    autocomplete_fields = ("category",)
    filter_horizontal = ("tags",)
    # a group of radios, shown by Baton as a segmented control
    radio_fields = {"status": admin.HORIZONTAL}
    list_editable = ("published",)
    inlines = [
        AttachmentsInline,
        VideosInline,
        ActivitiesInline,
    ]
    date_hierarchy = "date"
    actions = ["make_published"]

    @admin.action(description=_("Mark as published"), **IN_LIST_AND_FORM)
    def make_published(self, request, queryset):
        count = queryset.update(published=True)
        self.message_user(
            request,
            ngettext("%(count)d article marked as published.", "%(count)d articles marked as published.", count) % {"count": count},
            messages.SUCCESS,
        )

    fieldsets = (
        (
            _("Dates"),
            {
                "fields": (
                    "date",
                    "datetime",
                ),
                "classes": (
                    "order-1",
                    "baton-tabs-init",
                    "baton-tab-fs-content",
                    "baton-tab-fs-flags",
                    "baton-tab-group-fs-attachments--inline-attachments",
                    "baton-tab-group-fs-videos--inline-videos",
                    "baton-tab-inline-news-activity-content_type-object_id",
                ),
                "description": _("This is a description text"),
            },
        ),
        (
            _("Main"),
            {
                "fields": (
                    ("category", "link"),
                    "title",
                    "body",
                    "body_summary",
                    "tags",
                    "status",
                ),
                "classes": ("tab-fs-content",),
                "description": _("This is a description text"),
            },
        ),
        (
            _("Media"),
            {
                "fields": (
                    "image",
                    "image_alt",
                    "image_subject_location",
                ),
                "classes": ("collapse",),
            },
        ),
        (
            _("Flags"),
            {
                "fields": (
                    "share",
                    "published",
                ),
                "classes": ("tab-fs-flags",),
                "description": _("Set sharing and publishing options"),
            },
        ),
        (
            _("Attachments"),
            {
                "fields": ("attachments_summary",),
                "classes": ("tab-fs-attachments",),
                "description": _("Add as many attachments as you want"),
            },
        ),
        (
            _("Videos"),
            {
                "fields": ("videos_summary",),
                "classes": ("tab-fs-videos",),
                "description": _("Add as many videos as you want"),
            },
        ),
    )

    baton_summarize_fields = {
        # Editor.js source -> Editor.js target: exercises the django-editor-js
        # adapter for both reading (summary source) and writing (summary target).
        "body_en": [
            {
                "target": "body_summary",
                "words": 80,
                "useBulletedList": True,
            },
        ],
    }

    baton_tag_suggestion_fields = {
        "tags": {
            "source_fields": [
                "title",
                "body",
                "body_summary",
                "attachments_summary",
                "videos_summary",
            ],
            "label_field": "name",
            "max_suggestions": 8,
            "allow_new": True,
        },
    }

    baton_form_includes = [
        (
            "news/admin_datetime_include.html",
            "datetime",
            "top",
        ),
        (
            "news/admin_content_include.html",
            "body_en",
            "above",
        ),
        (
            "news/admin_title_include.html",
            "title_it",
            "right",
        ),
    ]

    baton_form_object_tools_include = (
        "news/object_tools_include.html",
        "left",
    )

    baton_cl_object_tools_include = (
        "news/cl_object_tools_include.html",
        "left",
    )

    baton_cl_includes = [
        (
            "news/admin_cl_top_include.html",
            "above",
        ),
    ]

    baton_cl_filters_includes = [
        (
            "news/admin_cl_filters_top_include.html",
            "top",
        ),
    ]

    # baton_vision_fields = {
    #     "image": [{
    #         "target": "image_alt",
    #         "chars": 20,
    #         "language": "en",
    #     }],
    # }

    def get_category(self, instance):
        return mark_safe(
            '<span class="span-category-id-%d">%s</span>'
            % (instance.id, str(instance.category))
        )

    get_category.short_description = _("category")

    def baton_cl_rows_attributes(self, request, cl):
        data = {}
        for news in cl.queryset.filter(category__id=2):
            data[news.id] = {
                "class": "table-info",
                # 'selector': '#result_list tr input[name=_selected_action][value=%d]' % news.id,
            }
        data[1] = {
            "class": "table-success",
            "selector": ".span-category-id-%d" % 1,
            "getParent": "td",
            "title": "A fantasctic tooltip!",
        }
        return json.dumps(data)
