"""Admin for the portfolio content.

Upstream admin classes are extended, not edited: the profile page gets the site details inline and the post page
gets a "first published in" inline. Upstream screens the frontend does not use are hidden (see HIDDEN_UPSTREAM),
so the admin menu only lists what actually appears on prashantadhikari.com.
"""

from django.contrib import admin
from django.contrib.admin.sites import NotRegistered
from django.utils.html import format_html

from blog.admin import PostAdmin as UpstreamPostAdmin
from blog.models import Post
from core.admin import SiteProfileAdmin as UpstreamSiteProfileAdmin
from core.models import SiteProfile

from . import models
from .admin_login import LOGIN_TEMPLATE, wrap_login

# Sign-in page: password hint after repeated failures, lockout (portfolio/admin_login.py).
admin.site.login_template = LOGIN_TEMPLATE
admin.site.login = wrap_login(admin.site.login)
admin.site.site_header = 'prashantadhikari.com'
admin.site.site_title = 'Site admin'
admin.site.index_title = 'Dashboard'

# Dashboard order: the site's content first, technical settings last.
APP_ORDER = ['portfolio', 'blog', 'contact', 'core', 'auth', 'agent_content']
_upstream_app_list = admin.site.get_app_list


def _ordered_app_list(request, app_label=None):
    apps = _upstream_app_list(request, app_label)
    rank = {label: position for position, label in enumerate(APP_ORDER)}
    return sorted(apps, key=lambda app: rank.get(app['app_label'], len(APP_ORDER)))


admin.site.get_app_list = _ordered_app_list

# Upstream models with no place on the Next.js site. Their data is kept; only the admin screens are hidden.
HIDDEN_UPSTREAM = ['core.FocusArea', 'core.Experience', 'core.Certification', 'core.PageText', 'projects.Project']


def _hide_upstream():
    from django.apps import apps

    for label in HIDDEN_UPSTREAM:
        try:
            admin.site.unregister(apps.get_model(label))
        except (LookupError, NotRegistered):
            pass


_hide_upstream()


def thumbnail(obj, size=56):
    image = getattr(obj, 'image', None)
    if not image:
        return '-'
    return format_html('<img src="{}" alt="" style="width:{}px;height:{}px;object-fit:cover;border-radius:4px">',
                       image.file.url, size, size)


class OrderedAdmin(admin.ModelAdmin):
    """Shared list behaviour: reorder and hide straight from the list."""

    list_editable = ['order', 'is_visible']
    list_filter = ['is_visible']
    autocomplete_fields = []

    def get_autocomplete_fields(self, request):
        fields = list(super().get_autocomplete_fields(request))
        if hasattr(self.model, 'image') and 'image' not in fields:
            fields.append('image')
        return fields


# --- Profile ---------------------------------------------------------------------------------------------

class SiteDetailsInline(admin.StackedInline):
    model = models.SiteDetails
    can_delete = False
    max_num = 1
    autocomplete_fields = ['hero_desktop', 'hero_mobile']
    fieldsets = [
        ('Identity', {'fields': ['monogram', 'roles', 'alumni_of', 'languages', 'knows_about']}),
        ('Place', {'fields': ['locality', 'country']}),
        ('Contact', {'fields': ['work_email', 'phone'],
                     'description': 'The personal email is the "Email" field above.'}),
        ('Home page hero', {'fields': ['hero_title', ('hero_desktop', 'hero_desktop_position'),
                                       ('hero_mobile', 'hero_mobile_position')],
                            'description': 'The tagline under the heading is the "Tagline" field above.'}),
    ]


admin.site.unregister(SiteProfile)


@admin.register(SiteProfile)
class SiteProfileAdmin(UpstreamSiteProfileAdmin):
    inlines = [*UpstreamSiteProfileAdmin.inlines, SiteDetailsInline]


# --- Blog ------------------------------------------------------------------------------------------------

class PostOriginInline(admin.StackedInline):
    model = models.PostOrigin
    can_delete = True
    max_num = 1
    extra = 0
    fields = ['publication', 'organisation', 'note']


admin.site.unregister(Post)


@admin.register(Post)
class PostAdmin(UpstreamPostAdmin):
    inlines = [*UpstreamPostAdmin.inlines, PostOriginInline]


# --- Pages and sections ----------------------------------------------------------------------------------

