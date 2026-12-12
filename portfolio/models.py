"""Content models for the prashantadhikari.com frontend (Next.js).

The upstream apps already hold the profile (core.SiteProfile with its social
links), the image library (core.Image), education and skill groups, blog posts
and contact messages. This app adds everything else the frontend shows, so the
whole site is editable in the admin.

Conventions used by every model here:

* ``order``: lower numbers come first. Edit it straight from the list page.
* ``is_visible``: untick to hide an item without deleting it.
* "Lines" fields: one entry per line (bullet points, heading lines, beats).
* Images point at the image library, so uploads are converted to WebP,
  resized and stripped of camera data once, and reused anywhere.

The API (``api`` app) turns these rows into the JSON shapes the frontend's
TypeScript types expect; see documentation/API.md.
"""

from django.core.exceptions import ValidationError
from django.db import models

from core.models import Image, SiteProfile


def lines(text):
    """Non-empty, stripped lines of a multi-line field."""
    return [line.strip() for line in (text or '').splitlines() if line.strip()]


def paragraphs(text):
    """Paragraphs separated by a blank line."""
    return [p.strip() for p in (text or '').replace('\r\n', '\n').split('\n\n') if p.strip()]


class Ordered(models.Model):
    order = models.PositiveSmallIntegerField(default=0, help_text='Lower numbers come first.')
    is_visible = models.BooleanField('visible', default=True, help_text='Untick to hide without deleting.')

    class Meta:
        abstract = True
        ordering = ['order', 'id']


class ImageRef(models.Model):
    """An optional image from the library, with art direction."""

    image = models.ForeignKey(
        Image, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
        verbose_name='picture',
        help_text='Choose a picture from the image library, or upload a new one with the + button.',
    )
    image_position = models.CharField(
        'picture crop', max_length=20, blank=True,
        help_text='Optional. Which part of the photo stays in view: "50% 20%" keeps the top, "50% 50%" the middle.',
    )

    class Meta:
        abstract = True


class SiteDetails(models.Model):
    """Everything about the site owner that core.SiteProfile does not cover. One row, edited inline on the profile."""

    profile = models.OneToOneField(SiteProfile, on_delete=models.CASCADE, related_name='details')
    monogram = models.CharField(max_length=4, default='PA', help_text='Letters in the logo mark and favicon.')
    locality = models.CharField(max_length=60, default='Pokhara', help_text='City, used in structured data.')
    country = models.CharField(max_length=60, default='Nepal')
    work_email = models.EmailField(blank=True, help_text='Shown on the contact page as "Work email".')
    phone = models.CharField(max_length=30, blank=True, help_text='Optional. Shown on the contact page when set.')
    roles = models.TextField(
        blank=True, help_text='Current roles, one per line, primary first, e.g. "Technical Project Manager, Diorite Innovation".',
    )
    knows_about = models.TextField(blank=True, help_text='Topics for search engines (Person.knowsAbout), one per line.')
    languages = models.TextField(blank=True, help_text='Languages you work in, one per line.')
    alumni_of = models.CharField('university', max_length=150, blank=True)
    hero_title = models.CharField(
        'home page H1', max_length=150, blank=True,
        help_text='The main heading for search engines, shown small above the tagline, '
                  'e.g. "Prashant Adhikari, Technical Project Manager and Tech Entrepreneur".',
    )
    hero_desktop = models.ForeignKey(
        Image, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
        verbose_name='hero photo (desktop)', help_text='Roughly square crop, face right of centre.',
    )
    hero_desktop_position = models.CharField(max_length=20, blank=True, default='50% 20%')
    hero_mobile = models.ForeignKey(
        Image, null=True, blank=True, on_delete=models.SET_NULL, related_name='+',
        verbose_name='hero photo (mobile)', help_text='Portrait 3:4 crop, face centred.',
    )
    hero_mobile_position = models.CharField(max_length=20, blank=True, default='50% 10%')

    class Meta:
        verbose_name = 'site details'
        verbose_name_plural = 'site details'

    def __str__(self):
        return 'Site details'

    @classmethod
    def load(cls):
        details, _ = cls.objects.get_or_create(profile=SiteProfile.load())
        return details


