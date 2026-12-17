from django import forms
from django.apps import apps
from django.contrib import admin, messages
from django.db import models
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html, format_html_join

from .models import HomeBackground, HomeBackgroundSettings, PageText, SitePage


class PageTextInline(admin.TabularInline):
    model = PageText
    fields = ('label', 'text')
    readonly_fields = ('label',)
    can_delete = False
    extra = 0
    formfield_overrides = {models.TextField: {'widget': forms.Textarea(attrs={'rows': 2})}}

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm('museum.change_sitepage')

    def has_view_permission(self, request, obj=None):
        return self.has_change_permission(request, obj) or request.user.has_perm('museum.view_sitepage')


class PageMenuForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.route == 'page_404':
            for field in ('menu_label', 'order'):
                self.fields[field].disabled = True
                self.fields[field].widget = forms.HiddenInput()


@admin.register(SitePage)
class SitePageAdmin(admin.ModelAdmin):
    list_display = ('title', 'menu_label', 'order', 'published', 'open_page')
    list_editable = ('menu_label', 'order')
    search_fields = ('title', 'menu_label', 'body', 'labels__text')
    inlines = [PageTextInline]
    save_on_top = True
    related_editors = {
        'home': ['museum.HomeBackground', 'museum.HomeBackgroundSettings'],
        'history': ['history.HistoryTextBlock'],
        'fond:catalog': ['fond.FondItem', 'fond.Fund', 'fond.FundPeriod'],
        'gallery:home': ['gallery.Album', 'gallery.GalleryPeriod', 'gallery.Media'],
        'staff:list': ['staff.StaffMember', 'staff.StaffBackground'],
        'library:home': ['library.LibraryItem', 'library.LibraryCategory'],
        'mapblock:map': ['mapblock.MapYear', 'mapblock.Building', 'mapblock.MapSettings'],
        'mapblock:plans': ['mapblock.Building'],
        'news:list': ['news.NewsPost'],
        'about:page': ['about.AboutPage'],
    }

    def get_changelist_form(self, request, **kwargs):
        return super().get_changelist_form(request, form=PageMenuForm, **kwargs)

    def get_fieldsets(self, request, obj=None):
        links = []
        for name in self.related_editors.get(obj.route if obj else None, []):
            model = apps.get_model(name)
            if self.admin_site.get_model_admin(model).has_view_permission(request):
                opts = model._meta
                url = reverse(f'admin:{opts.app_label}_{opts.model_name}_changelist')
                links.append((url, opts.verbose_name_plural))
        return [('Страница и меню', {
            'fields': self.get_fields(request, obj),
            'description': format_html_join(' · ', '<a href="{}">{}</a>', links),
        })]

    def get_inlines(self, request, obj):
        return self.inlines if obj and obj.route else []

    def get_fields(self, request, obj=None):
        route = obj.route if obj else None
        fields = ['title', 'description']
        if route != 'page_404':
            fields.extend(['menu_label', 'order'])
        if not route:
            fields.extend(['body', 'published'])
        if route == 'home':
            fields.append('logo')
        elif route not in ('staff:list', 'mapblock:map'):
            fields.append('background')
        return fields

    def has_delete_permission(self, request, obj=None):
        return bool(obj and not obj.route and super().has_delete_permission(request, obj))

    @admin.display(description='На сайте')
    def open_page(self, obj):
        return format_html('<a href="{}" target="_blank">Открыть ↗</a>', obj.get_absolute_url())


