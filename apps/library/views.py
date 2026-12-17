from django.views.generic import ListView, DetailView
from django.db.models import Prefetch, Q
from .models import LibraryCategory, LibraryItem
from museum.mixins import StaffDraftPreviewMixin


class LibraryHomeView(ListView):
    template_name = 'library/home.html'
    context_object_name = 'categories'

    def get_queryset(self):
        categories = LibraryCategory.objects.all()
        self.selected = self.request.GET.get('cat', '')
        if self.selected and categories.filter(pk=self.selected).exists():
            categories = categories.filter(pk=self.selected)
        else:
            self.selected = ''
        publications = LibraryItem.objects.filter(published=True)
        self.query = self.request.GET.get('q', '').strip()
        if self.query:
            publications = publications.filter(Q(title__icontains=self.query) | Q(author__icontains=self.query))
        return categories.prefetch_related(Prefetch('publications', queryset=publications, to_attr='items'))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        categories = list(self.object_list)
        ctx['shelf_groups'] = [categories[i:i + 4] for i in range(0, len(categories), 4)]
        ctx['current_cat'] = self.selected
        ctx['q'] = self.query
        return ctx


class LibraryDetailView(StaffDraftPreviewMixin, DetailView):
    template_name = 'library/detail.html'
    model = LibraryItem
    context_object_name = 'item'
    queryset = LibraryItem.objects.filter(published=True)
