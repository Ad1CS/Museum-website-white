"""The museum's admin site: sections in the same order as the website menu, and a
start page with quick actions and a content overview."""
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.admin.utils import quote
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.urls import path, reverse

# Sections (apps) and the models inside them, in the order the website presents them.
# Anything not listed keeps Django's alphabetical order after these.
APP_ORDER = ['museum', 'history', 'fond', 'gallery', 'staff', 'library', 'mapblock', 'news', 'about', 'auth']
MODEL_ORDER = {
    'museum': ['SitePage', 'HomeBackground', 'HomeBackgroundSettings'],
    'fond': ['FondItem', 'Fund', 'Inventory', 'ArchiveCase'],
    'gallery': ['Album', 'Media', 'GalleryPeriod'],
    'mapblock': ['Building', 'MapSettings'],
    'staff': ['StaffMember', 'StaffBackground'],
    'library': ['LibraryItem', 'LibraryCategory'],
}

# Start-page overview: (model, label). Models with a `published` field also show drafts.
OVERVIEW = [
    ('fond.FondItem', 'Предметы фонда'),
    ('gallery.Album', 'Альбомы'),
    ('gallery.Media', 'Фото и видео в галерее'),
    ('staff.StaffMember', 'Сотрудники'),
    ('library.LibraryItem', 'Издания в библиотеке'),
    ('news.NewsPost', 'Новости'),
    ('mapblock.Building', 'Здания на карте'),
    ('history.HistoryTextBlock', 'История предприятия'),
]

# Start-page quick actions: (label, model, admin page, hint).
QUICK_ACTIONS = [
    ('Добавить предмет фонда', 'fond.FondItem', 'add', 'Документ, фото, предмет или видео'),
    ('Новый альбом с фото', 'gallery.Album', 'add', 'Можно загрузить сразу много фото'),
    ('Добавить сотрудника', 'staff.StaffMember', 'add', 'Личная карточка отдела кадров'),
    ('Написать новость', 'news.NewsPost', 'add', 'Появится в разделе новостей'),
    ('Добавить издание', 'library.LibraryItem', 'add', 'PDF или другой файл для библиотеки'),
    ('Фоны главной страницы', 'museum.HomeBackground', 'changelist', 'Картинки и их смена на главной'),
]


def _order(key, order):
    return order.index(key) if key in order else len(order)


class MuseumAdminSite(admin.AdminSite):
    site_header = settings.ADMIN_SITE_HEADER
    site_title = settings.ADMIN_SITE_TITLE
    index_title = settings.ADMIN_INDEX_TITLE
    site_url = '/'

    def get_app_list(self, request, app_label=None):
        app_list = super().get_app_list(request, app_label)
        app_list.sort(key=lambda app: (_order(app['app_label'], APP_ORDER), app['name']))
        for app in app_list:
            model_order = MODEL_ORDER.get(app['app_label'], [])
            app['models'].sort(key=lambda m: (_order(m['object_name'], model_order), m['name']))
        return app_list

    def get_urls(self):
        from .live_preview import live_preview_view

        def view(request, app_label, model_name, object_id=None):
            try:
                model = apps.get_model(app_label, model_name)
            except LookupError:
                raise Http404
            model_admin = self._registry.get(model)
            if model_admin is None:
                raise Http404
            return live_preview_view(request, model_admin, object_id)

        preview = self.admin_view(view)
        return [
            path('search/', self.admin_view(self.search), name='museum_search'),
            path('live-preview/<str:app_label>/<str:model_name>/', preview, name='live_preview'),
            path('live-preview/<str:app_label>/<str:model_name>/<path:object_id>/', preview, name='live_preview'),
        ] + super().get_urls()

    def search(self, request):
        query = request.GET.get('q', '').strip()[:100]
        results = []
        if len(query) >= 2:
            for model, editor in self._registry.items():
                opts = model._meta
                if opts.app_label not in APP_ORDER or opts.app_label == 'auth':
                    continue
                if not editor.has_view_permission(request) or not editor.get_search_fields(request):
                    continue
                matches, duplicates = editor.get_search_results(request, editor.get_queryset(request), query)
                if duplicates:
                    matches = matches.distinct()
                for record in matches[:4]:
                    if editor.has_view_permission(request, record):
                        results.append({
                            'label': str(record), 'section': str(opts.verbose_name_plural),
                            'url': reverse(f'admin:{opts.app_label}_{opts.model_name}_change', args=[quote(record.pk)]),
                        })
        return JsonResponse({'results': results})

    def index(self, request, extra_context=None):
        extra_context = {
            'quick_actions': self._quick_actions(request),
            'overview': self._overview(request),
            **(extra_context or {}),
        }
        return super().index(request, extra_context)

    def _quick_actions(self, request):
        actions = []
        for label, model_label, page, hint in QUICK_ACTIONS:
            model = apps.get_model(model_label)
            model_admin = self._registry.get(model)
            allowed = model_admin and (
                model_admin.has_add_permission(request) if page == 'add'
                else model_admin.has_view_or_change_permission(request)
            )
            if allowed:
                meta = model._meta
                url = reverse(f'admin:{meta.app_label}_{meta.model_name}_{page}')
                actions.append({'label': label, 'url': url, 'hint': hint, 'icon': meta.app_label})
        return actions

    def _overview(self, request):
        rows = []
        for model_label, label in OVERVIEW:
            model = apps.get_model(model_label)
            model_admin = self._registry.get(model)
            if model_admin is None or not model_admin.has_view_or_change_permission(request):
                continue
            meta = model._meta
            changelist = reverse(f'admin:{meta.app_label}_{meta.model_name}_changelist')
            records = model_admin.get_queryset(request)
            row = {'label': label, 'url': changelist,
                   'icon': 'media' if meta.model_name == 'media' else meta.app_label}
            if any(f.name == 'published' for f in meta.fields):
                row.update(records.aggregate(total=Count('pk'), drafts=Count('pk', filter=Q(published=False))))
                row['drafts_url'] = f'{changelist}?published__exact=0'
            else:
                row['total'] = records.count()
            rows.append(row)
        return rows
