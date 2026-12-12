"""Load the site's content from a seed exported by the frontend.

    python manage.py import_portfolio                 # portfolio/seed/portfolio.json
    python manage.py import_portfolio --replace       # wipe portfolio content first, then import
    python manage.py import_portfolio --seed other.json

The seed is written by the frontend's ``scripts/cms/export-seed.ts``. Images referenced in it are read from
``<seed dir>/media/<path>`` and go through the image library's normal processing (WebP, resized, metadata
stripped). Everything runs in one transaction: a failed import changes nothing.
"""

import calendar
import json
import re
from datetime import date, datetime, time
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from blog.models import Category, Post, Tag
from core.models import Education, Image, SiteProfile, SkillGroup, SocialLink
from portfolio import models as pm
from portfolio.revalidate import request_revalidation, suppressed

DEFAULT_SEED = Path(__file__).resolve().parents[2] / 'seed' / 'portfolio.json'
MONTHS = {name: number for number, name in enumerate(calendar.month_name) if name}

PORTFOLIO_MODELS = [
    pm.Section, pm.Page, pm.Stat, pm.FeatureCard, pm.Programme, pm.Pillar, pm.Organisation, pm.Testimonial,
    pm.Role, pm.Event, pm.TimelineEntry, pm.StoryChapter, pm.Bio, pm.PrivacySection, pm.PostOrigin,
]


