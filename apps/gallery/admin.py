from django import forms
from django.contrib import admin, messages
from django.db.models import Count, Max

from museum.admin_utils import PublishActionsMixin, form_preview, list_thumb
from .models import Album, Media, GalleryPeriod


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    """An image field that accepts several files at once and returns them as a list."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleImageInput(attrs={'accept': 'image/*'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        return [super(MultipleImageField, self).clean(f, initial) for f in files if f]


class AlbumAdminForm(forms.ModelForm):
    upload_photos = MultipleImageField(
        label='Загрузить фото',
        required=False,
        help_text=(
            'Можно выбрать сразу много файлов (удерживайте Ctrl или Shift). После сохранения '
            'каждое фото появится в альбоме ниже. Там можно добавить подписи и годы.'
        ),
    )

    class Meta:
        model = Album
        fields = '__all__'


@admin.register(GalleryPeriod)
class GalleryPeriodAdmin(admin.ModelAdmin):
    list_display = ["title", "card_code", "date_range", "album_count", "order"]
    list_editable = ["order"]
    search_fields = ["title", "date_range"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(album_total=Count("albums"))

    @admin.display(description="Альбомов", ordering="album_total")
    def album_count(self, obj):
        return obj.album_total


class MediaInline(admin.StackedInline):
    model = Media
    extra = 0
    fields = [("thumb_preview", "image"), "caption", ("date_text", "photographer"), "fond_item", "order", "published"]
    readonly_fields = ["thumb_preview"]
    autocomplete_fields = ["fond_item"]

    @admin.display(description="Превью")
    def thumb_preview(self, obj):
        return form_preview(obj.image if obj.pk else None, "Нет изображения")


@admin.register(Album)
class AlbumAdmin(PublishActionsMixin, admin.ModelAdmin):
    form = AlbumAdminForm
    list_display = ["cover_thumb", "title", "gallery_period", "photo_count", "is_newsreel", "published", "order"]
    list_display_links = ["cover_thumb", "title"]
    list_select_related = ("gallery_period",)
    list_editable = ["published", "order"]
    list_filter = ["gallery_period", "is_newsreel", "published"]
    search_fields = ["title", "description"]
    readonly_fields = ["cover_preview"]
    save_on_top = True
    fieldsets = (
        (None, {"fields": ("title", "gallery_period", "is_newsreel", "description", "order", "published")}),
        ("Обложка", {
            "fields": ("cover", "cover_preview"),
            "description": "Если обложку не выбрать, ею станет первое загруженное фото.",
        }),
        ("Добавить фото", {"fields": ("upload_photos",)}),
        ("Текст карточки", {"fields": ("card_links_count", "card_inventories_count", "card_photos_count")}),
    )
    inlines = [MediaInline]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(media_total=Count("media"))

    @admin.display(description="")
    def cover_thumb(self, obj):
        return list_thumb(obj.cover)

    @admin.display(description="Текущая обложка")
    def cover_preview(self, obj):
        return form_preview(obj.cover, "Обложка не выбрана.")

    @admin.display(description="Фото", ordering="media_total")
    def photo_count(self, obj):
        return obj.media_total

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        photos = form.cleaned_data.get("upload_photos") or []
        if not photos:
            return
        album = form.instance
        order = album.media.aggregate(value=Max("order"))["value"] or 0
        created = [
            Media.objects.create(album=album, media_type="photo", image=photo, order=order + i, published=True)
            for i, photo in enumerate(photos, start=1)
        ]
        if not album.cover:
            album.cover = created[0].image.name
            album.save(update_fields=["cover"])
        self.message_user(request, f"Добавлено фото в альбом: {len(created)}.", messages.SUCCESS)


@admin.register(Media)
class MediaAdmin(PublishActionsMixin, admin.ModelAdmin):
    list_display = ["thumb", "caption_short", "media_type", "date_text", "photographer", "album", "fond_item", "published"]
    list_display_links = ["thumb", "caption_short"]
    list_select_related = ("album", "fond_item")
    list_editable = ["published"]
    list_filter = ["media_type", "published", "album"]
    search_fields = ["caption", "photographer", "date_text", "album__title"]
    autocomplete_fields = ["album", "fond_item", "linked_staff"]
    readonly_fields = ["image_preview"]
    list_per_page = 50
    fields = [
        "album", "media_type", "image", "image_preview", "video_file", "video_url",
        "caption", "date_text", "photographer", "fond_item", "linked_staff", "order", "published",
    ]

    @admin.display(description="")
    def thumb(self, obj):
        return list_thumb(obj.image)

    @admin.display(description="Превью")
    def image_preview(self, obj):
        return form_preview(obj.image)

    @admin.display(description="Описание", ordering="caption")
    def caption_short(self, obj):
        return (obj.caption[:60] + "…") if len(obj.caption) > 60 else (obj.caption or f"Медиафайл #{obj.pk}")
