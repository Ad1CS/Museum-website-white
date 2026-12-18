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
        # Keep the foreign key in this projection so prefetch can group the shelves.
        publications = LibraryItem.objects.filter(published=True).only('category_id', 'title', 'author', 'year')
        self.query = self.request.GET.get('q', '').strip()
        if self.query:
            publications = publications.filter(Q(title__icontains=self.query) | Q(author__icontains=self.query))
        categories = categories.prefetch_related(Prefetch('publications', queryset=publications, to_attr='items'))
        if self.selected:
            # Reuse the evaluated queryset for the shelves instead of a separate EXISTS.
            selected = categories.filter(pk=self.selected)
            if selected:
                return selected
            self.selected = ''
        return categories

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
    queryset = LibraryItem.objects.filter(published=True).select_related('category')
