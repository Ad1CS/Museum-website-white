import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.forms.models import model_to_dict
from django.test import Client, TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.fond.models import ArchiveCase, FondItem, Fund, FundPeriod, Inventory
from apps.gallery.models import Album, Media
from apps.history.models import HistoryTextBlock
from apps.library.models import LibraryCategory, LibraryItem
from apps.mapblock.models import Building, MapSettings
from apps.staff.models import StaffMember
from .models import HomeBackground, HomeBackgroundSettings, PageText, SitePage


class PublicContentTests(TestCase):
    def test_carousel_script_loads_only_when_there_are_public_cards(self):
        item = FondItem.objects.create(title='Фотография', published=False)
        self.assertNotContains(self.client.get('/'), '/static/js/museum.js')
        item.published = True
        item.save()
        home = self.client.get('/')
        self.assertContains(home, 'id="recent-carousel"')
        self.assertContains(home, '/static/js/museum.js', count=1)
        self.assertNotContains(self.client.get('/staff/'), '/static/js/museum.js')

    def test_public_font_and_icon_requests(self):
        page = self.client.get('/')
        self.assertContains(page, 'rel="icon"', count=1)
        self.assertContains(page, 'rel="preload" href="/static/fonts/TTHoves-Bold-core.woff2"')
        for name in ('Light', 'LightItalic', 'Regular', 'Italic', 'Medium', 'DemiBold',
                     'DemiBoldItalic', 'Bold', 'ExtraBold', 'Black'):
            with self.subTest(name=name):
                for suffix in ('', '-core'):
                    path = f'fonts/TTHoves-{name}{suffix}.woff2'
                    self.assertContains(page, '/static/' + path)
                    self.assertTrue((settings.BASE_DIR / 'static' / path).is_file())

    def test_preloads_match_visible_text_and_inline_font_urls(self):
        for path, names in (
            ('/', ('Bold', 'Medium', 'Regular')),
            ('/history/', ('Bold', 'LightItalic')),
            ('/fond/funds/', ('Bold', 'LightItalic')),
            ('/staff/', ('Bold', 'LightItalic', 'DemiBold')),
            ('/admin/login/', ('Regular',)),
        ):
            with self.subTest(path=path):
                html = self.client.get(path).content.decode()
                links = re.findall(r'<link [^>]*as="font"[^>]*>', html)
                self.assertEqual(len(links), len(names))
                for name in names:
                    url = f'/static/fonts/TTHoves-{name}-core.woff2'
                    self.assertTrue(any(f'href="{url}"' in link and 'crossorigin' in link
                                        and 'type="font/woff2"' in link for link in links))
                    self.assertEqual(html.count(f"url('{url}')"), 1)

        PageText.objects.filter(key__in=['plant', 'museum']).update(text='')
        self.assertContains(self.client.get('/'), 'as="font"', count=1)

    def test_public_styles_and_assets_do_not_depend_on_page_depth(self):
        for path in ('/', '/fond/funds/', '/map/', '/news/'):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertNotContains(response, 'rel="stylesheet"')
                self.assertContains(response, '/static/fonts/TTHoves-Bold.woff2')
                self.assertNotContains(response, "url('../")
        self.assertContains(self.client.get('/map/'), '/static/vendor/leaflet-1.9.4/images/layers.png')
        self.assertNotContains(self.client.get('/'), '.archive-plate')

    def test_history_strips_and_editor_background_override(self):
        response = self.client.get('/history/')
        strips = response.context['history_strips']
        self.assertEqual(sum(height for _, height in strips), 8814)
        for index, _ in strips:
            for suffix in ('', '-small'):
                path = f'img/timeline/{index}{suffix}.webp'
                self.assertTrue((settings.BASE_DIR / 'static' / path).is_file())
                self.assertContains(response, '/static/' + path)
        self.assertContains(response, 'loading="lazy"', count=len(strips) - 1)
        self.assertContains(response, 'loading="eager" fetchpriority="high"', count=1)
        for filename, width in [('1-small.webp', 'max-width: 700px'), ('1.webp', 'width > 700px')]:
            self.assertContains(response, f'href="/static/img/timeline/{filename}" '
                                          f'media="({width}) and (aspect-ratio < 4/3)" '
                                          'as="image" fetchpriority="high"')
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            page = SitePage.objects.get(route='history')
            source = Path(settings.BASE_DIR) / 'static/img/hero_bg.webp'
            page.background = SimpleUploadedFile('timeline.webp', source.read_bytes(), 'image/webp')
            page.save()
            custom = self.client.get('/history/')
            self.assertContains(custom, page.background.url)
            self.assertNotContains(custom, '/static/img/timeline/')
            self.assertContains(custom, page.history_ratio)

    def test_album_prioritizes_column_leads_only(self):
        album = Album.objects.create(title='Фотографии')
        self.assertNotContains(self.client.get(album.get_absolute_url()), 'imagesrcset=')
        source = Path(settings.BASE_DIR) / 'static/img/logo-small.webp'
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            for index in range(5):
                image = SimpleUploadedFile(f'{index}.webp', source.read_bytes(), content_type='image/webp')
                Media.objects.create(album=album, image=image, order=index)
            with self.assertNumQueries(4):
                response = self.client.get(album.get_absolute_url())
        self.assertContains(response, 'loading="eager" fetchpriority="high"', count=1)
        self.assertContains(response, 'media="(width > 760px)" fetchpriority="high"', count=1)
        self.assertContains(response, 'imagesizes="56vw"', count=1)
        self.assertContains(response, "matchMedia('(width > 760px)')", count=1)
        self.assertContains(response, 'loading="lazy"', count=4)
        self.assertContains(response, 'sizes="(max-width: 760px) 100vw, 56vw"')

    def test_archive_totals_and_case_lookups(self):
        fund = Fund.objects.create(code='Ф-999', name='Описи')
        inventory = Inventory.objects.create(fund=fund, number='1', name='Документы')
        case = ArchiveCase.objects.create(inventory=inventory, number='1', title='Дело', sheets_count=15)
        ArchiveCase.objects.create(inventory=inventory, number='2', title='Письма', sheets_count=7)
        response = self.client.get(fund.get_absolute_url())
        self.assertEqual(response.context['page_count'], 22)
        self.assertContains(response, case.get_absolute_url())
        fund.pages_count = 42
        fund.save()
        self.assertEqual(self.client.get(fund.get_absolute_url()).context['page_count'], 42)
        with self.assertNumQueries(4):
            self.assertContains(self.client.get(case.get_absolute_url()), fund.code)

    def test_library_filter_reuses_category_and_handles_unknown_slugs(self):
        category = LibraryCategory.objects.create(slug='documents', title='Документы')
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get('/library/', {'cat': category.slug})
        self.assertEqual(response.context['current_cat'], category.slug)
        self.assertEqual(response.context['shelf_groups'], [[category]])
        self.assertEqual(sum('FROM "library_librarycategory"' in q['sql'] for q in queries), 1)
        fallback = self.client.get('/library/', {'cat': 'unknown-slug'})
        self.assertEqual(fallback.context['current_cat'], '')
        self.assertContains(fallback, category.title)

    def test_public_pages_do_not_block_navigation_with_an_overlay(self):
        self.assertNotContains(self.client.get('/'), 'page-transition-loader')

    def test_staff_search_ignores_cyrillic_case_and_treats_punctuation_literally(self):
        member = StaffMember.objects.create(last_name='Громова', first_name='Анна')
        url = reverse('staff:list')
        for query in ({'q': 'гРоМоВа'}, {'letter': 'г'}):
            self.assertContains(self.client.get(url, query), member.get_absolute_url())
        for term in ('Гром.*', '%', '_'):
            self.assertNotContains(self.client.get(url, {'q': term}), member.get_absolute_url())

    def test_album_without_period_appears_when_published(self):
        album = Album.objects.create(title='Альбом без периода', published=False)
        url = reverse('gallery:home')
        self.assertNotContains(self.client.get(url), album.get_absolute_url())
        album.published = True
        album.save()
        response = self.client.get(url)
        self.assertContains(response, album.get_absolute_url())
        self.assertContains(response, album.title)

    def test_videos_without_posters_appear_in_the_album_and_item(self):
        album = Album.objects.create(title='Кинохроника')
        item = FondItem.objects.create(title='Фильм', video_file='fond/videos/film.webm')
        clip = Media.objects.create(album=album, fond_item=item, media_type='video',
                                    video_file='gallery/videos/clip.webm')
        self.assertContains(self.client.get(album.get_absolute_url()), clip.video_file.url)
        response = self.client.get(item.get_absolute_url())
        self.assertContains(response, item.video_file.url)
        self.assertContains(response, clip.video_file.url)
        clip.published = False
        clip.save()
        self.assertNotContains(self.client.get(item.get_absolute_url()), clip.video_file.url)

    def test_building_photo_fallback_uses_published_images(self):
        album = Album.objects.create(title='Фотографии')
        building = Building.objects.create(name='Здание', slug='building')
        draft = Media.objects.create(album=album, image='gallery/photos/draft.jpg', published=False)
        video = Media.objects.create(album=album, media_type='video', video_file='gallery/videos/film.webm')
        building.photos.add(draft, video)
        self.assertContains(self.client.get(building.get_absolute_url()), 'buildingPhotoFallback')
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            draft.published = True
            draft.image = SimpleUploadedFile('visible.webp', (settings.BASE_DIR / 'static/img/logo-small.webp').read_bytes())
            draft.save()
            self.assertContains(self.client.get(building.get_absolute_url()), draft.image.url)

    def test_map_does_not_process_photos_for_hidden_sidebar(self):
        MapSettings.get()
        album = Album.objects.create(title='Archive')
        for i in range(4):
            building = Building.objects.create(name=f'Building {i}', slug=f'block-{i}', main_image=f'main-{i}.jpg')
            building.photos.add(Media.objects.create(album=album, image=f'photo-{i}.jpg'))
        Building.objects.create(name='Hidden', slug='draft-block', published=False)
        with patch('museum.templatetags.thumbnails.thumbnail_url') as thumb, self.assertNumQueries(5):
            response = self.client.get(reverse('mapblock:map'))
        thumb.assert_not_called()
        self.assertNotContains(response, 'draft-block')
        self.assertContains(response, building.get_absolute_url())
        self.assertContains(response, 'map-years')

    def test_disabled_slideshow_renders_only_the_first_active_background(self):
        HomeBackground.objects.create(order=1, active=False, image='hidden.webp')
        HomeBackground.objects.create(order=2, image='first.webp')
        HomeBackground.objects.create(order=3, image='second.webp')
        with patch('museum.views.thumbnail_url', side_effect=lambda img, size: img.url) as render:
            self.assertEqual(self.client.get('/').context['home_background_urls'], ['/media/first.webp'])
            render.assert_called_once()
            HomeBackgroundSettings.objects.update_or_create(pk=1, defaults={'enabled': True})
            self.assertEqual(self.client.get('/').context['home_background_urls'],
                             ['/media/first.webp', '/media/second.webp'])

    def test_list_queries_stay_bounded_with_related_records(self):
        period = FundPeriod.objects.first()
        fund = Fund.objects.create(name='Archive', code='100', period=period)
        inventory = Inventory.objects.create(fund=fund, number='1', name='Records')
        case = ArchiveCase.objects.create(inventory=inventory, number='2', title='Case')
        category = LibraryCategory.objects.create(slug='research', title='Research')
        album = Album.objects.create(title='Video')
        for i in range(6):
            item = FondItem.objects.create(title=f'Item {i}', archive_case=case, period=period)
            Media.objects.create(album=album, fond_item=item, media_type='video', video_file='film.webm')
            LibraryItem.objects.create(category=category, title=f'Book {i}', file='book.pdf')
            StaffMember.objects.create(last_name=f'Name {i}', first_name='First', biography='Life')
        for path in ('/fond/', '/staff/', '/library/', case.get_absolute_url(), album.get_absolute_url()):
            with self.subTest(path=path), self.assertNumQueries(4):
                self.assertEqual(self.client.get(path).status_code, 200)
        with self.assertNumQueries(6):
            self.assertContains(self.client.get(item.get_absolute_url()), '1-2')
        self.assertContains(self.client.get(album.get_absolute_url()), item.get_absolute_url())
        item.published = False
        item.save()
        self.assertNotContains(self.client.get(album.get_absolute_url()), item.get_absolute_url())


