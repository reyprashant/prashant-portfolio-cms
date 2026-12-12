"""The page editor: /admin/pages/<page>/ shows one website page as it is built, block by block.

Every block shows the text and pictures currently on the website, with an Edit button that opens the right form.
Saving returns to the same block of the page editor (the ``next`` parameter, handled by ReturnToPageMixin in
portfolio/admin.py). Lists show every item with Edit, and an Add button that fills in where the new item goes.
"""

from urllib.parse import urlencode

from django.apps import apps
from django.contrib import admin
from django.http import Http404
from django.template.response import TemplateResponse
from django.urls import NoReverseMatch, reverse
from django.utils.text import Truncator

from blog.models import Post
from contact.models import ContactSubmission
from core.models import SiteProfile

from . import models as pm
from .models import lines
from .page_map import PAGES


def editor_url(page_key, block_id=None):
    url = reverse('admin:page-editor', kwargs={'key': page_key})
    return f'{url}#{block_id}' if block_id else url


def _admin_url(model, action, *args, query=None):
    opts = model._meta
    try:
        url = reverse(f'admin:{opts.app_label}_{opts.model_name}_{action}', args=args)
    except NoReverseMatch:
        return None
    return f'{url}?{urlencode(query)}' if query else url


def edit_url(obj, back):
    return _admin_url(type(obj), 'change', obj.pk, query={'next': back})


def add_url(model, back, initial=None):
    return _admin_url(model, 'add', query={**(initial or {}), 'next': back})


def thumb(image):
    return image.file.url if image is not None and image.file else None


def section_card(key, back):
    row = pm.Section.objects.filter(key=key).select_related('image').first()
    if row is None:
        return None
    heading = lines(row.heading)
    return {
        'eyebrow': row.eyebrow,
        'heading': heading,
        'accent': (row.accent_line - 1) if row.accent_line else None,
        'intro': Truncator(row.intro).words(45),
        'body': Truncator(row.body).words(30),
        'buttons': [b for b in [(row.cta_label, row.cta_href), (row.secondary_label, row.secondary_href)] if b[0]],
        'image': thumb(row.image),
        'edit': edit_url(row, back),
        'empty': not any([row.eyebrow, heading, row.intro, row.body, row.cta_label]),
    }


def list_items(spec, back):
    model = apps.get_model(spec['model'])
    queryset = model.objects.filter(**spec['filter'])
    if hasattr(model, 'image'):
        queryset = queryset.select_related('image')
    items = []
    for obj in queryset:
        label = getattr(obj, spec['label']) if spec.get('label') else str(obj)
        subtitle = getattr(obj, spec['subtitle'], '') if spec.get('subtitle') else ''
        items.append({
            'label': Truncator(str(label)).chars(70),
            'subtitle': Truncator(str(subtitle)).chars(90),
            'image': thumb(getattr(obj, 'image', None)),
            'hidden': getattr(obj, 'is_visible', True) is False,
            'edit': edit_url(obj, back),
        })
    changelist = _admin_url(model, 'changelist', query=spec['filter'] or None)
    return {
        'title': spec.get('title'),
        'items': items,
        'add': add_url(model, back, spec.get('add')),
        'reorder': changelist if hasattr(model, 'order') else None,
        'noun': model._meta.verbose_name,
    }


def build_block(page_key, block):
    back = editor_url(page_key, block['id'])
    data = {**block, 'back': back}
    kind = block['kind']
    if kind == 'section':
        data['section'] = section_card(block['key'], back)
    if block.get('list'):
        data['list'] = list_items(block['list'], back)
    if kind == 'hero':
        profile = SiteProfile.load()
        details = pm.SiteDetails.load()
        data['section'] = section_card('home.hero', back)
        data['hero'] = {
            'title': details.hero_title,
            'tagline': profile.tagline,
            'desktop': thumb(details.hero_desktop),
            'mobile': thumb(details.hero_mobile),
            'edit_profile': edit_url(profile, back),
        }
    if kind == 'profile':
        profile = SiteProfile.load()
        details = pm.SiteDetails.load()
        data['profile'] = {
            'rows': [
                ('Name', profile.name), ('Job title', profile.role), ('Email', profile.email),
                ('Work email', details.work_email), ('Phone', details.phone or 'Not shown'),
                ('Location', profile.location), ('Roles', ', '.join(lines(details.roles))),
            ],
            'social': [(link.label, link.url) for link in profile.social_links.all()],
            'edit': edit_url(profile, back),
        }
        if block.get('key'):
            data['section'] = section_card(block['key'], back)
    if kind == 'record':
        model = apps.get_model(block['model'])
        obj = model.objects.first()
        data['record'] = {
            'text': str(obj) if obj else None,
            'detail': getattr(obj, 'organization', '') if obj else '',
            'edit': edit_url(obj, back) if obj else add_url(model, back),
        }
    if kind == 'posts':
        posts = Post.objects.select_related('category').order_by('-published_at', '-id')
        data['posts'] = {
            'items': [{'label': p.title, 'status': p.get_status_display(), 'draft': p.status != Post.Status.PUBLISHED,
                       'date': p.published_at, 'edit': edit_url(p, back)} for p in posts],
            'add': add_url(Post, back),
        }
    if kind == 'messages':
        recent = ContactSubmission.objects.all()[:5]
        data['messages'] = {
            'unread': ContactSubmission.objects.filter(is_read=False).count(),
            'items': [{'label': m.name, 'subtitle': m.subject or Truncator(m.message).chars(60), 'date': m.created_at,
                       'unread': not m.is_read, 'edit': edit_url(m, back)} for m in recent],
            'all': _admin_url(ContactSubmission, 'changelist'),
        }
    return data


def page_editor(request, key):
    page = PAGES.get(key)
    if page is None:
        raise Http404('No such page.')
    context = {
        **admin.site.each_context(request),
        'title': page['title'],
        'page': page,
        'page_key': key,
        'pages': [(k, p['title'], p['icon']) for k, p in PAGES.items()],
        'blocks': [build_block(key, block) for block in page['blocks']],
        'live_url': page['path'],
        'edit_mode_url': f"{page['path']}?edit=1",
    }
    return TemplateResponse(request, 'portfolio/page_editor.html', context)
