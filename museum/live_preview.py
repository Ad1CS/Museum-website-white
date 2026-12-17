"""Live preview of unsaved admin edits.

The admin form is posted here as the editor types. The changes are written inside a
database transaction, the real public page is rendered from them, and the transaction
is rolled back, so nothing is stored until the editor presses "Save". Uploaded files
are not part of a live preview (the browser leaves them out); they appear after saving.
"""
import logging
import re
from copy import copy

from django.contrib.admin.utils import unquote
from django.db import transaction
from django.forms.formsets import all_valid
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotAllowed, QueryDict
from django.urls import Resolver404, resolve

from .templatetags.admin_preview import admin_preview_url

logger = logging.getLogger(__name__)

# Set on the request that renders a preview, so nothing computed from unsaved data is cached.
PREVIEW_FLAG = 'museum_live_preview'

_HEAD_RE = re.compile(r'<head[^>]*>', re.IGNORECASE)


def live_preview_view(request, model_admin, object_id=None):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])
    obj = model_admin.get_object(request, unquote(object_id)) if object_id else None
    if object_id and obj is None:
        return HttpResponse(status=404)
    change = obj is not None
    allowed = (model_admin.has_change_permission(request, obj) if change
               else model_admin.has_add_permission(request))
    if not allowed:
        return HttpResponseForbidden()

    html = _render_unsaved(request, model_admin, obj, change)
    if html is None:
        # The form has errors (or the page could not be built): keep the last preview.
        return HttpResponse(status=204)
    return HttpResponse(html)


def _render_unsaved(request, model_admin, obj, change):
    form = model_admin.get_form(request, obj, change=change)(request.POST, request.FILES, instance=obj)
    if not form.is_valid():
        return None
    try:
        with transaction.atomic():
            try:
                new_object = model_admin.save_form(request, form, change=change)
                formsets, _ = model_admin._create_formsets(request, new_object, change=change)
                model_admin.save_model(request, new_object, form, change)
                if all_valid(formsets):
                    model_admin.save_related(request, form, formsets, change)
                else:
                    form.save_m2m()
                url = admin_preview_url(new_object._meta, new_object)
                return _render_page(request, url, new_object) if url else None
            finally:
                transaction.set_rollback(True)
    except Exception:  # A preview must never break the editing page.
        logger.warning('Live preview failed for %s', model_admin.model._meta.label, exc_info=True)
        return None


def _render_page(request, url, preview_object):
    """Render the public page at `url` for this (staff) user, as a normal GET would."""
    try:
        match = resolve(url)
    except Resolver404:
        return None
    page_request = copy(request)
    page_request.method = 'GET'
    page_request.resolver_match = match
    page_request.GET = QueryDict()
    page_request.POST = QueryDict()
    page_request.path = page_request.path_info = url
    page_request.META = {**request.META, 'REQUEST_METHOD': 'GET', 'PATH_INFO': url, 'QUERY_STRING': ''}
    setattr(page_request, PREVIEW_FLAG, True)
    page_request.preview_object = preview_object

    response = match.func(page_request, *match.args, **match.kwargs)
    if hasattr(response, 'render'):
        response.render()
    if response.status_code != 200 and match.url_name != 'page_404':
        return None
    html = response.content.decode(response.charset or 'utf-8')
    # The preview is shown without an address of its own: <base> makes links and
    # page scripts behave as they do on the real page.
    base = '<base href="{}">'.format(request.build_absolute_uri(url))
    return _HEAD_RE.sub(lambda m: m.group(0) + base, html, count=1)
