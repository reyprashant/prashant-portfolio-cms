"""Tests for the frontend API, the seed import, headless mode and revalidation.

The bundle tests check the JSON contract the Next.js frontend relies on (documentation/API.md). Upstream's own
tests are untouched; two of them need PostgreSQL full-text search and fail on SQLite.
"""

import json
import shutil
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from blog.models import Post
from contact.models import ContactSubmission
from portfolio import models as pm

MEDIA = tempfile.mkdtemp(prefix='cms-test-media-')

# Independent of the local .env: no HTTPS redirect, and plain static files so admin pages render without
# collectstatic (the same override upstream's projects tests use).
TEST_SETTINGS = dict(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    },
)


@override_settings(MEDIA_ROOT=MEDIA, CMS_PUBLIC_URL='https://cms.example.com', HEADLESS=False, **TEST_SETTINGS)
class SeededTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('import_portfolio', verbosity=0)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)


class ImportTests(SeededTestCase):
    def test_every_list_is_filled(self):
        for model in (pm.Section, pm.Page, pm.Stat, pm.FeatureCard, pm.Programme, pm.Organisation, pm.Role,
                      pm.Event, pm.TimelineEntry, pm.StoryChapter, pm.Bio, pm.PrivacySection):
            self.assertTrue(model.objects.exists(), model.__name__)
        self.assertEqual(Post.objects.published().count(), 2)

    def test_second_import_needs_replace(self):
        from django.core.management.base import CommandError

        with self.assertRaises(CommandError):
            call_command('import_portfolio', verbosity=0)
        call_command('import_portfolio', '--replace', verbosity=0)
        self.assertEqual(pm.Page.objects.count(), 7)

    def test_post_images_point_at_the_library(self):
        post = Post.objects.get(slug='quantum-computing-dawn-of-new-era')
        self.assertNotIn('{{image:', post.body)
        self.assertIn('/media/library/', post.body_html)


class ContentApiTests(SeededTestCase):
    def bundle(self):
        response = self.client.get('/api/v1/content/')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_top_level_shape(self):
        data = self.bundle()
        for key in ('site', 'pages', 'home', 'work', 'community', 'about', 'blog', 'contact', 'privacy', 'notFound'):
            self.assertIn(key, data)
        self.assertEqual(set(data['pages']), {'home', 'about', 'work', 'community', 'blog', 'contact', 'privacy'})

    def test_images_are_absolute_image_assets(self):
        hero = self.bundle()['home']['hero']
        for key in ('imageDesktop', 'imageMobile'):
            self.assertTrue(hero[key]['src'].startswith('https://cms.example.com/media/'))
            self.assertEqual(set(hero[key]) - {'position'}, {'src', 'alt', 'width', 'height'})

    def test_accent_line_is_zero_based(self):
        section = pm.Section.objects.get(key='work.hero')
        self.assertEqual(self.bundle()['work']['hero']['accentLine'], section.accent_line - 1)

    def test_hidden_items_are_left_out(self):
        event = pm.Event.objects.first()
        event.is_visible = False
        event.save()
        names = [e['name'] for e in self.bundle()['community']['events']['items']]
        self.assertNotIn(event.name, names)

    def test_drafts_are_not_published(self):
        Post.objects.filter(slug='quantum-computing-dawn-of-new-era').update(status=Post.Status.DRAFT)
        slugs = [p['slug'] for p in self.bundle()['blog']['posts']]
        self.assertEqual(slugs, ['in-trying-to-lead-i-learned-to-be-led'])
        self.assertEqual(self.client.get('/api/v1/posts/quantum-computing-dawn-of-new-era/').status_code, 404)

    def test_post_detail_has_absolute_html_and_origin(self):
        data = self.client.get('/api/v1/posts/quantum-computing-dawn-of-new-era/').json()
        self.assertIn('src="https://cms.example.com/media/library/', data['html'])
        self.assertEqual(data['originallyPublished']['publication'], "CFC Pokhara's Periodical")
        self.assertTrue(data['readingMinutes'] >= 1)