@admin.register(HomeBackground)
class HomeBackgroundAdmin(admin.ModelAdmin):
    list_display = ('preview', 'title', 'active', 'order', 'created_at')
    list_editable = ('active', 'order')
    list_filter = ('active',)
    search_fields = ('title', 'image')
    readonly_fields = ('preview_large', 'created_at')
    fields = ('title', 'image', 'active', 'order', 'preview_large', 'created_at')
    actions = ('activate_selected', 'deactivate_selected')

    def changelist_view(self, request, extra_context=None):
        settings = HomeBackgroundSettings.objects.first()
        active_count = HomeBackground.objects.filter(active=True).count()
        if not settings or not settings.enabled:
            messages.info(request, 'Смена фона главной страницы выключена. Включите ее в настройках фона.')
        elif active_count < 2:
            messages.warning(request, 'Для смены фона нужно минимум 2 активных изображения.')
        else:
            messages.success(request, f'Смена фона включена: {active_count} активных изображений.')
        return super().changelist_view(request, extra_context=extra_context)

    @admin.display(description='Превью')
    def preview(self, obj):
        if not obj.image:
            return ''
        return format_html(
            '<img src="{}" style="width:120px;height:64px;object-fit:cover;border-radius:2px;">',
            obj.image.url,
        )

    @admin.display(description='Превью')
    def preview_large(self, obj):
        if not obj or not obj.image:
            return ''
        return format_html(
            '<img src="{}" style="max-width:520px;width:100%;height:auto;object-fit:cover;border-radius:2px;">',
            obj.image.url,
        )

    @admin.action(permissions=['change'], description='Включить выбранные фоны')
    def activate_selected(self, request, queryset):
        updated = queryset.update(active=True)
        self.message_user(request, f'Включено фонов: {updated}.', messages.SUCCESS)

    @admin.action(permissions=['change'], description='Выключить выбранные фоны')
    def deactivate_selected(self, request, queryset):
        updated = queryset.update(active=False)
        self.message_user(request, f'Выключено фонов: {updated}.', messages.SUCCESS)


@admin.register(HomeBackgroundSettings)
class HomeBackgroundSettingsAdmin(admin.ModelAdmin):
    list_display = ('enabled', 'interval_seconds', 'active_backgrounds_count', 'ready_state')
    readonly_fields = ('slideshow_status', 'backgrounds_link')
    fields = ('slideshow_status', 'enabled', 'interval_seconds', 'backgrounds_link')

    def changelist_view(self, request, extra_context=None):
        obj, _ = HomeBackgroundSettings.objects.get_or_create(pk=1)
        return redirect(reverse('admin:museum_homebackgroundsettings_change', args=[obj.pk]))

    def has_add_permission(self, request):
        return not HomeBackgroundSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description='Активных фонов')
    def active_backgrounds_count(self, obj):
        return HomeBackground.objects.filter(active=True).count()

    @admin.display(description='Статус')
    def ready_state(self, obj):
        active_count = HomeBackground.objects.filter(active=True).count()
        if not obj.enabled:
            return 'Выключено'
        if active_count < 2:
            return 'Нужно минимум 2 активных фона'
        return 'Готово'

    @admin.display(description='Статус смены фона')
    def slideshow_status(self, obj):
        active_count = HomeBackground.objects.filter(active=True).count()
        total_count = HomeBackground.objects.count()
        if not obj.enabled:
            color = '#8a6d3b'
            text = 'Смена фона выключена.'
            detail = 'Фон на главной странице не будет меняться автоматически.'
        elif active_count < 2:
            color = '#a94442'
            text = 'Смена фона включена, но не запустится.'
            detail = 'Добавьте минимум 2 активных изображения в "Фоны главной страницы".'
        else:
            color = '#3c763d'
            text = 'Смена фона работает.'
            detail = f'Главная страница будет случайно менять {active_count} активных фонов каждые {obj.interval_seconds} сек.'
        return format_html(
            '<div style="max-width:760px;margin:4px 0 8px;">'
            '<p style="margin:0 0 8px;font-size:14px;font-weight:700;color:#222;">'
            '<span style="display:inline-block;width:9px;height:9px;margin-right:8px;border-radius:50%;background:{color};vertical-align:middle;"></span>'
            '{text}'
            '</p>'
            '<p style="margin:0 0 6px;color:#444;">{detail}</p>'
            '<p style="margin:0;color:#666;">Всего загружено: {total}. Активных: {active}. Порядок новых изображений назначается автоматически.</p>'
            '</div>',
            color=color,
            text=text,
            detail=detail,
            total=total_count,
            active=active_count,
        )

    @admin.display(description='Изображения')
    def backgrounds_link(self, obj):
        url = reverse('admin:museum_homebackground_changelist')
        return format_html('<a class="button" href="{}">Открыть фоны главной страницы</a>', url)
