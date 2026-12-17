from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Max
from django.urls import reverse


def page_background_upload_to(instance, filename):
    page = getattr(instance, 'page', 'home') or 'home'
    return f'page-backgrounds/{page}/{filename}'


class SitePage(models.Model):
    """Built-in pages have a fixed route. Editors can also publish standalone pages."""
    route = models.CharField(max_length=80, unique=True, null=True, editable=False)
    title = models.CharField('Название страницы', max_length=180)
    menu_label = models.CharField('Подпись в меню', max_length=48, blank=True,
                                  help_text='Оставьте пустым, чтобы убрать ссылку из меню.')
    order = models.PositiveIntegerField('Порядок в меню', default=100)
    description = models.TextField('Описание для поисковых систем', blank=True)
    body = models.TextField('Текст страницы', blank=True)
    logo = models.ImageField('Логотип музея', upload_to='site/logo/', blank=True)
    background = models.ImageField('Фоновое изображение', upload_to='site/backgrounds/', blank=True,
                                   help_text='Очистите поле, чтобы вернуть исходный фон.')
    published = models.BooleanField('Опубликовано', default=True)

    class Meta:
        ordering = ['order', 'pk']
        verbose_name = 'Страница'
        verbose_name_plural = 'Страницы и меню'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        if self.route:
            return reverse(self.route)
        return reverse('page', args=[self.pk])

    @property
    def history_ratio(self):
        if self.background:
            return f'{self.background.width}/{self.background.height}'
        return '1400/8814'


class PageText(models.Model):
    page = models.ForeignKey(SitePage, on_delete=models.CASCADE, related_name='labels')
    key = models.CharField(max_length=60, unique=True, editable=False)
    label = models.CharField('Где отображается', max_length=120)
    text = models.TextField('Текст')

    class Meta:
        ordering = ['pk']
        verbose_name = 'Подпись'
        verbose_name_plural = 'Тексты на странице'

    def __str__(self):
        return self.label


class HomeBackground(models.Model):
    title = models.CharField('Название', max_length=120, blank=True)
    image = models.ImageField('Фон главной страницы', upload_to='home/backgrounds/')
    active = models.BooleanField('Использовать в случайной смене', default=True, db_index=True)
    order = models.PositiveIntegerField('Порядок', default=0)
    created_at = models.DateTimeField('Дата загрузки', auto_now_add=True)

    class Meta:
        verbose_name = 'Фон главной страницы'
        verbose_name_plural = 'Фоны главной страницы'
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.title or self.image.name

    def save(self, *args, **kwargs):
        if self._state.adding and not self.order:
            max_order = HomeBackground.objects.aggregate(max_order=Max('order'))['max_order'] or 0
            self.order = max_order + 1
        super().save(*args, **kwargs)


class HomeBackgroundSettings(models.Model):
    enabled = models.BooleanField('Включить смену фона', default=False)
    interval_seconds = models.PositiveIntegerField(
        'Интервал смены (секунды)',
        default=8,
        validators=[MinValueValidator(2), MaxValueValidator(120)],
        help_text='Как часто менять фон на главной странице. Минимум 2, максимум 120 секунд.',
    )

    class Meta:
        verbose_name = 'Настройка фона главной страницы'
        verbose_name_plural = 'Настройки фона главной страницы'

    def __str__(self):
        return 'Смена фона главной страницы'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)
