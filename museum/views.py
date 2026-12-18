from urllib.parse import urlparse

from django.conf import settings
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.views.static import serve
from django.views.generic import DetailView, TemplateView

from apps.fond.models import FondItem
from apps.history.models import HistoryTextBlock
from .models import HomeBackground, HomeBackgroundSettings, SitePage
from .thumbnails import thumbnail_url

HOME_BACKGROUND_SIZE = '2560x1440'
# Uploads never replace an existing file (Django renames them instead), so a media
# URL always points at the same bytes and browsers can keep it for a week.
MEDIA_CACHE_CONTROL = 'public, max-age=604800'


class PageView(DetailView):
    template_name = 'base/page.html'
    context_object_name = 'page'

    def get_queryset(self):
        pages = SitePage.objects.filter(route__isnull=True)
        return pages if self.request.user.is_staff else pages.filter(published=True)


class HomeView(TemplateView):
    template_name = 'base/home.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['recent_items'] = list(FondItem.objects.filter(published=True).only(
            'title', 'image', 'creation_date_text'
        ).order_by('-created_at')[:6])
        try:
            slideshow = HomeBackgroundSettings.objects.first()
        except DatabaseError:
            slideshow = None

        try:
            backgrounds = HomeBackground.objects.filter(active=True).exclude(image='').only('image').order_by('order', '-created_at')
            if not slideshow or not slideshow.enabled:
                backgrounds = backgrounds[:1]
            backgrounds = list(backgrounds)
        except DatabaseError:
            backgrounds = []

        # Full-screen backgrounds are served as 2560px WebP copies, not the raw uploads.
        urls = list(dict.fromkeys(
            url for url in (thumbnail_url(bg.image, HOME_BACKGROUND_SIZE) for bg in backgrounds) if url
        ))

        interval_seconds = slideshow.interval_seconds if slideshow else 8
        slideshow_enabled = bool(slideshow and slideshow.enabled and len(urls) > 1)
        ctx['home_background_urls'] = urls
        ctx['home_background_slideshow_enabled'] = slideshow_enabled
        ctx['home_background_interval_ms'] = max(2, interval_seconds) * 1000
        return ctx


class HistoryTimelineView(TemplateView):
    template_name = 'history/timeline.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        blocks = HistoryTextBlock.objects.filter(published=True)
        preview = getattr(self.request, 'preview_object', None)
        if isinstance(preview, HistoryTextBlock):
            blocks |= HistoryTextBlock.objects.filter(pk=preview.pk)
        ctx['history_text_blocks'] = list(blocks.order_by('order', 'id'))
        # The bundled timeline is 1400 x 8814. Keep exact proportions so
        # percentage coordinates in the visual editor still match every strip.
        ctx['history_strips'] = [
            (index, min(1050, 8814 - y))
            for index, y in enumerate(range(0, 8814, 1050))
        ]
        return ctx


def _display_path(path):
    """Label for the header breadcrumb — without the slashes wrapping the path."""
    return path.strip('/') or 'главная'


def _not_found_context(request, current_path=None, include_referrer=True):
    referrer = request.META.get('HTTP_REFERER', '')
    previous_path = ''
    if include_referrer and referrer:
        parsed = urlparse(referrer)
        previous_path = parsed.path or '/'
        if parsed.query:
            previous_path = f'{previous_path}?{parsed.query}'

    current = current_path or request.get_full_path()
    return {
        'previous_path': previous_path,
        'previous_label': _display_path(previous_path) if previous_path else '',
        'current_path': current,
        'current_label': _display_path(current),
    }


def page_not_found(request, exception=None):
    return render(request, '404.html', _not_found_context(request), status=404)


def page_404(request):
    context = _not_found_context(request, current_path='404', include_referrer=False)
    return render(request, '404.html', context, status=404)


def legacy_404_preview_redirect(request):
    return redirect('page_404', permanent=True)


def serve_media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response['Cache-Control'] = MEDIA_CACHE_CONTROL
    return response
