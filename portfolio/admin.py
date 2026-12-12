"""The admin, set up for non-technical editors.

* Look: the Unfold theme (portfolio/admin_settings.py), with every screen restyled, including the upstream ones
  (their admin classes are extended, never edited).
* Dashboard: KPIs, pages, things to check, recent changes (portfolio/dashboard.py).
* Page editor: /admin/pages/<page>/ shows each website page block by block (portfolio/page_editor.py).
* Return to page: forms opened from the page editor (or the website's edit mode) go back there after Save.
* Lists can be reordered by drag and drop; items can be hidden without deleting them.
* Sign-in: password hint and lockout (portfolio/admin_login.py).
* Upstream screens the website does not use are hidden (HIDDEN_UPSTREAM).
"""

from django.contrib import admin, messages
from django.contrib.admin.sites import NotRegistered
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group, User
from django.shortcuts import redirect
from django.urls import path
from django.utils.html import format_html
from django.utils.http import url_has_allowed_host_and_scheme
from unfold.admin import ModelAdmin, StackedInline, TabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from blog.admin import CategoryAdmin as UpstreamCategoryAdmin
from blog.admin import PostAdmin as UpstreamPostAdmin
from blog.admin import TagAdmin as UpstreamTagAdmin
from blog.models import Category, Post, Tag
from contact.admin import ContactSubmissionAdmin as UpstreamContactAdmin
from contact.models import ContactSubmission
from core.admin import EducationAdmin as UpstreamEducationAdmin
from core.admin import ImageAdmin as UpstreamImageAdmin
from core.admin import SiteProfileAdmin as UpstreamSiteProfileAdmin
from core.admin import SkillGroupAdmin as UpstreamSkillGroupAdmin
from core.admin import SocialLinkInline as UpstreamSocialLinkInline
from core.models import Education, Image, SiteProfile, SkillGroup

from . import models
from .admin_login import LOGIN_TEMPLATE, wrap_login
from .page_editor import editor_url, page_editor
from .page_map import SECTION_HOME

# --- Site-wide admin set-up ------------------------------------------------------------------------------

admin.site.login_template = LOGIN_TEMPLATE
admin.site.login = wrap_login(admin.site.login)
admin.site.site_header = 'prashantadhikari.com'
admin.site.site_title = 'Website admin'
admin.site.index_title = 'Dashboard'

_upstream_get_urls = admin.site.get_urls


GO_TARGETS = {'website': '/', 'edit': '/?edit=1'}


def _go(request, target):
    """Sidebar links to the website. A path under /admin/ keeps the sidebar from marking them active everywhere."""
    return redirect(GO_TARGETS.get(target, '/'))


def _get_urls():
    return [
        path('pages/<slug:key>/', admin.site.admin_view(page_editor), name='page-editor'),
        path('go/<slug:target>/', admin.site.admin_view(_go), name='go'),
        *_upstream_get_urls(),
    ]


admin.site.get_urls = _get_urls

# Upstream models with no place on the website. Data is kept; only the screens are hidden.
HIDDEN_UPSTREAM = ['core.FocusArea', 'core.Experience', 'core.Certification', 'core.PageText', 'projects.Project',
                   'agent_content.APIKey']


def _unregister(*labels_or_models):
    from django.apps import apps

    for item in labels_or_models:
        try:
            admin.site.unregister(apps.get_model(item) if isinstance(item, str) else item)
        except (LookupError, NotRegistered):
            pass


_unregister(*HIDDEN_UPSTREAM)


# --- Shared behaviour ------------------------------------------------------------------------------------

class ReturnToPageMixin:
    """After Save, go back to where the editor came from (?next=, from the page editor or the website)."""

    change_form_before_template = 'portfolio/change_form_before.html'
    warn_unsaved_form = True

    def _next(self, request):
        target = request.GET.get('next') or request.POST.get('next')
        if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()},
                                                        require_https=request.is_secure()):
            return target
        return None

    def _back(self, request, response):
        target = self._next(request)
        if target and not any(key in request.POST for key in ('_continue', '_addanother', '_saveasnew')):
            messages.success(request, 'Saved. The website shows the change within a few seconds.')
            return redirect(target)
        return response

    def response_change(self, request, obj):
        return self._back(request, super().response_change(request, obj))

    def response_add(self, request, obj, post_url_continue=None):
        return self._back(request, super().response_add(request, obj, post_url_continue))

    def response_delete(self, request, obj_display, obj_id):
        return self._back(request, super().response_delete(request, obj_display, obj_id))

    def render_change_form(self, request, context, *args, **kwargs):
        context['return_to'] = self._next(request)
        return super().render_change_form(request, context, *args, **kwargs)


class SiteAdmin(ReturnToPageMixin, ModelAdmin):
    """Base for every portfolio screen: Unfold look, return to page, warn before leaving unsaved changes."""