class Command(BaseCommand):
    help = 'Import the site content from the frontend seed (portfolio/seed/portfolio.json).'

    def add_arguments(self, parser):
        parser.add_argument('--seed', default=str(DEFAULT_SEED), help='Path to portfolio.json.')
        parser.add_argument('--replace', action='store_true',
                            help='Delete existing portfolio content, education, skills and posts with the same '
                                 'addresses before importing.')

    def handle(self, *args, **options):
        seed_path = Path(options['seed']).resolve()
        if not seed_path.exists():
            raise CommandError(f'Seed not found: {seed_path}')
        self.media_dir = seed_path.parent / 'media'
        self.seed = json.loads(seed_path.read_text())
        self.images = {}

        if pm.Section.objects.exists() and not options['replace']:
            raise CommandError('Content already exists. Re-run with --replace to overwrite it.')

        with suppressed(), transaction.atomic():
            if options['replace']:
                self.clear()
            self.import_profile()
            self.import_lists()
            self.import_about()
            self.import_posts()
        request_revalidation('content imported')

        counts = ', '.join(f'{m._meta.verbose_name_plural}: {m.objects.count()}' for m in PORTFOLIO_MODELS)
        self.stdout.write(self.style.SUCCESS(f'Imported. {counts}. Images: {len(self.images)}. '
                                             f'Posts: {Post.objects.count()}.'))

    # --- helpers -------------------------------------------------------------------------------------------

    def clear(self):
        for model in PORTFOLIO_MODELS:
            model.objects.all().delete()
        Education.objects.all().delete()
        SkillGroup.objects.all().delete()
        Post.objects.filter(slug__in=[p['slug'] for p in self.seed['posts']]).delete()

    def image(self, ref):
        """A library Image for a seed image reference, uploaded once per source path."""
        if not ref:
            return None
        path = ref['path']
        if path not in self.images:
            source = self.media_dir / path.lstrip('/')
            if not source.exists():
                raise CommandError(f'Image file missing from the seed: {source}')
            existing = Image.objects.filter(alt=ref['alt']).first()
            if existing:
                self.images[path] = existing
            else:
                with source.open('rb') as handle:
                    img = Image(alt=ref['alt'][:200])
                    img.file = File(handle, name=source.name)
                    img.save()
                self.images[path] = img
        return self.images[path]

    def image_fields(self, ref):
        return {'image': self.image(ref), 'image_position': (ref or {}).get('position', '')}

    @staticmethod
    def lines(items):
        return '\n'.join(items or [])

    @staticmethod
    def paragraphs(items):
        return '\n\n'.join(items or [])

    @staticmethod
    def link(value, key):
        return (value or {}).get(key, '')

    # --- importers -----------------------------------------------------------------------------------------

    def import_profile(self):
        data, details = self.seed['profile'], self.seed['details']
        profile = SiteProfile.load()
        profile.name = data['name']
        profile.role = data['role']
        profile.tagline = data['tagline'][:300]
        profile.meta_description = data['metaDescription'][:300]
        profile.email = data['email'] or ''
        profile.location = data['location']
        profile.save()
        profile.social_links.all().delete()
        for order, link in enumerate(data['social']):
            SocialLink.objects.create(profile=profile, label=link['label'], url=link['url'], order=order)

        site = pm.SiteDetails.load()
        site.monogram = details['monogram']
        site.locality = details['locality']
        site.country = details['country']
        site.work_email = details['workEmail'] or ''
        site.phone = details['phone'] or ''
        site.roles = self.lines(details['roles'])
        site.knows_about = self.lines(details['knowsAbout'])
        site.languages = self.lines(details['languages'])
        site.alumni_of = details['alumniOf']
        site.hero_title = details['heroTitle']
        site.hero_desktop = self.image(details['heroDesktop'])
        site.hero_desktop_position = (details['heroDesktop'] or {}).get('position', '')
        site.hero_mobile = self.image(details['heroMobile'])
        site.hero_mobile_position = (details['heroMobile'] or {}).get('position', '')
        site.save()

        for page in self.seed['pages']:
            pm.Page.objects.create(key=page['key'], label=page['label'], seo_title=page['title'],
                                   seo_description=page['description'], updated=date.fromisoformat(page['updated']))

        for s in self.seed['sections']:
            accent = s.get('accentLine')
            pm.Section.objects.create(
                key=s['key'], note=s.get('note', ''), eyebrow=s.get('eyebrow', ''),
                heading=self.lines(s.get('heading')),
                accent_line=None if accent is None else accent + 1,  # admin counts from 1
                intro=s.get('intro', ''), body=s.get('body', ''),
                cta_label=self.link(s.get('cta'), 'label'), cta_href=self.link(s.get('cta'), 'href'),
                secondary_label=self.link(s.get('secondary'), 'label'),
                secondary_href=self.link(s.get('secondary'), 'href'),
                **self.image_fields(s.get('image')),
            )

    def import_lists(self):
        seed = self.seed
        for order, s in enumerate(seed['stats']):
            pm.Stat.objects.create(order=order, value=s['value'], label=s['label'])
        for order, c in enumerate(seed['featureCards']):
            pm.FeatureCard.objects.create(
                order=order, category=c['category'], title=c['title'], body=c['body'],
                primary_label=self.link(c['primary'], 'label'), primary_href=self.link(c['primary'], 'href'),
                secondary_label=self.link(c['secondary'], 'label'), secondary_href=self.link(c['secondary'], 'href'),
                **self.image_fields(c['image']))
        for order, p in enumerate(seed['programmes']):
            pm.Programme.objects.create(order=order, figure=p['figure'], figure_label=p['figureLabel'], name=p['name'],
                                        role=p['role'], line=p['line'], href=p['href'], featured=p['featured'])
        for order, p in enumerate(seed['pillars']):
            pm.Pillar.objects.create(order=order, group=p['group'], title=p['title'], body=p['body'])
        for order, o in enumerate(seed['organisations']):
            pm.Organisation.objects.create(order=order, name=o['name'], role=o['role'], dates=o['dates'],
                                           kind=o['kind'], href=o['href'] or '', in_footer=o['inFooter'])
        for order, t in enumerate(seed['testimonials']):
            pm.Testimonial.objects.create(order=order, quote=t['quote'], name=t['name'], role=t['role'],
                                          organisation=t['organisation'] or '')
        for r in seed['roles']:
            pm.Role.objects.create(
                section=r['section'], order=r['order'], anchor=r['anchor'], organisation=r['organisation'],
                role=r['role'], dates=r['dates'], about=r['about'], points=self.lines(r['points']),
                link_label=self.link(r['link'], 'label'), link_href=self.link(r['link'], 'href'),
                **self.image_fields(r['image']))
        for order, e in enumerate(seed['events']):
            pm.Event.objects.create(order=order, name=e['name'], role=e['role'], description=e['description'],
                                    date=e['date'], location=e['location'], **self.image_fields(e['image']))
        for order, t in enumerate(seed['timeline']):
            pm.TimelineEntry.objects.create(order=order, year=t['year'], beats=self.lines(t['beats']))
        for order, c in enumerate(seed['chapters']):
            pm.StoryChapter.objects.create(order=order, anchor=c['anchor'], eyebrow=c['eyebrow'], title=c['title'],
                                           text=self.paragraphs(c['paragraphs']), **self.image_fields(c['image']))
        for order, b in enumerate(seed['bios']):
            pm.Bio.objects.create(order=order, label=b['label'], text=b['text'])
        for order, s in enumerate(seed['privacy']):
            pm.PrivacySection.objects.create(order=order, anchor=s['anchor'], title=s['title'],
                                             text=self.paragraphs(s['paragraphs']))

    def import_about(self):
        edu = self.seed['education']
        match = re.match(r'(\w+) (\d{4}) to (\w+) (\d{4})', edu['dates'])
        if match:
            start_month, start_year, end_month, end_year = match.groups()
            period = {'start_month': MONTHS.get(start_month), 'start_year': int(start_year),
                      'end_month': MONTHS.get(end_month), 'end_year': int(end_year)}
        else:
            period = {'start_year': timezone.now().year}
        Education.objects.create(title=edu['degree'], organization=edu['institution'], details=edu['result'],
                                 **period)
        for order, group in enumerate(self.seed['skills']):
            SkillGroup.objects.create(order=order, name=group['name'][:50], items=', '.join(group['items'])[:300])

    def import_posts(self):
        tz = timezone.get_current_timezone()
        for data in self.seed['posts']:
            body = re.sub(r'\{\{image:([^}]+)\}\}',
                          lambda m: self.image({'path': m.group(1), 'alt': self._alt_for(data, m.group(1))}).file.url,
                          data['body'])
            category = None
            if data['category']:
                category, _ = Category.objects.get_or_create(
                    slug=slugify(data['category']), defaults={'name': data['category']})
            published = timezone.make_aware(datetime.combine(date.fromisoformat(data['date']), time(9)), tz)
            post = Post(
                title=data['title'], slug=data['slug'], excerpt=data['excerpt'][:300], body=body,
                category=category, published_at=published,
                status=Post.Status.DRAFT if data['draft'] else Post.Status.PUBLISHED,
                updated_at=(timezone.make_aware(datetime.combine(date.fromisoformat(data['updated']), time(9)), tz)
                            if data['updated'] else None),
            )
            if data['cover']:
                source = self.media_dir / data['cover']['path'].lstrip('/')
                with source.open('rb') as handle:
                    post.cover = File(handle, name=source.name)
                    post.cover_alt = data['cover']['alt'][:200]
                    post.save()
            else:
                post.save()
            for name in data['tags']:
                tag, _ = Tag.objects.get_or_create(slug=slugify(name)[:40], defaults={'name': name[:40]})
                post.tags.add(tag)
            if data['origin']:
                pm.PostOrigin.objects.create(post=post, publication=data['origin']['publication'],
                                             organisation=data['origin'].get('organisation', ''),
                                             note=data['origin'].get('note', ''))

    @staticmethod
    def _alt_for(post, path):
        """The alt text written next to an inline image in the Markdown body."""
        match = re.search(r'!\[([^\]]*)\]\(\{\{image:' + re.escape(path) + r'\}\}\)', post['body'])
        return match.group(1) if match else post['title']
