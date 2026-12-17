from django.db import models
from django.urls import reverse
import os


class LibraryCategory(models.Model):
    slug = models.SlugField('Код в ссылке', primary_key=True, allow_unicode=True)
    title = models.CharField('Название', max_length=150)
    order = models.PositiveIntegerField('Порядок', default=100)
    listing_style = models.CharField('Строки на полке', max_length=16, default='title',
        choices=[('title', 'Название'), ('citation', 'Название, год и автор'), ('periodical', 'Название и ссылка «развернуть»')])

    class Meta:
        ordering = ['order', 'title']
        verbose_name = 'Раздел библиотеки'
        verbose_name_plural = 'Разделы библиотеки'

    def __str__(self):
        return self.title


class LibraryItem(models.Model):
    category = models.ForeignKey(LibraryCategory, verbose_name='Категория', db_column='category',
                                 related_name='publications', on_delete=models.PROTECT, default='history')
    title = models.CharField('Название', max_length=500)
    author = models.CharField('Автор / Редактор', max_length=300, blank=True)
    year = models.CharField('Год издания', max_length=20, blank=True)
    description = models.TextField('Описание', blank=True)
    cover = models.ImageField('Обложка', upload_to='library/covers/', blank=True, null=True)
    file = models.FileField('Файл (PDF, DJVU и др.)', upload_to='library/files/')
    published = models.BooleanField('Опубликовано', default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Издание'
        verbose_name_plural = 'Библиотека'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def file_ext(self):
        return os.path.splitext(self.file.name)[1].lower() if self.file else ''

    @property
    def is_viewable(self):
        return self.file_ext in ['.pdf']

    @property
    def has_file(self):
        return bool(self.file) and self.file.storage.exists(self.file.name)

    @property
    def has_cover(self):
        return bool(self.cover) and self.cover.storage.exists(self.cover.name)

    def get_absolute_url(self):
        return reverse('library:detail', args=[self.pk])
