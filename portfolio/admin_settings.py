"""Look and navigation of the admin (Unfold theme). Imported by config/settings.py as UNFOLD.

The sidebar is organised the way an editor thinks about the website: one entry per page of the site, then blog,
messages and images, with the raw database lists tucked away under "All content (advanced)". Only lazy references
are used here (reverse_lazy, dotted paths, lambdas), because settings load before the apps.
"""

from django.templatetags.static import static
from django.urls import reverse_lazy


def _page(key):
    return reverse_lazy('admin:page-editor', kwargs={'key': key})


def _list(model):
    return reverse_lazy(f'admin:portfolio_{model}_changelist')


# Tailwind's orange scale, close to the site's accent #FF6A00.
ORANGE = {
    '50': 'oklch(98% .016 73.684)', '100': 'oklch(95.4% .038 75.164)', '200': 'oklch(90.1% .076 70.697)',
    '300': 'oklch(83.7% .128 66.29)', '400': 'oklch(75% .183 55.934)', '500': 'oklch(70.5% .213 47.604)',
    '600': 'oklch(64.6% .222 41.116)', '700': 'oklch(55.3% .195 38.402)', '800': 'oklch(47% .157 37.304)',
    '900': 'oklch(40.8% .123 38.172)', '950': 'oklch(26.6% .079 36.259)',
}

UNFOLD = {
    'SITE_TITLE': 'Website admin',
    'SITE_HEADER': 'prashantadhikari.com',
    'SITE_SUBHEADER': 'Website content',
    'SITE_URL': '/',
    'SITE_SYMBOL': 'edit_document',
    'SITE_ICON': lambda request: static('portfolio/logo.svg'),
    'SITE_FAVICONS': [{'rel': 'icon', 'type': 'image/svg+xml', 'href': lambda request: static('portfolio/logo.svg')}],
    'SHOW_HISTORY': True,
    'SHOW_VIEW_ON_SITE': True,
    'SHOW_BACK_BUTTON': True,
    'DASHBOARD_CALLBACK': 'portfolio.dashboard.dashboard_callback',
    'STYLES': [lambda request: static('portfolio/admin.css')],
    'COLORS': {'primary': ORANGE},
    'LOGIN': {'image': lambda request: static('portfolio/login.webp'),
              'redirect_after': lambda request: reverse_lazy('admin:index')},
    'SIDEBAR': {
        'show_search': True,
        'show_all_applications': False,
        'navigation': [
            {
                'title': 'Start here',
                'items': [
                    {'title': 'Dashboard', 'icon': 'space_dashboard', 'link': reverse_lazy('admin:index')},
                    {'title': 'View the website', 'icon': 'open_in_new',
                     'link': reverse_lazy('admin:go', kwargs={'target': 'website'})},
                    {'title': 'Edit on the website', 'icon': 'touch_app',
                     'link': reverse_lazy('admin:go', kwargs={'target': 'edit'})},
                ],
            },
            {
                'title': 'Website pages',
                'separator': True,
                'items': [
                    {'title': 'Home page', 'icon': 'home', 'link': _page('home')},
                    {'title': 'About page', 'icon': 'person', 'link': _page('about')},
                    {'title': 'Work page', 'icon': 'work', 'link': _page('work')},
                    {'title': 'Community page', 'icon': 'groups', 'link': _page('community')},
                    {'title': 'Blog page', 'icon': 'article', 'link': _page('blog')},
                    {'title': 'Contact page', 'icon': 'call', 'link': _page('contact')},
                    {'title': 'Privacy page', 'icon': 'shield', 'link': _page('privacy')},
                    {'title': 'Every page (footer, profile)', 'icon': 'web', 'link': _page('site')},
                ],
            },
            {
                'title': 'Blog and messages',
                'separator': True,
                'items': [
                    {'title': 'Blog posts', 'icon': 'edit_note', 'link': reverse_lazy('admin:blog_post_changelist'),
                     'badge': 'portfolio.dashboard.draft_badge'},
                    {'title': 'Messages', 'icon': 'mail', 'link': reverse_lazy('admin:contact_contactsubmission_changelist'),
                     'badge': 'portfolio.dashboard.unread_badge'},
                    {'title': 'Images', 'icon': 'photo_library', 'link': reverse_lazy('admin:core_image_changelist')},
                ],
            },
            {
                'title': 'All content (advanced)',
                'separator': True,
                'collapsible': True,
                'items': [
                    {'title': 'Your profile', 'icon': 'badge', 'link': reverse_lazy('admin:core_siteprofile_changelist')},
                    {'title': 'Search titles (SEO)', 'icon': 'travel_explore', 'link': _list('page')},
                    {'title': 'All section texts', 'icon': 'view_agenda', 'link': _list('section')},
                    {'title': 'Numbers', 'icon': 'counter_1', 'link': _list('stat')},
                    {'title': 'What I do cards', 'icon': 'dashboard', 'link': _list('featurecard')},
                    {'title': 'Programmes', 'icon': 'school', 'link': _list('programme')},
                    {'title': 'Principles and pillars', 'icon': 'format_list_numbered', 'link': _list('pillar')},
                    {'title': 'Organisations', 'icon': 'apartment', 'link': _list('organisation')},
                    {'title': 'Testimonials', 'icon': 'format_quote', 'link': _list('testimonial')},
                    {'title': 'Roles', 'icon': 'id_card', 'link': _list('role')},
                    {'title': 'Events', 'icon': 'event', 'link': _list('event')},
                    {'title': 'Timeline', 'icon': 'timeline', 'link': _list('timelineentry')},
                    {'title': 'Story chapters', 'icon': 'auto_stories', 'link': _list('storychapter')},
                    {'title': 'Short bios', 'icon': 'notes', 'link': _list('bio')},
                    {'title': 'Privacy sections', 'icon': 'policy', 'link': _list('privacysection')},
                    {'title': 'Education', 'icon': 'school', 'link': reverse_lazy('admin:core_education_changelist')},
                    {'title': 'Skills', 'icon': 'psychology', 'link': reverse_lazy('admin:core_skillgroup_changelist')},
                    {'title': 'Blog categories', 'icon': 'category', 'link': reverse_lazy('admin:blog_category_changelist')},
                    {'title': 'Blog tags', 'icon': 'sell', 'link': reverse_lazy('admin:blog_tag_changelist')},
                ],
            },
            {
                'title': 'Settings',
                'separator': True,
                'collapsible': True,
                'items': [
                    {'title': 'Users and passwords', 'icon': 'manage_accounts',
                     'link': reverse_lazy('admin:auth_user_changelist'),
                     'permission': lambda request: request.user.is_superuser},
                ],
            },
        ],
    },
}
