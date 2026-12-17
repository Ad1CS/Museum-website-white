from django import template

from museum.thumbnails import thumbnail_url

register = template.Library()


@register.filter
def thumbnail(image, size):
    """{{ item.image|thumbnail:"400x300" }} - URL of a copy resized to cover 400x300 px."""
    return thumbnail_url(image, size)