class Page(models.Model):
    """Search title, description and freshness of one page. One row per page, created by the import."""

    class Key(models.TextChoices):
        HOME = 'home', 'Home'
        ABOUT = 'about', 'About'
        WORK = 'work', 'Work'
        COMMUNITY = 'community', 'Community'
        BLOG = 'blog', 'Blog'
        CONTACT = 'contact', 'Contact'
        PRIVACY = 'privacy', 'Privacy'

    PATHS = {'home': '/', 'about': '/about', 'work': '/work', 'community': '/community', 'blog': '/blog',
             'contact': '/contact', 'privacy': '/privacy'}

    key = models.CharField(max_length=20, choices=Key.choices, unique=True)
    label = models.CharField(max_length=40, help_text='Short name used in breadcrumbs, e.g. "Work".')
    seo_title = models.CharField(
        'SEO title', max_length=70,
        help_text='The title in search results and browser tabs. Up to about 60 characters.',
    )
    seo_description = models.CharField(
        'search description', max_length=170,
        help_text='Shown under the title in search results: 140 to 160 characters, naming you and Pokhara.',
    )
    updated = models.DateField(help_text='When this page\'s content last really changed. Used in the sitemap.')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.get_key_display()

    @property
    def path(self):
        return self.PATHS[self.key]

    def clean(self):
        super().clean()
        if self.seo_description and not 140 <= len(self.seo_description) <= 160:
            raise ValidationError({'seo_description': f'{len(self.seo_description)} characters; aim for 140 to 160.'})


class Section(ImageRef):
    """The heading, intro and call to action of one section of the site.

    Sections are created by the import with fixed keys (the frontend asks for them by key), so they can be edited
    but not added or deleted. Fields a section does not use are simply ignored by the frontend.
    """

    key = models.CharField(max_length=60, unique=True, help_text='Where this text appears. Fixed.')
    eyebrow = models.CharField(max_length=120, blank=True, help_text='The small label above the heading.')
    heading = models.TextField(blank=True, help_text='The big heading, one line per line. Usually upper case.')
    accent_line = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text='Which heading line is orange: 1 for the first, 2 for the second. Empty: none.',
    )
    intro = models.TextField(blank=True, help_text='The paragraph under the heading.')
    body = models.TextField(blank=True, help_text='Extra text, where the section has some (e.g. programme dates).')
    cta_label = models.CharField('button text', max_length=60, blank=True)
    cta_href = models.CharField('button link', max_length=300, blank=True, help_text='"/contact" or a full https:// address.')
    secondary_label = models.CharField('second link text', max_length=60, blank=True)
    secondary_href = models.CharField('second link', max_length=300, blank=True)
    note = models.CharField(max_length=200, blank=True, editable=False, help_text='Where it appears, for editors.')

    class Meta:
        ordering = ['key']

    def __str__(self):
        return self.key

    @property
    def page(self):
        return self.key.split('.', 1)[0]


class Stat(Ordered):
    """A figure in the home page proof strip."""

    value = models.CharField('number', max_length=20, help_text='e.g. "150+"')
    label = models.CharField('what it counts', max_length=120)

    def __str__(self):
        return f'{self.value} {self.label}'

    class Meta(Ordered.Meta):
        pass


class FeatureCard(Ordered, ImageRef):
    """A card in the home page "What I do" section."""

    category = models.CharField(max_length=120, help_text='Small line above the title, e.g. "Founder and CEO · Since August 2026".')
    title = models.CharField(max_length=120)
    body = models.TextField()
    primary_label = models.CharField('button text', max_length=60)
    primary_href = models.CharField('button link', max_length=300, help_text='"/work#zenox" or a full https:// address.')
    secondary_label = models.CharField('second link text', max_length=60, blank=True)
    secondary_href = models.CharField('second link', max_length=300, blank=True)

    class Meta(Ordered.Meta):
        verbose_name = 'what I do card'

    def __str__(self):
        return self.title


class Programme(Ordered):
    """A row in the home page "numbers and programmes" list."""

    figure = models.CharField('big number', max_length=20, help_text='e.g. "1,500+" or "1st"')
    figure_label = models.CharField('word under the number', max_length=40, help_text='e.g. "people"')
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=150)
    line = models.TextField()
    href = models.CharField('links to', max_length=300, help_text='Where the row links, e.g. "/community#events".')
    featured = models.BooleanField(default=False, help_text='Shown as the large lead row. Use for one programme only.')

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.name


class Pillar(Ordered):
    """A numbered row: "How I work" on About and the three pillars on the home community band."""

    class Group(models.TextChoices):
        HOW_I_WORK = 'how_i_work', 'About: how I work'
        COMMUNITY = 'community', 'Home: community band'

    group = models.CharField(max_length=20, choices=Group.choices)
    title = models.CharField(max_length=120)
    body = models.TextField()

    class Meta(Ordered.Meta):
        ordering = ['group', 'order', 'id']

    def __str__(self):
        return self.title


