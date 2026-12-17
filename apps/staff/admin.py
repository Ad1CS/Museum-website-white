from django.contrib import admin

from museum.admin_utils import PublishActionsMixin, form_preview, list_thumb
from .models import StaffBackground, StaffMember


@admin.register(StaffBackground)
class StaffBackgroundAdmin(admin.ModelAdmin):
    list_display = ('page', 'image')


@admin.register(StaffMember)
class StaffMemberAdmin(PublishActionsMixin, admin.ModelAdmin):
    list_display = ('name', 'card_id', 'role', 'years_of_life', 'published', 'thumb')
    list_display_links = ('name', 'card_id', 'thumb')
    list_filter = ('published',)
    search_fields = ('last_name', 'first_name', 'patronymic', 'card_id', 'role', 'role2', 'role3')
    list_editable = ('published',)
    autocomplete_fields = ('personal_fund',)
    readonly_fields = ('photo_preview',)
    list_per_page = 50
    save_on_top = True
    fieldsets = (
        ('Имя', {'fields': ('card_id', 'last_name', 'first_name', 'patronymic')}),
        ('Основные данные', {'fields': ('years_of_life', 'photo', 'photo_preview', 'biography')}),
        ('Должность 1', {'fields': ('role', 'role_department', 'role_years')}),
        ('Должность 2', {'fields': ('role2', 'role2_department', 'role2_years'), 'classes': ('collapse',)}),
        ('Должность 3', {'fields': ('role3', 'role3_department', 'role3_years'), 'classes': ('collapse',)}),
        ('Прочее', {'fields': ('years_worked', 'personal_fund', 'published')}),
    )

    @admin.display(description='Сотрудник', ordering='last_name')
    def name(self, obj):
        return obj.full_name

    @admin.display(description='Фото')
    def thumb(self, obj):
        return list_thumb(obj.photo)

    @admin.display(description='Текущее фото')
    def photo_preview(self, obj):
        return form_preview(obj.photo, 'Фото ещё не загружено.')
