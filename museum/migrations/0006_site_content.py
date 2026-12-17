from django.db import migrations


PAGES = [
    (
        'home', 'главная', "Ленинградский мясокомбинат им. С. М. Кирова - Цифровой музей",
        "Музей трудовой и воинской славы Ленинградского мясокомбината им. С. М. Кирова",
        [
            ("site_name", "Название сайта в заголовке вкладки", "Ленинградский мясокомбинат им. С. М. Кирова"),
            ("plant", "Название предприятия, по строкам", "Ленинградский\nмясокомбинат\nим. С.М. Кирова"),
            ("museum", "Название музея, по строкам", "Музей\nтрудовой\nи воинской\nславы"),
            ("recent", "Заголовок поступлений", "новые поступления:"),
            ("catalog_link", "Переход к каталогу", "к каталогу"),
            ("search", "Подсказка в поиске", "поиск >>>"),
            ("no_photo", "Подпись без фото", "нет фото"),
        ],
    ),
    (
        'history', 'история предприятия', "История предприятия",
        "История Ленинградского мясокомбината им. С. М. Кирова: от старой бойни 1880 года до наших дней.",
        [],
    ),
    (
        'fond:catalog', 'фонд', "Фонд - Каталог",
        "Catalog of museum collection items from the Leningrad Meat Processing Plant named after S.M. Kirov: documents, photos, videos, and objects.",
        [
            ("catalog", "Вкладка каталога", "Каталог"),
            ("funds", "Вкладка фондов", "фонды"),
            ("fund_list", "Название списка", "список фондов"),
            ("no_items", "Пустой каталог", "Предметы для выбранного периода пока не добавлены."),
            ("no_funds", "Пустой список фондов", "Фонды для выбранного периода пока не добавлены."),
            ("personal_fund", "Заголовок личного фонда", "Личный фонд"),
            ("empty_personal", "Пустой личный фонд", "Материалы личного фонда пока не добавлены."),
        ],
    ),
    (
        'gallery:home', 'галерея', "Галерея - Фото/кино-документы",
        "Gallery of the digital museum of the Leningrad Meat Processing Plant named after S.M. Kirov: photos, videos, newsreels, and archive albums.",
        [
            ("gallery_heading", "Заголовок", "Фото/кино-документы"),
            ("newsreel", "Раздел кинохроники", "Кинохроника"),
            ("empty_gallery", "Пустая галерея", "Разделы галереи пока не добавлены."),
            ("gallery_fond", "Ссылка на предмет", "Нажмите на фото, чтобы перейти к предмету в фонде"),
            ("video", "Кнопка просмотра видео", "Смотреть видео"),
        ],
    ),
    (
        'staff:list', 'отдел кадров', "Отдел кадров",
        "Staff archive of the digital museum of the Leningrad Meat Processing Plant named after S.M. Kirov: employees, biographies, positions, and related fonds.",
        [
            ("staff_card", "Карточка сотрудника", "личная карточка"),
            ("staff_fund", "Ссылка на личный фонд", "нажмите, чтобы перейти в личный фонд"),
            ("no_bio", "Пустая биография", "Биография пока не добавлена."),
            ("no_staff", "Пустой список", "Сотрудники не найдены."),
        ],
    ),
    (
        'library:home', 'библиотека', "Библиотека",
        "Library of the digital museum of the Leningrad Meat Processing Plant named after S.M. Kirov: publications, documents, periodicals, and collection materials.",
        [
            ("all_books", "Ссылка на полку", "(весь список)"),
            ("all_shelves", "Все полки", "Все разделы"),
            ("expand", "Ссылка на издание", "развернуть"),
            ("unavailable", "Издание без файла", "Электронная копия пока недоступна."),
            ("no_books", "Пустая полка", "Издания не найдены."),
            ("no_shelves", "Пустая библиотека", "Разделы библиотеки пока не добавлены."),
            ("download", "Ссылка на файл", "Скачать"),
        ],
    ),
    (
        'mapblock:map', 'интерактивная карта', "Интерактивная карта",
        "Interactive territory map of the Leningrad Meat Processing Plant named after S.M. Kirov with historical buildings and museum materials.",
        [
            ("map_plans", "Ссылка на список зданий", "Здания на карте предприятия"),
            ("map_loading", "Загрузка карты", "Загрузка интерактивной карты"),
            ("map_wait", "Подсказка при загрузке", "Это может занять несколько секунд"),
        ],
    ),
    (
        'about:page', 'о проекте', "О проекте",
        "About the digital museum project for the Leningrad Meat Processing Plant named after S.M. Kirov, including project information and contacts.",
        [
            ("contacts", "Заголовок контактов", "наши контакты:"),
            ("email", "Электронная почта", "почта:"),
            ("vk", "Ссылка на ВК", "группа вк:"),
            ("telegram", "Ссылка на Telegram", "телеграм:"),
            ("footer", "Нижняя подпись перед годом", "Ленинградский мясокомбинат. Цифровой музей трудовой и воинской славы,"),
        ],
    ),
    (
        'mapblock:plans', '', "Здания на карте",
        "Buildings and territory plans of the Leningrad Meat Processing Plant named after S.M. Kirov in the digital museum.",
        [
            ("building", "Страница здания", "здание"),
            ("built", "Годы строительства", "Годы строительства:"),
            ("status", "Статус", "Статус:"),
            ("no_buildings", "Пустой список", "Здания пока не опубликованы."),
        ],
    ),
    (
        'news:list', '', "Новости",
        "News from the digital museum of the Leningrad Meat Processing Plant named after S.M. Kirov: posts, events, and project updates.",
        [
            ("news_heading", "Заголовок", "Новостной блок"),
            ("more_news", "Другие публикации", "Другие новости"),
            ("no_news", "Пустой список", "Новости пока не добавлены."),
        ],
    ),
    (
        'page_404', '', "Страница не найдена",
        "Page not found in the digital museum of the Leningrad Meat Processing Plant named after S.M. Kirov.",
        [
            ("not_found", "Сообщение", "такой страницы не существует."),
            ("back", "Возврат на главную", "вернуться на главную"),
        ],
    ),
]


def seed_pages(apps, schema_editor):
    db = schema_editor.connection.alias
    pages = apps.get_model('museum', 'SitePage').objects.using(db)
    labels = apps.get_model('museum', 'PageText').objects.using(db)
    for order, (route, menu, title, description, texts) in enumerate(PAGES, 1):
        page = pages.create(route=route, menu_label=menu, title=title, order=order * 10,
                            description=description)
        for key, label, text in texts:
            labels.create(page=page, key=key, label=label, text=text)


class Migration(migrations.Migration):
    dependencies = [('museum', '0005_editable_pages')]
    operations = [migrations.RunPython(seed_pages, migrations.RunPython.noop)]
