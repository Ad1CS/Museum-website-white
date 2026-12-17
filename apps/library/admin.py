from django.contrib import admin
from django.utils.html import format_html

from museum.admin_utils import EMPTY, PublishActionsMixin, form_preview, list_thumb
from .models import LibraryCategory, LibraryItem


@admin.register(LibraryCategory)
class LibraryCategoryAdmin(admin.ModelAdmin):
    search_fields = ('title', 'slug')
    list_display = ('title', 'slug', 'order', 'listing_style')
    list_editable = ('order',)

    def get_readonly_fields(self, request, obj=None):
        return ('slug',) if obj else ()


@admin.register(LibraryItem)
class LibraryItemAdmin(PublishActionsMixin, admin.ModelAdmin):
    list_display = ('thumb', 'title', 'category', 'author', 'year', 'file_ext', 'file_link', 'published')
    list_display_links = ('thumb', 'title')
    list_filter = ('category', 'published')
    search_fields = ('title', 'author', 'year', 'description')
    list_editable = ('published',)
    readonly_fields = ('cover_preview', 'file_link')
    save_on_top = True
    fieldsets = (
        (None, {'fields': ('category', 'title', 'author', 'year', 'description')}),
        ('Файлы', {
            'fields': ('cover', 'cover_preview', 'file', 'file_link'),
            'description': 'PDF-файлы можно читать прямо на сайте; остальные форматы посетители скачивают.',
        }),
        ('Публикация', {'fields': ('published',)}),
    )

    @admin.display(description='')
    def thumb(self, obj):
        return list_thumb(obj.cover)

    @admin.display(description='Текущая обложка')
    def cover_preview(self, obj):
        return form_preview(obj.cover, 'Обложка не загружена.')

    @admin.display(description='Файл')
    def file_link(self, obj):
        if not obj.has_file:
            return EMPTY
        return format_html('<a href="{}" target="_blank">открыть {}</a>', obj.file.url, obj.file_ext.lstrip('.').upper())
