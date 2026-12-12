"""Model rows to the JSON shapes the Next.js frontend expects.

Every function returns plain dicts with camelCase keys that match the TypeScript types in the frontend's
``src/types/content.ts`` (ImageAsset, Role, EventItem, ...). Keep the two in step: documentation/API.md lists the
contract, and api/tests.py checks it.
"""

import calendar

from django.conf import settings
from django.utils import timezone

from blog.models import Post
from core.models import Education, SiteProfile, SkillGroup
from portfolio import models as pm
from portfolio.models import lines, paragraphs


def absolute(url):
    """Media URLs as absolute https URLs on the CMS host, so the frontend can load them."""
    if not url or url.startswith(('http://', 'https://')):
        return url
    base = getattr(settings, 'CMS_PUBLIC_URL', '').rstrip('/')
    return f'{base}{url}' if base else url


def image(img, position='', alt=None):
    """core.Image to the frontend's ImageAsset, or None."""
    if img is None or not img.file:
        return None
    data = {
        'src': absolute(img.file.url),
        'alt': img.alt if alt is None else alt,
        'width': img.width or 1600,
        'height': img.height or 1000,
    }
    if position:
        data['position'] = position
    return data


def cta(label, href):
    if not label or not href:
        return None
    return {'label': label, 'href': href, **({'external': True} if href.startswith('http') else {})}


def section(key):
    """A Section row as {eyebrow, headingLines, accentLine, intro, body, cta, secondary, image}; None if missing."""
    row = pm.Section.objects.filter(key=key).select_related('image').first()
    if row is None:
        return None
    data = {
        'eyebrow': row.eyebrow,
        'headingLines': lines(row.heading),
        'intro': row.intro,
        'body': row.body,
        'cta': cta(row.cta_label, row.cta_href),
        'secondary': cta(row.secondary_label, row.secondary_href),
        'image': image(row.image, row.image_position),
    }
    if row.accent_line:
        data['accentLine'] = row.accent_line - 1  # admin counts from 1, the frontend from 0
    return data


def visible(model, **filters):
    return model.objects.filter(is_visible=True, **filters)


def site():
    profile = SiteProfile.load()
    details = pm.SiteDetails.load()
    return {
        'name': profile.name,
        'monogram': details.monogram,
        'jobTitle': profile.role,
        'description': profile.meta_description,
        'location': profile.location,
        'locality': details.locality,
        'country': details.country,
        'roles': lines(details.roles),
        'knowsAbout': lines(details.knows_about),
        'languages': lines(details.languages),
        'alumniOf': details.alumni_of,
        'portrait': image(details.hero_mobile, details.hero_mobile_position),
        'social': [{'label': link.label, 'href': link.url, 'external': True} for link in profile.social_links.all()],
        'places': [{'label': o.name, 'href': o.href, 'external': True}
                   for o in visible(pm.Organisation, in_footer=True) if o.href],
        'contact': {'email': profile.email or None, 'workEmail': details.work_email or None,
                    'phone': details.phone or None},
    }


def pages():
    return {page.key: {'title': page.seo_title, 'description': page.seo_description, 'path': page.path,
                       'label': page.label, 'updated': page.updated.isoformat()}
            for page in pm.Page.objects.all()}


def role(row):
    data = {'organisation': row.organisation, 'role': row.role, 'dates': row.dates, 'points': lines(row.points)}
    if row.anchor:
        data['id'] = row.anchor
    if row.about:
        data['about'] = row.about
    if link := cta(row.link_label, row.link_href):
        data['link'] = link
    if img := image(row.image, row.image_position):
        data['image'] = img
    return data


