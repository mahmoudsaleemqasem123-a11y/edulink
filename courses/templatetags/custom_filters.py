from django import template

register = template.Library()


@register.filter
def rating_stars(value):
    try:
        n = int(round(float(value)))
    except (TypeError, ValueError):
        return "No ratings yet"
    return "★" * n + "☆" * (5 - n)