class EditorTests(TestCase):
    def setUp(self):
        self.editor = get_user_model().objects.create_user('editor', is_staff=True)
        self.editor.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='museum', codename__in=['add_sitepage', 'change_sitepage']
        ))
        self.client.force_login(self.editor)
        self.visitor = Client()

    def test_page_create_edit_and_hide(self):
        data = {'title': 'Память', 'body': 'История цеха', 'menu_label': 'Экскурсии',
                'order': 125, 'published': 'on', '_save': '1'}
        response = self.client.post(reverse('admin:museum_sitepage_add'), data)
        self.assertEqual(response.status_code, 302)
        page = SitePage.objects.get(title=data['title'])
        self.assertContains(self.visitor.get('/'), 'Экскурсии')
        self.assertContains(self.visitor.get(page.get_absolute_url()), data['body'])
        edit_url = reverse('admin:museum_sitepage_change', args=[page.pk])
        data['body'] = 'История предприятия'
        self.client.post(edit_url, data)
        self.assertContains(self.visitor.get(page.get_absolute_url()), data['body'])
        data.pop('published')
        self.client.post(edit_url, data)
        self.assertNotContains(self.visitor.get('/'), 'Экскурсии')
        self.assertEqual(self.visitor.get(page.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(page.get_absolute_url()).status_code, 200)

    def test_staff_breadcrumb_follows_saved_name(self):
        self.editor.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='staff', codename__in=['add_staffmember', 'change_staffmember']
        ))
        directory = reverse('staff:list')
        label = SitePage.objects.get(route='staff:list').menu_label
        self.assertContains(self.visitor.get(directory), f'<span class="site-breadcrumb">{label}</span>')
        data = {'last_name': 'Громова', 'first_name': 'Анна', 'published': 'on'}
        self.assertEqual(self.client.post(reverse('admin:staff_staffmember_add'), data).status_code, 302)
        member = StaffMember.objects.get(last_name='Громова')
        for patronymic in ('', 'Ивановна'):
            if patronymic:
                data['patronymic'] = patronymic
                change = reverse('admin:staff_staffmember_change', args=[member.pk])
                self.assertEqual(self.client.post(change, data).status_code, 302)
                member.refresh_from_db()
            self.assertContains(
                self.visitor.get(member.get_absolute_url()),
                f'<a href="{directory}">{label}</a> &gt;&gt;&gt; '
                f'<span class="breadcrumb-name">{member.full_name}</span>',
            )

    def test_editor_search_respects_permissions(self):
        page = SitePage.objects.create(title='Архив завода')
        StaffMember.objects.create(last_name='Архивов', first_name='Иван')
        result = self.client.get(reverse('admin:museum_search'), {'q': 'архив'}).json()
        self.assertIn(page.title, [row['label'] for row in result['results']])
        self.assertNotIn('Архивов Иван', [row['label'] for row in result['results']])

    def test_history_preview_shows_only_current_draft_without_saving(self):
        self.editor.user_permissions.add(*Permission.objects.filter(
            content_type__app_label='history', codename__in=['add_historytextblock', 'change_historytextblock']
        ))
        HistoryTextBlock.objects.create(title='Другая запись', text='Скрытый черновик', published=False)
        block = HistoryTextBlock(title='Заметка', text='Проверка ленты', top_percent=83.25)
        data = model_to_dict(block, exclude=['id', 'published'])
        url = reverse('admin:live_preview', args=['history', 'historytextblock'])
        response = self.client.post(url, data)
        self.assertContains(response, block.text)
        self.assertNotContains(response, 'Скрытый черновик')
        self.assertFalse(HistoryTextBlock.objects.filter(title=block.title).exists())
        self.assertNotContains(self.visitor.get(reverse('history')), block.text)

        create = reverse('admin:history_historytextblock_add')
        self.assertContains(self.client.get(create), 'id="ht-mobile-text"')
        data['published'] = 'on'
        self.assertEqual(self.client.post(create, data).status_code, 302)
        block = HistoryTextBlock.objects.get(title=block.title)
        public = self.visitor.get(reverse('history'))
        self.assertContains(public, f'data-block-id="{block.pk}"')
        self.assertContains(public, 'top:83.25%')
        self.assertContains(public, block.text)
        self.assertNotContains(public, 'id="ht-editor"')

        change = reverse('admin:history_historytextblock_change', args=[block.pk])
        self.assertContains(self.client.get(change), 'id="ht-editor"')
        data.update(text='Новая строка', top_percent=51.5)
        self.assertEqual(self.client.post(change, data).status_code, 302)
        public = self.visitor.get(reverse('history'))
        self.assertContains(public, 'top:51.5%')
        self.assertContains(public, data['text'])
        self.assertNotContains(public, block.text)

    def test_item_list_queries_do_not_grow_per_row(self):
        self.client.force_login(get_user_model().objects.create_superuser('manager'))
        url = reverse('admin:fond_fonditem_changelist')
        period = FundPeriod.objects.first()
        fund = Fund.objects.create(code='1', name='Фонд', period=period)
        item = FondItem.objects.create(title='Снимки', fund=fund, period=period)
        album = Album.objects.create(title='Альбом')
        for i in range(3):
            Media.objects.create(album=album, fond_item=item)
        for surname in ('Белов', 'Сидоров'):
            item.linked_staff.add(StaffMember.objects.create(last_name=surname, first_name='Иван'))
        self.client.get(url)
        with CaptureQueriesContext(connection) as single:
            response = self.client.get(url)
        row = response.context['cl'].result_list[0]
        self.assertEqual((row.photo_total, row.staff_total), (3, 2))
        FondItem.objects.bulk_create([
            FondItem(title=str(i), fund=fund, period=period) for i in range(10)
        ])
        with CaptureQueriesContext(connection) as multiple:
            response = self.client.get(url)
        self.assertEqual(response.context['cl'].result_count, 11)
        self.assertEqual(len(single), len(multiple))

    def test_custom_menu_respects_editor_order_and_long_captions(self):
        self.assertContains(self.visitor.get('/'), '<nav class="site-nav"')
        page = SitePage.objects.get(route='about:page')
        page.order = 1
        page.menu_label = 'О музее и его сотрудниках'
        page.save()
        response = self.visitor.get('/')
        self.assertContains(response, '<nav class="site-nav site-nav--flex"')
        self.assertEqual(response.context['site_menu'][0].caption, page.menu_label)
        self.assertContains(response, page.menu_label)

    def test_section_breadcrumb_shows_only_the_editable_label(self):
        for route in ('home', 'history', 'mapblock:map'):
            page = SitePage.objects.get(route=route)
            for caption in (page.menu_label, 'Новая подпись', ''):
                with self.subTest(route=route, caption=caption):
                    page.menu_label = caption
                    page.save()
                    self.assertContains(
                        self.visitor.get(reverse(route)),
                        f'<span class="site-breadcrumb">{caption or page.title}</span>',
                    )

    def test_fund_period_updates_while_links_stay_valid(self):
        period = FundPeriod.objects.create(value='early', label='Первые годы', years='1900-1910')
        item = FondItem.objects.create(title='Документ', period=period)
        url = reverse('fond:catalog') + '?period=early'
        self.assertContains(self.visitor.get(url), item.get_absolute_url())
        period.years = '1901-1911'
        period.save()
        self.assertContains(self.visitor.get(url), '1901-1911')
