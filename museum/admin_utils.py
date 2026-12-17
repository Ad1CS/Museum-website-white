"""Building blocks shared by the admin pages of every section."""
from django.contrib import admin, messages
from django.utils.html import format_html

from .thumbnails import thumbnail_url

EMPTY = format_html('<span class="admin-muted">-</span>')


def list_thumb(image):
    """Small picture for a list row. Uses a resized copy so long lists load quickly."""
    if not image:
        return EMPTY
    return format_html('<img src="{}" class="admin-list-thumb" alt="" loading="lazy">',
                       thumbnail_url(image, '160x120'))


def form_preview(image, empty_text='Изображение ещё не загружено.'):
    """Larger preview on an edit form, linking to the full-size original."""
    if not image:
        return format_html('<span class="admin-muted">{}</span>', empty_text)
    try:
        original = image.url
    except ValueError:
        return EMPTY
    return format_html(
        '<a href="{}" target="_blank" title="Открыть оригинал в новой вкладке">'
        '<img src="{}" class="admin-form-preview" alt=""></a>'
        '<div class="admin-muted">Нажмите на картинку, чтобы открыть оригинал.</div>',
        original, thumbnail_url(image, '640x480'),
    )


class PublishActionsMixin:
    """Adds "publish" / "hide" actions for several selected rows at once."""

    actions = ['publish_selected', 'unpublish_selected']

    @admin.action(permissions=['change'], description='Опубликовать выбранные (показать на сайте)')
    def publish_selected(self, request, queryset):
        count = queryset.update(published=True)
        self.message_user(request, f'Опубликовано: {count}.', messages.SUCCESS)

    @admin.action(permissions=['change'], description='Скрыть выбранные с сайта')
    def unpublish_selected(self, request, queryset):
        count = queryset.update(published=False)
        self.message_user(request, f'Скрыто с сайта: {count}.', messages.SUCCESS)
