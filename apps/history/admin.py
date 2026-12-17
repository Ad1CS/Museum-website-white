from django import forms
from django.contrib import admin

from museum.admin_utils import PublishActionsMixin
from .models import HistoryTextBlock


class HistoryTextBlockAdminForm(forms.ModelForm):
    color = forms.CharField(
        label='Цвет текста',
        initial=HistoryTextBlock._meta.get_field('color').default,
        help_text='Выберите цвет текста на странице истории.',
        widget=forms.TextInput(attrs={
            'type': 'color',
            'style': 'width:72px;height:38px;padding:2px;vertical-align:middle;',
        }),
    )

    class Meta:
        model = HistoryTextBlock
        fields = '__all__'
        widgets = {'text': forms.Textarea(attrs={'rows': 4})}
        help_texts = {
            'left_percent': 'Отступ от левого края фона.',
            'top_percent': 'Отступ от верхнего края фона.',
            'font_size_px': 'Размер при ширине страницы 1440 пикселей. На узких экранах текст уменьшается вместе с фоном.',
        }


@admin.register(HistoryTextBlock)
class HistoryTextBlockAdmin(PublishActionsMixin, admin.ModelAdmin):
    form = HistoryTextBlockAdminForm
    list_display = ('title', 'text_preview', 'position_preview', 'font_size_px', 'font_weight', 'published', 'order')
    list_editable = ('published', 'order')
    list_filter = ('published', 'font_family', 'font_weight', 'text_align')
    search_fields = ('title', 'text')
    save_on_top = True
    fieldsets = (
        ('Текст', {
            'fields': ('title', 'text', 'published', 'order'),
        }),
        ('Позиция на фоне', {
            'fields': (('left_percent', 'top_percent'), 'width_percent'),
            'description': 'Перетащите текст в предпросмотре или укажите точные координаты в процентах.',
        }),
        ('Шрифт и вид', {
            'fields': (
                ('font_family', 'font_size_px'),
                ('font_weight', 'font_style'),
                ('color', 'text_align'),
                ('line_height', 'letter_spacing_px'),
                ('uppercase', 'text_shadow'),
            ),
        }),
    )

    @admin.display(description='Текст')
    def text_preview(self, obj):
        text = obj.text.replace('\n', ' / ')
        return text[:70] + ('...' if len(text) > 70 else '')

    @admin.display(description='X / Y / W')
    def position_preview(self, obj):
        return f'{obj.left_percent:g}% / {obj.top_percent:g}% / {obj.width_percent:g}%'
