"""Dashboard (admin home page) data and sidebar badges.

Unfold calls dashboard_callback(request, context) for /admin/; the template is
portfolio/admin_templates/admin/index.html. Everything here is a cheap count, so the dashboard stays fast.
"""

from datetime import timedelta

from django.contrib.admin.models import ADDITION, CHANGE, DELETION, LogEntry
from django.urls import reverse
from django.utils import timezone

from blog.models import Post
from contact.models import ContactSubmission
from core.models import Image

from . import models as pm
from .page_editor import editor_url
from .page_map import PAGES

LIST_MODELS = [pm.Stat, pm.FeatureCard, pm.Programme, pm.Pillar, pm.Organisation, pm.Testimonial, pm.Role, pm.Event,
               pm.TimelineEntry, pm.StoryChapter, pm.Bio, pm.PrivacySection]

ACTION_WORDS = {ADDITION: 'added', CHANGE: 'changed', DELETION: 'deleted'}


def draft_badge(request):
    count = Post.objects.exclude(status=Post.Status.PUBLISHED).count()
    return f'{count} draft' if count == 1 else (f'{count} drafts' if count else '')


def unread_badge(request):
    count = ContactSubmission.objects.filter(is_read=False).count()
    return str(count) if count else ''


def _attention():
    """Plain-language list of things worth a look, each with a link."""
    items = []
    unread = ContactSubmission.objects.filter(is_read=False).count()
    if unread:
        items.append({'icon': 'mail', 'tone': 'primary',
                      'text': f'{unread} unread message{"s" if unread != 1 else ""}',
                      'link': reverse('admin:contact_contactsubmission_changelist') + '?is_read__exact=0'})
    drafts = Post.objects.exclude(status=Post.Status.PUBLISHED).count()
    if drafts:
        items.append({'icon': 'edit_note', 'tone': 'neutral',
                      'text': f'{drafts} blog post{"s" if drafts != 1 else ""} not published yet',
                      'link': reverse('admin:blog_post_changelist') + '?status__exact=draft'})
    for page in pm.Page.objects.all():
        length = len(page.seo_description)
        if not 140 <= length <= 160:
            items.append({'icon': 'travel_explore', 'tone': 'warning',
                          'text': f'{page.label} page: Google description is {length} characters (aim for 140 to 160)',
                          'link': reverse('admin:portfolio_page_change', args=[page.pk])})
    missing_alt = Image.objects.filter(alt='').count()
    if missing_alt:
        items.append({'icon': 'image', 'tone': 'warning',
                      'text': f'{missing_alt} image{"s" if missing_alt != 1 else ""} without a description',
                      'link': reverse('admin:core_image_changelist')})
    return items


def _activity(limit=8):
    entries = LogEntry.objects.select_related('user', 'content_type').order_by('-action_time')[:limit]
    rows = []
    for entry in entries:
        try:
            link = entry.get_admin_url() if entry.action_flag != DELETION else ''
        except Exception:
            link = ''
        rows.append({'who': entry.user.get_short_name() or entry.user.get_username(),
                     'what': f'{ACTION_WORDS.get(entry.action_flag, "edited")} '
                             f'{entry.content_type.name if entry.content_type else "an item"}',
                     'object': entry.object_repr, 'when': entry.action_time, 'link': link})
    return rows


def dashboard_callback(request, context):
    now = timezone.now()
    published = Post.objects.published().count()
    drafts = Post.objects.exclude(status=Post.Status.PUBLISHED).count()
    unread = ContactSubmission.objects.filter(is_read=False).count()
    month_messages = ContactSubmission.objects.filter(created_at__gte=now - timedelta(days=30)).count()
    items = sum(model.objects.count() for model in LIST_MODELS)
    hidden = sum(model.objects.filter(is_visible=False).count() for model in LIST_MODELS)
    last_change = LogEntry.objects.order_by('-action_time').values_list('action_time', flat=True).first()

    context.update({
        'greeting_name': request.user.get_short_name() or request.user.get_username().capitalize(),
        'kpis': [
            {'label': 'Published blog posts', 'value': published, 'icon': 'article',
             'note': f'{drafts} draft{"s" if drafts != 1 else ""}', 'link': reverse('admin:blog_post_changelist')},
            {'label': 'Unread messages', 'value': unread, 'icon': 'mail',
             'note': f'{month_messages} in the last 30 days',
             'link': reverse('admin:contact_contactsubmission_changelist')},
            {'label': 'Content items', 'value': items + pm.Section.objects.count(), 'icon': 'view_agenda',
             'note': f'{hidden} hidden' if hidden else 'all visible', 'link': editor_url('home')},
            {'label': 'Images', 'value': Image.objects.count(), 'icon': 'photo_library',
             'note': 'in the library', 'link': reverse('admin:core_image_changelist')},
        ],
        'last_change': last_change,
        'pages': [{'key': key, 'title': page['title'], 'icon': page['icon'], 'path': page['path'],
                   'blocks': len(page['blocks']), 'link': editor_url(key)} for key, page in PAGES.items()],
        'quick_actions': [
            {'label': 'Write a blog post', 'icon': 'edit_square', 'link': reverse('admin:blog_post_add')},
            {'label': 'Add an event', 'icon': 'event', 'link': reverse('admin:portfolio_event_add')
             + '?next=' + editor_url('community', 'community.events')},
            {'label': 'Upload an image', 'icon': 'add_photo_alternate', 'link': reverse('admin:core_image_add')},
            {'label': 'Edit on the website', 'icon': 'touch_app', 'link': '/?edit=1', 'new_tab': True},
        ],
        'attention': _attention(),
        'activity': _activity(),
        'recent_messages': ContactSubmission.objects.all()[:4],
    })
    return context