def preview(obj, size=56):
    image = getattr(obj, 'image', None)
    if not image or not image.file:
        return '-'
    return format_html('<img src="{}" alt="" style="width:{}px;height:{}px;object-fit:cover;border-radius:8px">',
                       image.file.url, size, size)


class OrderedAdmin(SiteAdmin):
    """Lists shown on the site in order: drag rows to reorder, untick "visible" to hide."""

    ordering_field = 'order'
    hide_ordering_field = True
    list_editable = ['is_visible']
    list_filter = ['is_visible']

    def get_autocomplete_fields(self, request):
        fields = list(super().get_autocomplete_fields(request))
        if hasattr(self.model, 'image') and 'image' not in fields:
            fields.append('image')
        return fields

    @admin.display(description='Picture')
    def picture(self, obj):
        return preview(obj)

    @admin.display(description='Current picture')
    def current_picture(self, obj):
        return preview(obj, 160) if obj and obj.pk else 'Shown after saving.'

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        return [*fields, 'current_picture'] if hasattr(self.model, 'image') else fields

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if hasattr(self.model, 'image') and 'image' in fields and 'current_picture' not in fields:
            fields.insert(fields.index('image'), 'current_picture')
        return fields


# --- Upstream screens, restyled --------------------------------------------------------------------------

class SocialLinkInline(UpstreamSocialLinkInline, TabularInline):
    pass


class SiteDetailsInline(StackedInline):
    model = models.SiteDetails
    can_delete = False
    max_num = 1
    autocomplete_fields = ['hero_desktop', 'hero_mobile']
    fieldsets = [
        ('Home page top', {'fields': ['hero_title', ('hero_desktop', 'hero_desktop_position'),
                                      ('hero_mobile', 'hero_mobile_position')],
                           'description': 'The H1 is the small line above the big tagline. The tagline itself is '
                                          'the "Tagline" field above.'}),
        ('Contact', {'fields': ['work_email', 'phone'],
                     'description': 'The personal email is the "Email" field above.'}),
        ('About you', {'fields': ['roles', 'alumni_of', 'languages', 'knows_about', 'monogram']}),
        ('Place', {'fields': ['locality', 'country']}),
    ]


_unregister(SiteProfile, Post, Category, Tag, Image, Education, SkillGroup, ContactSubmission, User, Group)


@admin.register(SiteProfile)
class SiteProfileAdmin(ReturnToPageMixin, UpstreamSiteProfileAdmin, ModelAdmin):
    inlines = [SocialLinkInline, SiteDetailsInline]


class PostOriginInline(StackedInline):
    model = models.PostOrigin
    can_delete = True
    max_num = 1
    extra = 0
    fields = ['publication', 'organisation', 'note']


@admin.register(Post)
class PostAdmin(ReturnToPageMixin, UpstreamPostAdmin, ModelAdmin):
    inlines = [*UpstreamPostAdmin.inlines, PostOriginInline]


@admin.register(Category)
class CategoryAdmin(ReturnToPageMixin, UpstreamCategoryAdmin, ModelAdmin):
    pass


@admin.register(Tag)
class TagAdmin(ReturnToPageMixin, UpstreamTagAdmin, ModelAdmin):
    pass


@admin.register(Image)
class ImageAdmin(ReturnToPageMixin, UpstreamImageAdmin, ModelAdmin):
    pass


@admin.register(Education)
class EducationAdmin(ReturnToPageMixin, UpstreamEducationAdmin, ModelAdmin):
    pass


@admin.register(SkillGroup)
class SkillGroupAdmin(ReturnToPageMixin, UpstreamSkillGroupAdmin, ModelAdmin):
    pass


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(ReturnToPageMixin, UpstreamContactAdmin, ModelAdmin):
    warn_unsaved_form = False

    def change_view(self, request, object_id, form_url='', extra_context=None):
        # Opening a message marks it as read.
        ContactSubmission.objects.filter(pk=object_id, is_read=False).update(is_read=True)
        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


@admin.register(Group)
class GroupAdmin(BaseGroupAdmin, ModelAdmin):
    pass


# --- Portfolio content -----------------------------------------------------------------------------------

