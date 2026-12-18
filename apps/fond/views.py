from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count, Max, Q
from django.forms import ImageField
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.generic import ListView, DetailView

from apps.gallery.models import Album, Media as GalleryMedia
from .models import FondItem, Fund, ArchiveCase, ItemType, FundPeriod
from museum.mixins import StaffDraftPreviewMixin


def _media_entry(image, media_type, caption, year, photographer, video_embed='', video_file=None):
    """One slide for the item page and its lightbox.

    ``src`` (the original) is shown full-screen in the lightbox; the page itself shows
    resized copies of ``image``.
    """
    return {
        'image': image,
        'src': image.url if image else '',
        'type': media_type,
        'caption': caption,
        'year': year,
        'photographer': photographer,
        'fond_url': '',
        'video_embed': video_embed or '',
        'video_file': video_file.url if video_file else '',
    }


class CatalogView(ListView):
    template_name = 'fond/catalog.html'
    context_object_name = 'items'
    # No pagination: the catalog design has no page links, so every item is listed.

    def get_queryset(self):
        # Catalog cards never render the full description or metadata JSON.
        qs = FondItem.objects.filter(published=True).select_related('period').only(
            'title', 'inventory_number', 'kp_number', 'pages', 'year',
            'creation_date_text', 'acquisition_date', 'period__years',
        )
        q = self.request.GET.get('q', '')
        item_type = self.request.GET.get('type', '')
        period = self.request.GET.get('period', '')
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) |
                           Q(kp_number__icontains=q))
        if item_type:
            qs = qs.filter(item_type=item_type)
        if period:
            qs = qs.filter(period=period)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['item_types'] = ItemType.choices
        ctx['q'] = self.request.GET.get('q', '')
        ctx['selected_type'] = self.request.GET.get('type', '')
        ctx['selected_period'] = self.request.GET.get('period', '')
        ctx['view_mode'] = 'catalog'
        ctx['period_nav'] = FundPeriod.objects.all()
        return ctx


class FundsListView(ListView):
    template_name = 'fond/funds_list.html'
    context_object_name = 'funds'
    model = Fund

    def get_queryset(self):
        qs = Fund.objects.annotate(public_items_count=Count('items', filter=Q(items__published=True)))
        q = self.request.GET.get('q', '')
        period = self.request.GET.get('period', '')
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q) | Q(description__icontains=q))
        if period:
            qs = qs.filter(period=period)
        return qs.order_by('category', 'period', 'code')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['view_mode'] = 'funds'
        ctx['period_nav'] = FundPeriod.objects.all()
        ctx['q'] = self.request.GET.get('q', '')
        ctx['selected_period'] = self.request.GET.get('period', '')
        return ctx


class FundDetailView(DetailView):
    template_name = 'fond/fund_detail.html'
    model = Fund
    queryset = Fund.objects.select_related('period')
    context_object_name = 'fund'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        personal_owner = self.object.personal_fund_of.filter(published=True).first()
        ctx['personal_owner'] = personal_owner
        if not personal_owner:
            # Count sheets from the same cases the template will display.
            inventories = self.object.inventories.prefetch_related('cases')
            ctx['inventories'] = inventories
            ctx['page_count'] = self.object.pages_count or sum(
                case.sheets_count for inventory in inventories for case in inventory.cases.all()
            )
        item_order = ['created_at', 'pk'] if personal_owner else ['period', 'title']
        ctx['items'] = self.object.items.filter(published=True).select_related('period').defer(
            'metadata_template'
        ).order_by(*item_order)
        return ctx


class FondItemDetailView(StaffDraftPreviewMixin, DetailView):
    template_name = 'fond/item_detail.html'
    model = FondItem
    context_object_name = 'item'
    queryset = FondItem.objects.filter(published=True).select_related('period', 'archive_case__inventory')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        item = self.object
        gallery_media = item.gallery_photos.filter(published=True).order_by('order', 'created_at')
        media_items = []
        if item.video_file or item.video_url:
            media_items.append(_media_entry(item.image, 'video', item.title, item.display_year,
                                            item.author, item.embed_url, item.video_file))
        if item.image:
            media_items.append(_media_entry(item.image, 'photo', item.title, item.display_year, item.author))
        for photo in item.media.all():
            media_items.append(_media_entry(photo.image, 'photo', photo.description, item.display_year, item.author))
        for media in gallery_media:
            if (media.is_video and (media.video_file or media.video_url)) or (
                media.image and media.image.name != item.image.name
            ):
                media_items.append(_media_entry(
                    media.image, media.media_type, media.caption, media.date_text,
                    media.photographer, media.embed_url, media.video_file,
                ))
        if item.back_image:
            media_items.append(_media_entry(
                item.back_image, 'photo', 'Оборотная сторона', item.display_year, item.author,
            ))
        ctx['media_items'] = media_items
        ctx['first_media'] = media_items[0] if media_items else None
        ctx['additional_media'] = media_items[1:]
        ctx['has_multiple_media'] = len(media_items) > 1
        ctx['detail_text_rows'] = item.detail_text_rows_for_page()
        ctx['register_text'] = item.display_register_text
        return ctx


class CaseDetailView(DetailView):
    template_name = 'fond/case_detail.html'
    model = ArchiveCase
    queryset = ArchiveCase.objects.select_related('inventory__fund')
    context_object_name = 'case'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['items'] = self.object.items.filter(published=True).only('archive_case_id', 'title', 'image')
        return ctx


@staff_member_required
@permission_required('fond.change_fonditem', raise_exception=True)
@transaction.atomic
def bulk_upload_do(request, item_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    item = get_object_or_404(FondItem, pk=item_id)
    images = request.FILES.getlist('images')
    if not images:
        return JsonResponse({'error': 'Выберите фотографии.'}, status=400)
    image_field = ImageField()
    try:
        for image in images:
            image_field.clean(image)
    except ValidationError as error:
        return JsonResponse({'error': ' '.join(error.messages)}, status=400)
    album_title = f'Фонд #{item.pk}: {item.title[:90]}'
    album, _ = Album.objects.get_or_create(
        title=album_title,
        defaults={'published': item.published, 'description': f'Фотографии предмета фонда: {item.title}'},
    )
    max_order = GalleryMedia.objects.filter(album=album).aggregate(value=Max('order'))['value'] or 0
    created = []
    for i, img in enumerate(images):
        media = GalleryMedia.objects.create(
            album=album, media_type='photo', image=img,
            fond_item=item, caption='', order=max_order + i + 1, published=True,
        )
        created.append(media.pk)
        if i == 0 and not item.image:
            item.image = media.image.name
            item.save(update_fields=['image'])
        if i == 0 and not album.cover and media.image:
            album.cover = media.image.name
            album.save(update_fields=['cover'])
    return JsonResponse({'created': len(created), 'ids': created})
