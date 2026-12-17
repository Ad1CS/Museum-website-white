from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.shortcuts import get_object_or_404, render
from django.urls import path, reverse
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from apps.gallery.models import Media as GalleryMedia
from museum.admin_utils import PublishActionsMixin, form_preview, list_thumb
from .models import Fund, FundPeriod, Inventory, ArchiveCase, FondItem, FondItemDetailText, FondItemMedia
from .views import bulk_upload_do


# ─────────────────────────── FUND ────────────────────────────────────────────

@admin.register(FundPeriod)
class FundPeriodAdmin(admin.ModelAdmin):
    list_display = ('label', 'years', 'order')
    list_editable = ('order',)
    search_fields = ('label', 'years')

    def get_readonly_fields(self, request, obj=None):
        return ('value',) if obj else ()


class InventoryInline(admin.TabularInline):
    model = Inventory
    extra = 0
    fields = ['number', 'name']
    show_change_link = True


@admin.register(Fund)
class FundAdmin(admin.ModelAdmin):
    list_select_related = ('period',)
    list_display  = ['code', 'name', 'category', 'period', 'date_start', 'date_end', 'accession_number', 'inventories_count', 'pages_count', 'item_count']
    list_filter   = ['category', 'period']
    search_fields = ['code', 'name', 'description', 'accession_number']
    inlines       = [InventoryInline]
    fields        = ['category', 'period', 'code', 'name', 'description', 'date_start', 'date_end', 'accession_number', 'inventories_count', 'pages_count', 'admission_date']

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(item_total=Count('items'))

    def item_count(self, obj):
        return obj.item_total
    item_count.short_description = 'Предметов'


# ─────────────────────────── INVENTORY / CASE ────────────────────────────────