@admin.register(models.Page)
class PageAdmin(SiteAdmin):
    list_display = ['label', 'seo_title', 'description_check', 'updated']
    readonly_fields = ['key', 'path']
    fields = ['key', 'path', 'label', 'seo_title', 'seo_description', 'updated']

    @admin.display(description='Google description')
    def description_check(self, obj):
        n = len(obj.seo_description)
        ok = 140 <= n <= 160
        return format_html('<span style="color:{}">{} characters{}</span>', '#16a34a' if ok else '#d97706', n,
                           '' if ok else ' (aim for 140 to 160)')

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
class SectionAdmin(SiteAdmin):
    list_display = ['where', 'eyebrow', 'heading_preview', 'open_page']
    list_filter = [SectionPageFilter]
    search_fields = ['key', 'eyebrow', 'heading', 'intro', 'body']
    readonly_fields = ['where', 'image_preview']
    autocomplete_fields = ['image']
    fieldsets = [
        (None, {'fields': ['where']}),
        ('Heading', {'fields': ['eyebrow', 'heading', 'accent_line'],
                     'description': 'Write one heading line per line. "Accent line" is the line shown in orange.'}),
        ('Text', {'fields': ['intro', 'body']}),
        ('Buttons', {'fields': [('cta_label', 'cta_href'), ('secondary_label', 'secondary_href')],
                     'description': 'Links can be a page of the site ("/contact") or a full address (https://...).'}),
        ('Picture', {'fields': ['image', 'image_position', 'image_preview'], 'classes': ['collapse']}),
    ]

    @admin.display(description='Where it appears')
    def where(self, obj):
        return obj.note or obj.key

    @admin.display(description='Heading')
    def heading_preview(self, obj):
        return ' / '.join(models.lines(obj.heading)) or '-'

    @admin.display(description='')
    def open_page(self, obj):
        home = SECTION_HOME.get(obj.key)
        return format_html('<a href="{}">Show on page</a>', editor_url(*home)) if home else ''

    @admin.display(description='Current picture')
    def image_preview(self, obj):
        return preview(obj, 200)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(models.Stat)
class StatAdmin(OrderedAdmin):
    list_display = ['value', 'label', 'is_visible']
    fields = ['value', 'label', 'is_visible']


@admin.register(models.FeatureCard)
class FeatureCardAdmin(OrderedAdmin):
    list_display = ['picture', 'title', 'category', 'is_visible']
    fields = ['category', 'title', 'body', ('primary_label', 'primary_href'), ('secondary_label', 'secondary_href'),
              'image', 'image_position', 'is_visible']


@admin.register(models.Programme)
class ProgrammeAdmin(OrderedAdmin):
    list_display = ['figure', 'figure_label', 'name', 'featured', 'is_visible']
    list_filter = ['featured', 'is_visible']
    fields = ['figure', 'figure_label', 'name', 'role', 'line', 'href', 'featured', 'is_visible']


@admin.register(models.Pillar)
class PillarAdmin(OrderedAdmin):
    list_display = ['title', 'group', 'is_visible']
    list_filter = ['group', 'is_visible']
    fields = ['group', 'title', 'body', 'is_visible']


@admin.register(models.Organisation)
class OrganisationAdmin(OrderedAdmin):
    list_display = ['name', 'role', 'dates', 'kind', 'in_footer', 'is_visible']
    list_editable = ['in_footer', 'is_visible']
    list_filter = ['kind', 'in_footer', 'is_visible']
    search_fields = ['name', 'role']
    fields = ['name', 'role', 'dates', 'kind', 'href', 'in_footer', 'image', 'image_position', 'is_visible']


@admin.register(models.Testimonial)
class TestimonialAdmin(OrderedAdmin):
    list_display = ['picture', 'name', 'role', 'organisation', 'is_visible']
    fields = ['quote', 'name', 'role', 'organisation', 'image', 'image_position', 'is_visible']


@admin.register(models.Role)
class RoleAdmin(OrderedAdmin):
    list_display = ['organisation', 'role', 'dates', 'section', 'is_visible']
    list_filter = ['section', 'is_visible']
    search_fields = ['organisation', 'role', 'points']
    fields = ['section', 'organisation', 'role', 'dates', 'about', 'points', ('link_label', 'link_href'),
              'image', 'image_position', 'anchor', 'is_visible']


@admin.register(models.Event)
class EventAdmin(OrderedAdmin):
    list_display = ['picture', 'name', 'role', 'date', 'is_visible']
    search_fields = ['name', 'role', 'description']
    fields = ['name', 'role', 'description', 'date', 'location', 'image', 'image_position', 'is_visible']


@admin.register(models.TimelineEntry)
class TimelineEntryAdmin(OrderedAdmin):
    list_display = ['year', 'beats_preview', 'is_visible']
    fields = ['year', 'beats', 'is_visible']

    @admin.display(description='What happened')
    def beats_preview(self, obj):
        return ' · '.join(models.lines(obj.beats))[:120]


@admin.register(models.StoryChapter)
class StoryChapterAdmin(OrderedAdmin):
    list_display = ['picture', 'title', 'eyebrow', 'is_visible']
    fields = ['eyebrow', 'title', 'text', 'image', 'image_position', 'anchor', 'is_visible']


@admin.register(models.Bio)
class BioAdmin(OrderedAdmin):
    list_display = ['label', 'words', 'is_visible']
    fields = ['label', 'text', 'is_visible']

    @admin.display(description='Words')
    def words(self, obj):
        return len(obj.text.split())


@admin.register(models.PrivacySection)
class PrivacySectionAdmin(OrderedAdmin):
    list_display = ['title', 'anchor', 'is_visible']
    fields = ['title', 'text', 'anchor', 'is_visible']
