from django import template

register = template.Library()


@register.filter
def stars(value):
    """4 -> '★★★★☆'. Accepts a whole number or an average (rounded to the nearest star)."""
    try:
        n = max(0, min(5, round(float(value))))
    except (TypeError, ValueError):
        n = 0
    return "★" * n + "☆" * (5 - n)