def home():
    profile = SiteProfile.load()
    details = pm.SiteDetails.load()
    hero = section('home.hero') or {}
    return {
        'hero': {
            'title': details.hero_title,
            'headingLines': hero.get('headingLines', []),
            'accentLine': hero.get('accentLine'),
            'subline': profile.tagline,
            'primary': hero.get('cta'),
            'secondary': hero.get('secondary'),
            'imageDesktop': image(details.hero_desktop, details.hero_desktop_position),
            'imageMobile': image(details.hero_mobile, details.hero_mobile_position),
        },
        'stats': [{'value': s.value, 'label': s.label} for s in visible(pm.Stat)],
        'whatIDo': {**(section('home.whatIDo') or {}), 'cards': [
            {'category': c.category, 'title': c.title, 'body': c.body,
             'primary': cta(c.primary_label, c.primary_href), 'secondary': cta(c.secondary_label, c.secondary_href),
             'image': image(c.image, c.image_position)}
            for c in visible(pm.FeatureCard).select_related('image')]},
        'programmes': {**(section('home.programmes') or {}), 'items': [
            {'figure': p.figure, 'figureLabel': p.figure_label, 'name': p.name, 'role': p.role, 'line': p.line,
             'href': p.href, **({'featured': True} if p.featured else {})}
            for p in visible(pm.Programme)]},
        'communityBand': {**(section('home.communityBand') or {}), 'pillars': [
            {'title': p.title, 'body': p.body} for p in visible(pm.Pillar, group=pm.Pillar.Group.COMMUNITY)]},
        'zenoxFeature': section('home.zenoxFeature'),
        'organisations': {**(section('home.organisations') or {}), 'items': [
            {'name': o.name, 'role': o.role, 'dates': o.dates, 'kind': o.kind,
             **({'href': o.href} if o.href else {}),
             **({'logo': image(o.image, o.image_position)} if o.image else {})}
            for o in visible(pm.Organisation).select_related('image')]},
        'testimonials': {**(section('home.testimonials') or {}), 'items': [
            {'quote': t.quote, 'name': t.name, 'role': t.role,
             **({'organisation': t.organisation} if t.organisation else {}),
             **({'photo': image(t.image, t.image_position)} if t.image else {})}
            for t in visible(pm.Testimonial).select_related('image')]},
        'latestPosts': section('home.latestPosts'),
        'footerCta': section('site.footerCta'),
    }


def work():
    roles = visible(pm.Role).select_related('image')
    return {
        'hero': section('work.hero'),
        'venturesHead': section('work.ventures'),
        'ventures': [role(r) for r in roles if r.section == pm.Role.Placement.VENTURE],
        'earlierRoles': {**(section('work.earlierRoles') or {}),
                         'items': [role(r) for r in roles if r.section == pm.Role.Placement.EARLIER]},
        'cta': section('work.cta'),
    }


def community():
    roles = visible(pm.Role).select_related('image')
    return {
        'hero': section('community.hero'),
        'currentRoles': {**(section('community.currentRoles') or {}),
                         'items': [role(r) for r in roles if r.section == pm.Role.Placement.COMMUNITY_CURRENT]},
        'pastRoles': {**(section('community.pastRoles') or {}),
                      'items': [role(r) for r in roles if r.section == pm.Role.Placement.COMMUNITY_PAST]},
        'events': {**(section('community.events') or {}), 'items': [
            {'name': e.name, 'role': e.role, 'description': e.description,
             **({'date': e.date} if e.date else {}), **({'location': e.location} if e.location else {}),
             **({'image': image(e.image, e.image_position)} if e.image else {})}
            for e in visible(pm.Event).select_related('image')]},
        'cta': section('community.cta'),
    }


def _month_year(year, month):
    return f'{calendar.month_name[month]} {year}' if month else str(year)


