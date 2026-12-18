from django.conf import settings
from .models import PageText, SitePage


MOCKUP_ROUTES = ('home', 'history', 'fond:catalog', 'gallery:home', 'staff:list',
                 'library:home', 'mapblock:map', 'about:page')


def museum_context(request):
    match = request.resolver_match
    if match and match.namespace == 'admin':
        return {}
    pages = list(SitePage.objects.filter(published=True).defer('body'))
    menu = [page for page in pages if page.menu_label and page.route != 'page_404']
    # Preserve the original line breaks and phone order for the standard menu.
    fixed_menu = tuple(page.route for page in menu) == MOCKUP_ROUTES and all(
        len(page.menu_label) <= 11 or page.menu_label in ('история предприятия', 'интерактивная карта', 'отдел кадров')
        for page in menu
    )
    for page in menu:
        page.menu_url = page.get_absolute_url()
        page.active = request.path == page.menu_url
        if page.route and ':' in page.route and match:
            page.active |= match.namespace == page.route.split(':')[0] and page.route != 'mapblock:plans'
        page.caption = page.menu_label
        if fixed_menu and page.menu_label in ('история предприятия', 'интерактивная карта'):
            page.caption = page.menu_label.replace(' ', '\n')
    return {
        'site_menu': menu,
        'custom_menu': not fixed_menu,
        'sections': {page.route.split(':')[0] if page.route != 'mapblock:plans' else 'plans': page
                     for page in pages if page.route},
        'copy': dict(PageText.objects.order_by().values_list('key', 'text')),
        'SEO_CANONICAL_URL': settings.SEO_CANONICAL_URL,
    }
