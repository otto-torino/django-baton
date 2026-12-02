"""The widgets of the dashboard of the testapp (app/templates/baton/dashboard.html)."""
from django import template
from django.urls import reverse

from news.models import News

register = template.Library()


@register.simple_tag
def news_counts():
    """The articles to work on, by status, with the link to their list."""
    url = reverse("admin:news_news_changelist")
    statuses = (News.Status.DRAFT, News.Status.READY, News.Status.PUBLISHED)
    return [
        {
            "label": status.label,
            "count": News.objects.filter(status=status).count(),
            "url": f"{url}?status__exact={status.value}",
        }
        for status in statuses
    ]