def about():
    education = Education.objects.first()
    return {
        'hero': section('about.hero'),
        'chapters': [
            {**({'id': c.anchor} if c.anchor else {}), 'eyebrow': c.eyebrow, 'title': c.title,
             'paragraphs': paragraphs(c.text), 'image': image(c.image, c.image_position)}
            for c in visible(pm.StoryChapter).select_related('image')],
        'timeline': {**(section('about.timeline') or {}), 'entries': [
            {'year': t.year, 'beats': lines(t.beats)} for t in visible(pm.TimelineEntry)]},
        'howIWork': {**(section('about.howIWork') or {}), 'pillars': [
            {'title': p.title, 'body': p.body} for p in visible(pm.Pillar, group=pm.Pillar.Group.HOW_I_WORK)]},
        'education': None if education is None else {
            **(section('about.education') or {}),
            'institution': education.organization,
            'degree': education.title,
            'dates': (f'{_month_year(education.start_year, education.start_month)} to '
                      f'{_month_year(education.end_year, education.end_month) if education.end_year else "present"}'),
            'result': education.details,
        },
        'skills': {**(section('about.skills') or {}), 'groups': [
            {'title': g.name, 'items': g.item_list} for g in SkillGroup.objects.all()]},
        'bios': {**(section('about.bios') or {}), 'items': [
            {'label': b.label, 'text': '\n\n'.join(paragraphs(b.text))} for b in visible(pm.Bio)]},
        'cta': section('about.cta'),
    }


def post_summary(post):
    origin = getattr(post, 'origin', None)
    data = {
        'slug': post.slug,
        'title': post.title,
        'description': post.seo_description or post.excerpt,
        'date': timezone.localdate(post.published_at).isoformat(),
        'readingMinutes': post.reading_minutes,
        'tags': [tag.name for tag in post.tags.all()],
    }
    if post.updated_at:
        data['updated'] = timezone.localdate(post.updated_at).isoformat()
    if post.category_id:
        data['category'] = post.category.name
    if post.cover:
        try:
            width, height = post.cover.width, post.cover.height
        except (OSError, ValueError):  # file missing on disk
            width, height = 1600, 900
        data['cover'] = {'src': absolute(post.cover.url), 'alt': post.cover_alt, 'width': width, 'height': height}
    if origin or post.canonical_url:
        data['originallyPublished'] = {
            'publication': origin.publication if origin else post.origin_name,
            **({'organisation': origin.organisation} if origin and origin.organisation else {}),
            **({'url': post.canonical_url} if post.canonical_url else {}),
            **({'note': origin.note} if origin and origin.note else {}),
        }
    return data


def published_posts():
    return (Post.objects.published().select_related('category', 'origin')
            .prefetch_related('tags').order_by('-published_at', '-id'))


def absolute_html(html):
    """Make /media/... image and link addresses in rendered Markdown absolute, for use on another host."""
    base = getattr(settings, 'CMS_PUBLIC_URL', '').rstrip('/')
    if not base:
        return html
    media = '/' + settings.MEDIA_URL.strip('/') + '/'
    return html.replace(f'src="{media}', f'src="{base}{media}').replace(f'href="{media}', f'href="{base}{media}')


def post_detail(post):
    return {**post_summary(post), 'html': absolute_html(post.body_html), 'toc': post.toc,
            **({'canonicalUrl': post.canonical_url} if post.canonical_url else {})}


def blog():
    return {
        'hero': section('blog.hero'),
        'empty': section('blog.empty'),
        'postFooter': section('blog.postFooter'),
        'cta': section('blog.cta'),
        'posts': [post_summary(p) for p in published_posts()],
    }


def contact():
    return {
        'hero': section('contact.hero'),
        'direct': section('contact.direct'),
        'formUnavailable': section('contact.formUnavailable'),
    }


def privacy():
    hero = section('privacy.hero') or {}
    return {
        'hero': hero,
        'sections': [{**({'id': s.anchor} if s.anchor else {}), 'title': s.title, 'paragraphs': paragraphs(s.text)}
                     for s in visible(pm.PrivacySection)],
    }


def bundle():
    """Everything the frontend renders, in one response (the site is small, so one request is cheapest)."""
    return {
        'version': 1,
        'generatedAt': timezone.now().isoformat(),
        'site': site(),
        'pages': pages(),
        'home': home(),
        'work': work(),
        'community': community(),
        'about': about(),
        'blog': blog(),
        'contact': contact(),
        'privacy': privacy(),
        'notFound': section('site.notFound'),
    }