class ArchiveCaseInline(admin.TabularInline):
    model = ArchiveCase
    extra = 0
    fields = ['number', 'title', 'date_start', 'date_end', 'sheets_count', 'digitized']
    show_change_link = True


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display  = ['fund', 'number', 'name', 'case_count']
    list_filter   = ['fund']
    search_fields = ['number', 'name', 'fund__code', 'fund__name']
    autocomplete_fields = ['fund']
    inlines       = [ArchiveCaseInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(case_total=Count('cases'))

    def case_count(self, obj):
        return obj.case_total
    case_count.short_description = 'Дел'


@admin.register(ArchiveCase)
class ArchiveCaseAdmin(admin.ModelAdmin):
    list_display  = ['inventory', 'number', 'title', 'date_start', 'date_end', 'sheets_count', 'digitized']
    list_filter   = ['digitized', 'inventory__fund']
    search_fields = ['number', 'title', 'inventory__number', 'inventory__fund__code']
    list_editable = ['digitized']
    autocomplete_fields = ['inventory']


# ─────────────────────────── FOND ITEM ───────────────────────────────────────

class FondItemMediaInline(admin.TabularInline):
    model = FondItemMedia
    extra = 0
    fields = ['image', 'description', 'order']


class FondItemDetailTextInline(admin.TabularInline):
    model = FondItemDetailText
    extra = 0
    fields = ['order', 'label', 'value', 'visible']
    verbose_name = 'Текст на странице'
    verbose_name_plural = 'Текст на странице предмета'
    description = 'Без отдельных строк карточка заполняется из полей предмета. Добавьте строки, чтобы задать свой текст и порядок.'


class GalleryMediaInline(admin.StackedInline):
    model = GalleryMedia
    fk_name = 'fond_item'
    extra = 0
    fields = ['thumb_preview', 'album', 'image', 'caption', 'date_text', 'photographer', 'order', 'published']
    readonly_fields = ['thumb_preview']
    autocomplete_fields = ['album']
    verbose_name = 'Фото альбома'
    verbose_name_plural = 'Альбомные фото предмета (как в Галерее)'

    @admin.display(description='Превью')
    def thumb_preview(self, obj):
        return form_preview(obj.image if obj.pk else None)


@admin.register(FondItem)
class FondItemAdmin(PublishActionsMixin, admin.ModelAdmin):
    list_select_related = ('period', 'fund')
    list_display  = ['thumbnail', 'title', 'item_type', 'period', 'display_layout', 'kp_number',
                     'fund', 'gallery_photos_count', 'bulk_upload_link', 'staff_count', 'published']
    list_display_links = ['thumbnail', 'title']
    list_filter   = ['item_type', 'period', 'display_layout', 'published', 'fund']
    list_editable = ['published']
    search_fields = ['title', 'description', 'detail_path_text', 'register_text',
                     'kp_number', 'inventory_number', 'goskatalog_number',
                     'author', 'source', 'location']
    autocomplete_fields = ['fund', 'archive_case', 'linked_staff']
    list_per_page = 50
    inlines = [FondItemDetailTextInline, FondItemMediaInline, GalleryMediaInline]
    readonly_fields   = ['created_at', 'updated_at', 'image_preview', 'video_preview',
                         'gallery_photos_links', 'staff_links_display']
    save_on_top = True

    def get_urls(self):
        urls = super().get_urls()

        def bulk_upload_view(request, item_id):
            item = get_object_or_404(FondItem, pk=item_id)
            if not self.has_change_permission(request, item):
                raise PermissionDenied
            return render(request, 'admin/fond/bulk_upload.html', {
                **self.admin_site.each_context(request),
                'opts': self.model._meta,
                'title': f'Массовая загрузка фотографий: {item.title}',
                'item': item,
            })

        my_urls = [
            path('<int:item_id>/bulk-upload/', self.admin_site.admin_view(bulk_upload_view), name='fond_item_bulk_upload'),
            path('<int:item_id>/bulk-upload/do/', self.admin_site.admin_view(bulk_upload_do), name='fond_item_bulk_upload_do'),
        ]
        return my_urls + urls

    def bulk_upload_link(self, obj):
        if not obj.pk:
            return '-'
        url = reverse('admin:fond_item_bulk_upload', args=[obj.pk])
        return format_html(
            '<a href="{}" class="button mp-small-button">Загрузить фото</a>', url)
    bulk_upload_link.short_description = 'Массовая загрузка'

    fieldsets = (
        ('Основное', {
            'fields': ('title', 'description', 'item_type', 'period', 'display_layout', 'published'),
        }),
        ('Учётные номера', {
            'fields': ('kp_number', 'inventory_number', 'goskatalog_number', 'acquisition_date'),
            'classes': ('collapse',),
        }),
        ('Метаданные макета', {
            'fields': ('year', 'author', 'source', 'location', 'pages', 'size', 'material',
                       'creation_place', 'creation_date_text', 'metadata_template'),
        }),
        ('Текст страницы предмета', {
            'fields': ('detail_path_text', 'register_text', 'empty_media_text'),
            'description': (
                'Подробные строки справа редактируются ниже в блоке '
                '«Текст на странице предмета»: подпись, текст, порядок и видимость.'
            ),
        }),
        ('Хранение', {
            'fields': ('fund', 'archive_case'),
        }),
        ('Медиа', {
            'fields': ('image', 'back_image', 'image_preview', 'video_file', 'video_url', 'video_preview'),
        }),
        ('Связи с другими разделами', {
            'fields': ('linked_staff', 'staff_links_display', 'gallery_photos_links'),
            'description': (
                'Выберите сотрудников, связанных с этим предметом. '
                'Фотографии галереи, ссылающиеся на этот предмет, отображаются ниже автоматически - '
                'добавлять их нужно через раздел «Фотогалерея».'
            ),
        }),
        ('Служебное', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    # ── Thumbnails ──────────────────────────────────────────────────────────

    @admin.display(description='')
    def thumbnail(self, obj):
        return list_thumb(obj.image)

    @admin.display(description='Превью фото')
    def image_preview(self, obj):
        return form_preview(obj.image)

    def video_preview(self, obj):
        if not obj.pk:
            return '-'
        if obj.embed_url:
            return format_html(
                '<div style="margin-top:8px">'
                '<iframe src="{}" width="320" height="180" frameborder="0" '
                'allowfullscreen style="border:1px solid #333;"></iframe></div>',
                obj.embed_url)
        if obj.video_file:
            return format_html(
                '<video controls style="max-width:320px;max-height:200px;'
                'border:1px solid #333;margin-top:8px;" src="{}"></video>',
                obj.video_file.url)
        return format_html(
            '<span style="color:#666">Видео не добавлено. Загрузите файл или вставьте ссылку выше.</span>')
    video_preview.short_description = 'Превью video'

    # ── Counters ────────────────────────────────────────────────────────────

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            photo_total=Count('gallery_photos', distinct=True),
            staff_total=Count('linked_staff', distinct=True),
        )

    def gallery_photos_count(self, obj):
        c = obj.photo_total
        color = '#e74c3c' if c else '#555'
        return format_html('<b style="color:{}">{}</b>', color, c)
    gallery_photos_count.short_description = 'Фото'

    def staff_count(self, obj):
        c = obj.staff_total
        color = '#e74c3c' if c else '#555'
        return format_html('<b style="color:{}">{}</b>', color, c)
    staff_count.short_description = 'Сотрудники'

    # ── Cross-link read-only displays ────────────────────────────────────────

    def staff_links_display(self, obj):
        if not obj.pk:
            return '-'
        people = obj.linked_staff.all()
        if not people:
            return format_html('<span style="color:#666">Сотрудники не выбраны.</span>')
        return format_html_join(
            mark_safe('<br>'),
            '<a href="/admin/staff/staffmember/{}/change/" target="_blank" style="color:#e74c3c">↗ {}</a>',
            ((s.pk, s) for s in people),
        )
    staff_links_display.short_description = 'Ссылки на страницы сотрудников'

    def gallery_photos_links(self, obj):
        if not obj.pk:
            return '-'
        photos = obj.gallery_photos.all()
        if not photos:
            return format_html(
                '<span style="color:#666">Фотографий нет. Чтобы привязать фото, откройте нужную '
                'фотографию в разделе «Фотогалерея» и выберите этот предмет в поле '
                '«Предмет фонда».</span>')
        links = format_html_join(
            mark_safe('<br>'),
            '<a href="/admin/gallery/media/{}/change/" target="_blank" style="color:#e74c3c">↗ {}</a>',
            ((p.pk, (p.caption or f'Фото #{p.pk}')[:55]) for p in photos[:12]),
        )
        hidden = photos.count() - 12
        if hidden > 0:
            links = format_html('{}<br><span style="color:#666">...ещё {}</span>', links, hidden)
        return links
    gallery_photos_links.short_description = 'Фотографии в галерее'