@admin.register(models.Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ['key', 'seo_title', 'title_length', 'description_length', 'updated']
    readonly_fields = ['key', 'path']
    fields = ['key', 'path', 'label', 'seo_title', 'seo_description', 'updated']

    @admin.display(description='Title')
    def title_length(self, obj):
        return f'{len(obj.seo_title)} chars'

    @admin.display(description='Description')
    def description_length(self, obj):
        n = len(obj.seo_description)
        return f'{n} chars' + ('' if 140 <= n <= 160 else ' (aim for 140-160)')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class SectionPageFilter(admin.SimpleListFilter):
    title = 'page'
    parameter_name = 'page'

    def lookups(self, request, model_admin):
        pages = sorted({key.split('.', 1)[0] for key in models.Section.objects.values_list('key', flat=True)})
        return [(page, page.title()) for page in pages]

    def queryset(self, request, queryset):
        return queryset.filter(key__startswith=f'{self.value()}.') if self.value() else queryset


@admin.register(models.Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ['key', 'eyebrow', 'heading_preview', 'note']
    list_filter = [SectionPageFilter]
    search_fields = ['key', 'eyebrow', 'heading', 'intro', 'body']
    readonly_fields = ['key', 'note', 'preview']
    autocomplete_fields = ['image']
    fieldsets = [
        (None, {'fields': ['key', 'note']}),
        ('Heading', {'fields': ['eyebrow', 'heading', 'accent_line']}),
        ('Text', {'fields': ['intro', 'body']}),
        ('Links', {'fields': [('cta_label', 'cta_href'), ('secondary_label', 'secondary_href')]}),
        ('Image', {'fields': ['image', 'image_position', 'preview'], 'classes': ['collapse']}),
    ]

    @admin.display(description='Heading')
    def heading_preview(self, obj):
        return ' / '.join(models.lines(obj.heading)) or '-'

    @admin.display(description='Current image')
    def preview(self, obj):
        return thumbnail(obj, 160)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# --- Lists -----------------------------------------------------------------------------------------------

@admin.register(models.Stat)
class StatAdmin(OrderedAdmin):
    list_display = ['value', 'label', 'order', 'is_visible']


@admin.register(models.FeatureCard)
class FeatureCardAdmin(OrderedAdmin):
    list_display = ['preview', 'title', 'category', 'order', 'is_visible']
    fields = ['category', 'title', 'body', ('primary_label', 'primary_href'), ('secondary_label', 'secondary_href'),
              'image', 'image_position', 'order', 'is_visible']

    @admin.display(description='')
    def preview(self, obj):
        return thumbnail(obj)


@admin.register(models.Programme)
class ProgrammeAdmin(OrderedAdmin):
    list_display = ['figure', 'figure_label', 'name', 'featured', 'order', 'is_visible']
    list_filter = ['featured', 'is_visible']


@admin.register(models.Pillar)
class PillarAdmin(OrderedAdmin):
    list_display = ['title', 'group', 'order', 'is_visible']
    list_filter = ['group', 'is_visible']


@admin.register(models.Organisation)
class OrganisationAdmin(OrderedAdmin):
    list_display = ['name', 'role', 'dates', 'kind', 'in_footer', 'order', 'is_visible']
    list_editable = ['in_footer', 'order', 'is_visible']
    list_filter = ['kind', 'in_footer', 'is_visible']
    search_fields = ['name', 'role']


@admin.register(models.Testimonial)
class TestimonialAdmin(OrderedAdmin):
    list_display = ['name', 'role', 'organisation', 'order', 'is_visible']


@admin.register(models.Role)
class RoleAdmin(OrderedAdmin):
    list_display = ['organisation', 'role', 'dates', 'section', 'order', 'is_visible']
    list_filter = ['section', 'is_visible']
    search_fields = ['organisation', 'role', 'points']
    fields = ['section', 'organisation', 'role', 'dates', 'anchor', 'about', 'points', ('link_label', 'link_href'),
              'image', 'image_position', 'order', 'is_visible']


@admin.register(models.Event)
class EventAdmin(OrderedAdmin):
    list_display = ['name', 'role', 'date', 'order', 'is_visible']
    search_fields = ['name', 'role', 'description']


@admin.register(models.TimelineEntry)
class TimelineEntryAdmin(OrderedAdmin):
    list_display = ['year', 'beats_preview', 'order', 'is_visible']

    @admin.display(description='Beats')
    def beats_preview(self, obj):
        return f'{len(models.lines(obj.beats))} beats'


@admin.register(models.StoryChapter)
class StoryChapterAdmin(OrderedAdmin):
    list_display = ['title', 'eyebrow', 'order', 'is_visible']


@admin.register(models.Bio)
class BioAdmin(OrderedAdmin):
    list_display = ['label', 'words', 'order', 'is_visible']

    @admin.display(description='Words')
    def words(self, obj):
        return len(obj.text.split())


@admin.register(models.PrivacySection)
class PrivacySectionAdmin(OrderedAdmin):
    list_display = ['title', 'anchor', 'order', 'is_visible']
