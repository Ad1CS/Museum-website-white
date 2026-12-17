"""Works out which public page the admin's live preview should show."""
from django import template
from django.urls import NoReverseMatch, reverse

register = template.Library()

# Section page shown when a record has no page of its own (or is not saved yet).
SECTION_PAGES = {
    'museum': 'home',
    'history': 'history',
    'fond': 'fond:catalog',
    'gallery': 'gallery:home',
    'staff': 'staff:list',
    'library': 'library:home',
    'mapblock': 'mapblock:map',
    'news': 'news:list',
    'about': 'about:page',
}


def _own_page(obj):
    """URL of the page that shows this record, or of the page it appears on."""
    target = obj
    if obj._meta.label == 'fond.Inventory':
        target = obj.fund
    elif obj._meta.label == 'gallery.Media':
        target = obj.album or obj.fond_item
    elif obj._meta.label == 'staff.StaffBackground' and obj.page == 'detail':
        from apps.staff.models import StaffMember
        target = StaffMember.objects.first()
    if target is not None and hasattr(target, 'get_absolute_url'):
        try:
            return target.get_absolute_url()
        except NoReverseMatch:  # e.g. a building without a slug yet
            return None
    return None


@register.simple_tag
def admin_preview_url(opts, obj=None):
    """Public URL for an admin page, or '' when the section has no public page (users, groups)."""
    if obj is not None and getattr(obj, 'pk', None):
        url = _own_page(obj)
        if url:
            return url
    url_name = SECTION_PAGES.get(opts.app_label) if opts else None
    return reverse(url_name) if url_name else ''


@register.simple_tag
def admin_live_preview_url(opts, obj=None):
    """Endpoint that renders the page from the form's unsaved values."""
    args = [opts.app_label, opts.model_name]
    if obj is not None and getattr(obj, 'pk', None):
        args.append(obj.pk)
    return reverse('admin:live_preview', args=args)
