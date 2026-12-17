from django.apps import AppConfig
from django.contrib.admin.apps import AdminConfig


class MuseumAdminSiteConfig(AdminConfig):
    """Replaces django.contrib.admin so admin.site is the museum's own admin site."""
    default_site = 'museum.admin_site.MuseumAdminSite'


class MuseumAdminConfig(AppConfig):
    name = 'museum'
    verbose_name = 'Сайт и оформление'
    default_auto_field = 'django.db.models.BigAutoField'

    def ready(self):
        from . import compat
        from .search import register_text_search
        compat.apply()
        register_text_search()
