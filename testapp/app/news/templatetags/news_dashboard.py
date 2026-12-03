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


@register.inclusion_tag("baton/ai_stats.html")
def demo_ai_stats():
    """Baton's AI stats widget on made-up data (BATON_AI_DEMO): the same each
    day, and spread over the last 15 days, as the service would answer."""
    import random
    from datetime import date, timedelta

    from baton.templatetags.baton_tags import ai_stats

    # requests per day and price of a request, by feature
    features = {"translations": (6, "0.012"), "summarizations": (4, "0.004"), "corrections": (9, "0.002"),
                "vision": (3, "0.006"), "images": (1, "0.040")}
    today = date.today()
    data = {"budget": "18.42"}
    for key, (calls, price) in features.items():
        series = {}
        for offset in range(15):
            day = today - timedelta(days=offset)
            count = random.Random(f"{key}{day.toordinal()}").randint(0, calls * 2)
            series[day.isoformat()] = {"count": count, "price": f"{count * float(price):.3f}"}
        data[key] = series
    return ai_stats(data, today)