@override_settings(CMS_API_TOKEN='secret-token', **TEST_SETTINGS)
class ContactApiTests(TestCase):
    url = '/api/v1/contact/'
    message = {'name': 'Asha', 'email': 'asha@example.com', 'organisation': 'NIC', 'topic': 'Mentorship',
               'message': 'Hello', 'clientIp': '10.0.0.1'}

    def post(self, body, token='secret-token'):
        headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'} if token else {}
        return self.client.post(self.url, json.dumps(body), content_type='application/json', **headers)

    def test_requires_token(self):
        self.assertEqual(self.post(self.message, token='').status_code, 401)
        self.assertEqual(self.post(self.message, token='wrong').status_code, 401)
        self.assertFalse(ContactSubmission.objects.exists())

    def test_stores_message_without_the_address(self):
        self.assertEqual(self.post(self.message).status_code, 201)
        saved = ContactSubmission.objects.get()
        self.assertEqual(saved.subject, 'Mentorship')
        self.assertIn('Organisation: NIC', saved.message)
        self.assertNotIn('10.0.0.1', saved.ip_hash)

    def test_validates_and_rate_limits(self):
        self.assertEqual(self.post({**self.message, 'email': 'nope'}).status_code, 400)
        for _ in range(5):
            self.assertEqual(self.post(self.message).status_code, 201)
        self.assertEqual(self.post(self.message).status_code, 429)


@override_settings(HEADLESS=True, FRONTEND_URL='https://prashantadhikari.com', **TEST_SETTINGS)
class HeadlessTests(TestCase):
    def test_public_pages_redirect_to_the_frontend(self):
        response = self.client.get('/blog/?page=2')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], 'https://prashantadhikari.com/blog/?page=2')

    def test_cms_paths_stay(self):
        self.assertEqual(self.client.get('/api/v1/health/').status_code, 200)
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)

    def test_robots_blocks_the_cms_host(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response.content, b'User-agent: *\nDisallow: /\n')


@override_settings(FRONTEND_REVALIDATE_URL='https://prashantadhikari.com/api/revalidate',
                   FRONTEND_REVALIDATE_SECRET='s3cret', **TEST_SETTINGS)
class RevalidationTests(TestCase):
    def test_saving_content_calls_the_frontend_after_commit(self):
        with mock.patch('portfolio.revalidate._post') as post, \
                self.captureOnCommitCallbacks(execute=True), \
                mock.patch('threading.Thread') as thread:
            thread.side_effect = lambda target, args, daemon: mock.Mock(start=lambda: target(*args))
            pm.Stat.objects.create(value='1', label='test')
        post.assert_called_once()
        self.assertEqual(post.call_args.args[:2], ('https://prashantadhikari.com/api/revalidate', 's3cret'))


@override_settings(MEDIA_ROOT=MEDIA, **TEST_SETTINGS)
class AdminTests(SeededTestCase):
    def setUp(self):
        user = get_user_model().objects.create_superuser('admin', 'admin@example.com', 'pw')
        self.client.force_login(user)

    def test_every_portfolio_screen_loads(self):
        for name in ('section', 'page', 'stat', 'featurecard', 'programme', 'pillar', 'organisation',
                     'testimonial', 'role', 'event', 'timelineentry', 'storychapter', 'bio', 'privacysection'):
            self.assertEqual(self.client.get(f'/admin/portfolio/{name}/').status_code, 200, name)
        section = pm.Section.objects.first()
        self.assertEqual(self.client.get(f'/admin/portfolio/section/{section.pk}/change/').status_code, 200)
        self.assertEqual(self.client.get('/admin/core/siteprofile/1/change/').status_code, 200)
        post = Post.objects.first()
        self.assertEqual(self.client.get(f'/admin/blog/post/{post.pk}/change/').status_code, 200)

    def test_unused_upstream_screens_are_hidden(self):
        self.assertEqual(self.client.get('/admin/projects/project/').status_code, 404)


@override_settings(ADMIN_PASSWORD_HINT='nickname@namefavno', ADMIN_HINT_AFTER=3, ADMIN_LOCKOUT_FAILURES=5,
                   ADMIN_LOCKOUT_MINUTES=15, **TEST_SETTINGS)
