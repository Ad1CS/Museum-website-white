"""Serve public styles with the compressed HTML, without blocking on CSS requests."""
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin

from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

register = template.Library()

# Only trusted project styles can be embedded. Never interpolate editor content.
SHEETS = {
    name: f'css/{name}.css'
    for name in ('fonts', 'base', 'header', 'home', 'museum', 'pages', 'mobile')
}
SHEETS['leaflet'] = 'vendor/leaflet-1.9.4/leaflet.css'
_COMMENTS = re.compile(r'/\*.*?\*/', re.S)
_RELATIVE_URL = re.compile(r"""url\(['"]?((?:\.\./|images/)[^'")]+)['"]?\)""")


def _read_style(name, static_url):
    path = SHEETS[name]
    css = (Path(settings.BASE_DIR) / 'static' / path).read_text(encoding='utf-8')
    css = _COMMENTS.sub('', css)
    # Relative paths in an inline stylesheet resolve against the page URL.
    css = _RELATIVE_URL.sub(
        lambda match: "url('" + urljoin(static_url + path, match[1]) + "')", css
    )
    return '\n'.join(line.strip() for line in css.splitlines() if line.strip())


_cached_style = lru_cache(maxsize=len(SHEETS))(_read_style)


@register.simple_tag
def inline_css(*names):
    read = _read_style if settings.DEBUG else _cached_style
    return mark_safe('\n'.join(read(name, settings.STATIC_URL) for name in names))