class Organisation(Ordered, ImageRef):
    """An organisation founded, worked for, led or studied at: home page list, footer "Places"."""

    class Kind(models.TextChoices):
        FOUNDED = 'Founded'
        WORK = 'Work'
        COMMUNITY = 'Community'
        EDUCATION = 'Education'

    name = models.CharField(max_length=120)
    role = models.CharField(max_length=150)
    dates = models.CharField(max_length=60, blank=True, help_text='Free text, e.g. "2024 to 2025".')
    kind = models.CharField(max_length=20, choices=Kind.choices)
    href = models.URLField('website', blank=True)
    in_footer = models.BooleanField('in footer "Places"', default=False)

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.name


class Testimonial(Ordered, ImageRef):
    quote = models.TextField(help_text='Confirm the exact words with the person before publishing.')
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    organisation = models.CharField(max_length=120, blank=True)

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return f'{self.name}, {self.role}'


class Role(Ordered, ImageRef):
    """A role block on the Work or Community page."""

    class Placement(models.TextChoices):
        VENTURE = 'venture', 'Work: current ventures'
        EARLIER = 'earlier', 'Work: earlier roles'
        COMMUNITY_CURRENT = 'community_current', 'Community: current'
        COMMUNITY_PAST = 'community_past', 'Community: past'

    section = models.CharField(max_length=20, choices=Placement.choices)
    anchor = models.SlugField(
        max_length=40, blank=True,
        help_text='Optional link target, e.g. "zenox" makes /work#zenox. The header menu links to some of these.',
    )
    organisation = models.CharField(max_length=150)
    role = models.CharField(max_length=150)
    dates = models.CharField(max_length=80, blank=True, help_text='Free text, e.g. "August 2026 to present".')
    about = models.TextField(blank=True, help_text='One line about the organisation, shown before the points.')
    points = models.TextField(blank=True, help_text='What you did there, one per line.')
    link_label = models.CharField('link text', max_length=120, blank=True)
    link_href = models.URLField('link address', blank=True)

    class Meta(Ordered.Meta):
        ordering = ['section', 'order', 'id']

    def __str__(self):
        return f'{self.role}, {self.organisation}'


class Event(Ordered, ImageRef):
    """An event on the Community page. The first visible one is shown first: keep the latest at the top."""

    name = models.CharField(max_length=150)
    role = models.CharField(max_length=150)
    description = models.TextField()
    date = models.CharField(max_length=60, blank=True, help_text='Optional, free text.')
    location = models.CharField(max_length=120, blank=True)

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.name


class TimelineEntry(Ordered):
    year = models.CharField(max_length=10)
    beats = models.TextField(help_text='What happened that year, one per line.')

    class Meta(Ordered.Meta):
        verbose_name_plural = 'timeline entries'

    def __str__(self):
        return self.year


class StoryChapter(Ordered, ImageRef):
    """A chapter of the story on the About page."""

    anchor = models.SlugField(max_length=40, blank=True, help_text='Optional link target, e.g. "zenox" makes /about#zenox.')
    eyebrow = models.CharField(max_length=60, help_text='e.g. "2019 to 2021"')
    title = models.CharField(max_length=120)
    text = models.TextField(help_text='Paragraphs separated by a blank line.')

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.title


class Bio(Ordered):
    """A ready-to-copy third-person bio on the About page."""

    label = models.CharField(max_length=60, help_text='e.g. "Short, about 50 words"')
    text = models.TextField(help_text='Paragraphs separated by a blank line.')

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.label


class PrivacySection(Ordered):
    anchor = models.SlugField(max_length=40, blank=True, help_text='Link target, e.g. "analytics" makes /privacy#analytics.')
    title = models.CharField(max_length=120)
    text = models.TextField(help_text='Paragraphs separated by a blank line.')

    class Meta(Ordered.Meta):
        pass

    def __str__(self):
        return self.title


class PostOrigin(models.Model):
    """Where a blog post first appeared, shown as a credit line under the post."""

    post = models.OneToOneField('blog.Post', on_delete=models.CASCADE, related_name='origin')
    publication = models.CharField(max_length=150, help_text='e.g. "Code For Change Pokhara periodical, March 2025"')
    organisation = models.CharField(max_length=150, blank=True)
    note = models.CharField(max_length=300, blank=True, help_text='e.g. what was edited for this version.')

    class Meta:
        verbose_name = 'first published in'
        verbose_name_plural = 'first published in'

    def __str__(self):
        return self.publication


class FailedLogin(models.Model):
    """One failed admin sign-in, kept for 15 minutes, for the password hint and the lockout.

    Only a salted hash of the client address is stored.
    """

    ip_hash = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'failed sign-in'

    def __str__(self):
        return f'{self.created_at:%Y-%m-%d %H:%M}'