class AdminLoginTests(TestCase):
    url = '/admin/login/?next=/admin/'

    def setUp(self):
        get_user_model().objects.create_superuser('prashant', 'p@example.com', 'right-password')

    def attempt(self, password):
        return self.client.post(self.url, {'username': 'prashant', 'password': password})

    def test_hint_appears_only_after_repeated_failures(self):
        self.assertNotContains(self.attempt('wrong'), 'nickname@namefavno')
        self.assertNotContains(self.attempt('wrong'), 'nickname@namefavno')
        self.assertContains(self.attempt('wrong'), 'Password hint: <strong>nickname@namefavno</strong>', html=False)
        # The count belongs to the connection, so reloading the page keeps the hint.
        self.assertContains(self.client.get('/admin/login/'), 'nickname@namefavno')
        # Another connection sees no hint.
        self.assertNotContains(self.client.get('/admin/login/', REMOTE_ADDR='10.9.9.9'), 'nickname')

    def test_lockout_blocks_even_the_right_password(self):
        for _ in range(5):
            self.attempt('wrong')
        response = self.attempt('right-password')
        self.assertEqual(response.status_code, 429)
        self.assertContains(response, 'Too many failed sign-in attempts', status_code=429)

    def test_success_clears_the_count_and_opens_the_dashboard(self):
        self.attempt('wrong')
        response = self.attempt('right-password')
        self.assertEqual(response.status_code, 302)
        from portfolio.models import FailedLogin
        self.assertFalse(FailedLogin.objects.exists())
        dashboard = self.client.get('/admin/')
        self.assertContains(dashboard, 'Your website pages')


@override_settings(MEDIA_ROOT=MEDIA, **TEST_SETTINGS)
class EditorExperienceTests(SeededTestCase):
    """The non-technical editing flow: dashboard, page editor, return to page after Save."""

    def setUp(self):
        user = get_user_model().objects.create_superuser('prashant', 'p@example.com', 'pw', first_name='Prashant')
        self.client.force_login(user)

    def test_dashboard_shows_kpis_pages_and_attention(self):
        response = self.client.get('/admin/')
        for text in ('Hello, Prashant.', 'Published blog posts', 'Unread messages', 'Content items', 'Images',
                     'Home page', 'Community page', 'Needs your attention', 'Quick actions'):
            self.assertContains(response, text)

    def test_every_page_editor_renders_its_blocks(self):
        from portfolio.page_map import PAGES

        for key, page in PAGES.items():
            response = self.client.get(f'/admin/pages/{key}/')
            self.assertEqual(response.status_code, 200, key)
            for block in page['blocks']:
                self.assertContains(response, f'id="{block["id"]}"', msg_prefix=key)
        self.assertEqual(self.client.get('/admin/pages/nope/').status_code, 404)

    def test_page_editor_shows_live_content_with_edit_links(self):
        response = self.client.get('/admin/pages/community/')
        self.assertContains(response, 'CodeFest 2026')
        event = pm.Event.objects.get(name='CodeFest 2026')
        self.assertContains(response, f'/admin/portfolio/event/{event.pk}/change/?next=')
        self.assertContains(response, '/admin/portfolio/role/add/?section=community_current')

    def test_save_returns_to_the_block(self):
        event = pm.Event.objects.get(name='CodeFest 2026')
        back = '/admin/pages/community/#community.events'
        url = f'/admin/portfolio/event/{event.pk}/change/?next=' + back.replace('#', '%23')
        form = {'name': 'CodeFest 2026', 'role': event.role, 'description': 'Updated.', 'date': '', 'location': '',
                'image': '', 'image_position': '', 'is_visible': 'on', 'order': event.order, '_save': 'Save'}
        response = self.client.post(url, form)
        self.assertEqual(response.status_code, 302, getattr(response, 'context_data', {}) and
                         response.context_data.get('adminform') and response.context_data['adminform'].form.errors)
        self.assertEqual(response['Location'], back)
        event.refresh_from_db()
        self.assertEqual(event.description, 'Updated.')

    def test_next_must_stay_on_this_site(self):
        event = pm.Event.objects.first()
        url = f'/admin/portfolio/event/{event.pk}/change/?next=https://evil.example.com/'
        form = {'name': event.name, 'role': event.role, 'description': event.description, 'date': '',
                'location': '', 'image': '', 'image_position': '', 'is_visible': 'on', 'order': event.order,
                '_save': 'Save'}
        response = self.client.post(url, form)
        self.assertNotEqual(response.get('Location'), 'https://evil.example.com/')

    def test_sidebar_go_links(self):
        self.assertEqual(self.client.get('/admin/go/edit/')['Location'], '/?edit=1')
        self.assertEqual(self.client.get('/admin/go/website/')['Location'], '/')
