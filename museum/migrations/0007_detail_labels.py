from django.db import migrations


LABELS = {
    'fond:catalog': [
        ('fund_period', 'Карточка фонда: период', 'Период'),
        ('fund_dates', 'Фонд и дело: даты', 'Крайние даты'),
        ('accession', 'Карточка фонда: номер', 'Номер книги поступлений'),
        ('pages', 'Карточка фонда: страницы', 'Страницы'),
        ('admission', 'Карточка фонда: поступление', 'Дата поступления'),
        ('inventories', 'Раздел описей', 'описи'),
        ('inventory_number', 'Номер описи', 'опись №'),
        ('sheets', 'Количество листов', 'листов:'),
        ('digitized', 'Статус готовности', 'оцифровано'),
        ('in_progress', 'Статус обработки', 'в процессе'),
        ('fund_items', 'Заголовок списка предметов', 'предметы фонда'),
        ('inventory_count', 'Число описей', 'описей:'),
        ('item_count', 'Число предметов', 'предметов:'),
        ('case_title', 'Заголовок дела', 'архивное дело'),
        ('case_info', 'Блок данных дела', 'информация о деле'),
        ('case_number', 'Номер дела', 'номер дела'),
        ('case_count', 'Листы в деле', 'количество листов'),
        ('case_status', 'Оцифровка', 'статус оцифровки'),
        ('case_contents', 'Предметы в деле', 'состав дела'),
        ('case_inventory', 'Опись дела', 'архивная опись'),
        ('fund_description', 'Ссылка на фонд', 'описание фонда'),
        ('fund_meta', 'Описание списка для поисковых систем', 'Museum fonds of the Leningrad Meat Processing Plant named after S.M. Kirov: archive fonds, inventories, and related materials.'),
    ],
    'mapblock:map': [
        ('map_empty', 'Нет карт', 'Карты пока не добавлены.'),
        ('map_more', 'Ссылка на объект', 'подробнее об объекте'),
        ('map_buildings', 'Список зданий', 'Здания предприятия'),
        ('building_more', 'Ссылка на здание', 'Подробнее о здании'),
    ],
    'library:home': [
        ('book_author', 'Автор издания', 'Автор'),
        ('book_year', 'Год издания', 'Год'),
        ('book_format', 'Формат файла', 'Формат'),
    ],
    'gallery:home': [
        ('clip', 'Видеозапись', 'Видео'),
        ('photo_year', 'Год съёмки', 'год:'),
        ('photographer', 'Автор снимка', 'фотограф:'),
    ],
    'news:list': [
        ('previous_page', 'Предыдущая страница', 'Назад'),
        ('next_page', 'Следующая страница', 'Вперёд'),
    ],
}


def add_labels(apps, schema_editor):
    pages = apps.get_model('museum', 'SitePage').objects.using(schema_editor.connection.alias)
    labels = apps.get_model('museum', 'PageText').objects.using(schema_editor.connection.alias)
    for route, entries in LABELS.items():
        page = pages.get(route=route)
        for key, label, text in entries:
            labels.get_or_create(key=key, defaults={'page': page, 'label': label, 'text': text})


class Migration(migrations.Migration):
    dependencies = [('museum', '0006_site_content')]
    operations = [migrations.RunPython(add_labels, migrations.RunPython.noop)]
