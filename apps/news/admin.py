from django.contrib import admin

from museum.admin_utils import PublishActionsMixin, form_preview, list_thumb
from .models import NewsPost


@admin.register(NewsPost)
class NewsPostAdmin(PublishActionsMixin, admin.ModelAdmin):
    list_display = ['thumb', 'title', 'date', 'published']
    list_display_links = ['thumb', 'title']
    list_filter = ['published']
    list_editable = ['published']
    search_fields = ['title', 'body']
    date_hierarchy = 'date'
    readonly_fields = ['image_preview']
    fields = ['title', 'date', 'body', 'image', 'image_preview', 'published']
    save_on_top = True

    @admin.display(description='')
    def thumb(self, obj):
        return list_thumb(obj.image)

    @admin.display(description='Текущая фотография')
    def image_preview(self, obj):
        return form_preview(obj.image, 'Фотография не загружена.')
