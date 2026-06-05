from django import template
from django.utils import timezone

register = template.Library()  # registry

@register.filter
def days_remaining_filter(deadline):
    if not deadline:
        return None
    today = timezone.now().date()
    return (deadline - today).days
