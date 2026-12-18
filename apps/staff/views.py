from django.views.generic import ListView, DetailView
from django.db.models import Q, Value
from django.db.models.functions import NullIf
from django.templatetags.static import static
from .models import StaffBackground, StaffMember
from museum.mixins import StaffDraftPreviewMixin


class StaffListView(ListView):
    template_name = 'staff/list.html'
    context_object_name = 'members'

    def get_queryset(self):
        qs = StaffMember.objects.filter(published=True).defer('biography', 'photo')
        q = self.request.GET.get('q', '')
        letter = self.request.GET.get('letter', '')
        if q:
            qs = qs.filter(
                Q(last_name__icontains=q) | Q(first_name__icontains=q) |
                Q(patronymic__icontains=q) | Q(card_id__icontains=q) |
                Q(role__icontains=q) | Q(role2__icontains=q) | Q(role3__icontains=q) |
                Q(role_department__icontains=q) | Q(role2_department__icontains=q) | Q(role3_department__icontains=q)
            )
        if letter:
            qs = qs.filter(last_name__istartswith=letter)
        return qs.order_by(NullIf('card_id', Value('')).asc(nulls_last=True), 'last_name', 'first_name', 'pk')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        background = StaffBackground.objects.filter(page='list').first()
        ctx['background_url'] = background.image.url if background else static('img/staffBG.webp')
        # The unfiltered directory already contains every published surname.
        # Keep the full alphabet available even when the cards are filtered.
        if self.request.GET.get('q') or self.request.GET.get('letter'):
            all_letters = StaffMember.objects.filter(published=True).order_by().values_list('last_name', flat=True).distinct()
        else:
            all_letters = (member.last_name for member in self.object_list)
        ctx['available_letters'] = sorted(set(n[0].upper() for n in all_letters if n))
        ctx['alphabet'] = list('АБВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЭЮЯ')
        ctx['q'] = self.request.GET.get('q', '')
        ctx['selected_letter'] = self.request.GET.get('letter', '')
        return ctx


class StaffDetailView(StaffDraftPreviewMixin, DetailView):
    template_name = 'staff/detail.html'
    model = StaffMember
    context_object_name = 'member'
    queryset = StaffMember.objects.filter(published=True).select_related('personal_fund')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        background = StaffBackground.objects.filter(page='detail').first()
        ctx['background_url'] = background.image.url if background else static('img/bg/person.webp')
        ctx['related_items'] = self.object.fond_items.filter(published=True)[:6]
        return ctx
