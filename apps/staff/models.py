from django.db import models
from django.urls import reverse


class StaffBackground(models.Model):
    page = models.CharField('Страница', max_length=10, unique=True,
                            choices=[('list', 'Отдел кадров'), ('detail', 'Личная карточка')])
    image = models.ImageField('Фон', upload_to='staff/backgrounds/')

    class Meta:
        verbose_name = 'Фон страницы'
        verbose_name_plural = 'Фоны страниц отдела кадров'

    def __str__(self):
        return self.get_page_display()


class StaffMember(models.Model):
    card_id = models.CharField('Номер на карточке', max_length=30, blank=True)

    # Name
    last_name = models.CharField('Фамилия', max_length=100)
    first_name = models.CharField('Имя', max_length=100)
    patronymic = models.CharField('Отчество', max_length=100, blank=True)

    # Bio
    years_of_life = models.CharField('Годы жизни', max_length=100, blank=True)
    role = models.CharField('Должность', max_length=300, blank=True)
    role_department = models.CharField('Подразделение', max_length=300, blank=True)
    role_years = models.CharField('Годы работы (должность)', max_length=100, blank=True)
    role2 = models.CharField('Должность 2', max_length=300, blank=True)
    role2_department = models.CharField('Подразделение', max_length=300, blank=True)
    role2_years = models.CharField('Годы работы (должность 2)', max_length=100, blank=True)
    role3 = models.CharField('Должность 3', max_length=300, blank=True)
    role3_department = models.CharField('Подразделение', max_length=300, blank=True)
    role3_years = models.CharField('Годы работы (должность 3)', max_length=100, blank=True)
    years_worked = models.CharField('Годы работы', max_length=100, blank=True)
    biography = models.TextField('Биография', blank=True)
    photo = models.ImageField('Фотография', upload_to='staff/photos/', blank=True, null=True)

    # Links to fond
    personal_fund = models.ForeignKey(
        'fond.Fund', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='personal_fund_of', verbose_name='Личный фонд'
    )

    published = models.BooleanField('Опубликовано', default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Сотрудник'
        verbose_name_plural = 'Сотрудники'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name, self.patronymic]
        return ' '.join(p for p in parts if p)

    @property
    def first_letter(self):
        return self.last_name[0].upper() if self.last_name else '?'

    @property
    def life_display(self):
        value = self.years_of_life.strip()
        if len(value) == 4 and value.isdigit():
            return f'род.{value}'
        return value

    @staticmethod
    def _position_parts(title):
        lines = [line.strip() for line in title.splitlines() if line.strip()]
        if not lines:
            return '', ''
        if len(lines) == 1:
            return lines[0], ''
        return lines[0], ' '.join(lines[1:])

    @property
    def positions(self):
        items = []
        role_fields = (
            (self.role, self.role_department, self.role_years or self.years_worked),
            (self.role2, self.role2_department, self.role2_years),
            (self.role3, self.role3_department, self.role3_years),
        )
        for title, department, period in role_fields:
            if not (title or department or period):
                continue
            position_title, legacy_department = self._position_parts(title)
            items.append({
                'title': position_title,
                'department': department or legacy_department,
                'period': period.strip(),
            })
        return items

    def get_absolute_url(self):
        return reverse('staff:detail', args=[self.pk])
