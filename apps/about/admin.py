from django.contrib import admin
from django import forms
from django.shortcuts import redirect
from django.urls import reverse

from .models import AboutPage


class AboutForm(forms.ModelForm):
    class Meta:
        model = AboutPage
        fields = '__all__'
        labels = {'extra_html': 'Дополнительный текст'}
        help_texts = {'extra_html': 'Текст выводится под описанием, без HTML-разметки.'}


@admin.register(AboutPage)
class AboutPageAdmin(admin.ModelAdmin):
    form = AboutForm
    search_fields = ('title', 'body', 'contact_email', 'contact_address')
    fieldsets = (
        ('Содержание', {'fields': ('title', 'body')}),
        ('Контакты', {
            'fields': ('contact_email', 'contact_phone', 'contact_address'),
            'description': 'Оставьте пустыми контакты, которые не нужно показывать.',
        }),
        ('Соцсети', {
            'fields': ('vk_url', 'telegram_url', 'youtube_url'),
        }),
        ('Дополнительно', {
            'fields': ('extra_html',),
            'classes': ('collapse',),
        }),
    )
    save_on_top = True

    def changelist_view(self, request, extra_context=None):
        # A single page: open it straight away instead of a one-row list.
        return redirect(reverse('admin:about_aboutpage_change', args=[AboutPage.load().pk]))

    def has_add_permission(self, request):
        return not AboutPage.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
