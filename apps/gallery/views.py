from collections import defaultdict

from django.db.models import Count, Q
from django.views.generic import TemplateView, DetailView

from .models import Album, GalleryPeriod
from museum.mixins import StaffDraftPreviewMixin


class GalleryHomeView(TemplateView):
    template_name = "gallery/home.html"

    @staticmethod
    def fallback_card_code(index):
        return f"Г{index}"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # One query for every published album (with its media count), grouped here,
        # instead of a query per period plus a count per album.
        albums_by_period = defaultdict(list)
        newsreel_albums = []
        for album in Album.objects.filter(published=True).annotate(media_total=Count("media", filter=Q(media__published=True))):
            if album.is_newsreel:
                newsreel_albums.append(album)
            else:
                albums_by_period[album.gallery_period_id].append(album)

        periods = [
            {"label": gp.title, "code": gp.card_code, "years": gp.date_range, "albums": albums_by_period[gp.pk]}
            for gp in GalleryPeriod.objects.all()
            if albums_by_period[gp.pk]
        ]
        if albums_by_period[None]:
            periods.append({"label": "", "years": "", "albums": albums_by_period[None]})
        if newsreel_albums:
            periods.append({"newsreel": True, "years": "", "albums": newsreel_albums})

        for index, period in enumerate(periods, start=1):
            period["code"] = (period.get("code") or "").strip() or self.fallback_card_code(index)

        ctx["periods"] = periods
        return ctx


class AlbumDetailView(StaffDraftPreviewMixin, DetailView):
    model = Album
    template_name = "gallery/album_detail.html"
    context_object_name = "album"
    queryset = Album.objects.filter(published=True)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Both the responsive preload and the mosaic use this same ordered list.
        ctx["photos"] = list(
            self.object.media.filter(published=True).select_related("fond_item").only(
                "album_id", "image", "media_type", "caption", "date_text", "photographer",
                "video_file", "video_url", "fond_item__published",
            ).order_by("order", "created_at")
        )
        return ctx
