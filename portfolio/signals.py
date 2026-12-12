"""Revalidate the frontend whenever content it shows is saved or deleted in the admin."""

from django.apps import apps
from django.db.models.signals import m2m_changed, post_delete, post_save

from .revalidate import request_revalidation

# app_label.ModelName of every model the frontend reads through the API.
WATCHED = [
    'core.SiteProfile', 'core.SocialLink', 'core.Image', 'core.Education', 'core.SkillGroup',
    'blog.Post', 'blog.Category', 'blog.Tag',
    'portfolio.SiteDetails', 'portfolio.Page', 'portfolio.Section', 'portfolio.Stat', 'portfolio.FeatureCard',
    'portfolio.Programme', 'portfolio.Pillar', 'portfolio.Organisation', 'portfolio.Testimonial', 'portfolio.Role',
    'portfolio.Event', 'portfolio.TimelineEntry', 'portfolio.StoryChapter', 'portfolio.Bio',
    'portfolio.PrivacySection', 'portfolio.PostOrigin',
]


def _changed(sender, **kwargs):
    if kwargs.get('raw'):  # loaddata: no hooks
        return
    request_revalidation(f'{sender._meta.label} changed')


for label in WATCHED:
    model = apps.get_model(label)
    post_save.connect(_changed, sender=model, dispatch_uid=f'revalidate-save-{label}')
    post_delete.connect(_changed, sender=model, dispatch_uid=f'revalidate-delete-{label}')

m2m_changed.connect(_changed, sender=apps.get_model('blog.Post').tags.through, dispatch_uid='revalidate-post-tags')
