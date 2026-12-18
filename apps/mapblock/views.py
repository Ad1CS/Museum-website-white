from django.db import DatabaseError
from django.views.generic import TemplateView, DetailView, ListView

from .models import Building, MapSettings, MapYear
from museum.mixins import StaffDraftPreviewMixin


class MapView(TemplateView):
    template_name = 'mapblock/map.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['map_years'] = list(MapYear.objects.all())
        try:
            # Photos and descriptions are displayed on the linked building page.
            ctx['buildings'] = list(Building.objects.filter(published=True).only(
                'name', 'slug', 'pos_x', 'pos_y', 'map_width', 'map_height',
                'map_rotation', 'map_clip_path',
            ))
        except DatabaseError:
            ctx['buildings'] = []
        try:
            ctx['map_settings'] = MapSettings.get()
        except DatabaseError:
            class _FallbackSettings:
                zoom = 0
                center_x = 3684
                center_y = 2072
                min_zoom = -2
                max_zoom = 3
                building_zoom = 1
                territory_zoom_adjust = 0
                show_territory = True
                territory_x = 3684
                territory_y = 2072
                territory_w = 2000
                territory_h = 1500
                territory_rotation = 0
                territory_mirror_x = False
                territory_mirror_y = False
                territory_clip_path = ''

            ctx['map_settings'] = _FallbackSettings()
        return ctx


class BuildingDetailView(StaffDraftPreviewMixin, DetailView):
    template_name = 'mapblock/building.html'
    model = Building
    context_object_name = 'building'
    slug_url_kwarg = 'slug'
    queryset = Building.objects.filter(published=True)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        if not self.object.page_image and not self.object.main_image:
            ctx['first_photo'] = self.object.photos.filter(published=True, image__isnull=False).exclude(image='').first()
        return ctx


class PlansView(ListView):
    template_name = 'mapblock/plans.html'
    context_object_name = 'buildings'

    def get_queryset(self):
        return Building.objects.filter(published=True).only(
            'slug', 'name', 'page_title', 'page_subtitle', 'built_years', 'page_status'
        ).order_by('order', 'name')
