"""The website, page by page, block by block, in the order visitors see it.

The page editor (portfolio/page_editor.py) renders each page from this map, so editors find content where it is
on the site, not by database table. Each block has an ``id`` that is also its anchor in the page editor
(/admin/pages/<page>/#<id>). The Next.js site marks the same ids with ``data-cms-edit`` for edit mode, so keep
them in step with the frontend.

Block kinds:
    section  one portfolio.Section row (heading, intro, buttons, image), optionally with a list underneath
    list     rows of one model, optionally filtered; "add" presets fields for new rows
    hero     the home page top: profile tagline, site details (H1, photos) and the home.hero section
    profile  core.SiteProfile with its social links and contact details
    record   the first row of a model (education)
    posts    blog posts
    messages contact form messages
"""

from django.db.models import Q


def lst(model, *, filter=None, add=None, title=None, help=None, label=None, subtitle=None):
    return {'model': model, 'filter': filter or {}, 'add': add or {}, 'title': title, 'help': help,
            'label': label, 'subtitle': subtitle}


PAGES = {
    'home': {
        'title': 'Home page', 'path': '/', 'icon': 'home',
        'intro': 'The first page visitors see. Blocks are listed top to bottom, as on the website.',
        'blocks': [
            {'id': 'home.hero', 'kind': 'hero', 'title': 'Top of the page',
             'help': 'Your name and role, the big tagline, the two buttons and your photo.'},
            {'id': 'home.stats', 'kind': 'list', 'title': 'Numbers strip',
             'help': 'The four big numbers under the photo.',
             'list': lst('portfolio.stat', label='value', subtitle='label')},
            {'id': 'home.whatIDo', 'kind': 'section', 'key': 'home.whatIDo', 'title': 'What I do',
             'help': 'Heading, intro and the three cards.',
             'list': lst('portfolio.featurecard', title='Cards', label='title', subtitle='category')},
            {'id': 'home.programmes', 'kind': 'section', 'key': 'home.programmes', 'title': 'Numbers and programmes',
             'list': lst('portfolio.programme', title='Programmes', label='name', subtitle='figure')},
            {'id': 'home.organisations', 'kind': 'section', 'key': 'home.organisations', 'title': 'Organisations',
             'list': lst('portfolio.organisation', title='Organisations', label='name', subtitle='role')},
            {'id': 'home.communityBand', 'kind': 'section', 'key': 'home.communityBand', 'title': 'Community band',
             'help': 'Dark band with a photo and three short points.',
             'list': lst('portfolio.pillar', filter={'group': 'community'}, add={'group': 'community'},
                         title='Points', label='title')},
            {'id': 'home.testimonials', 'kind': 'section', 'key': 'home.testimonials', 'title': 'Testimonials',
             'list': lst('portfolio.testimonial', title='Quotes', label='name', subtitle='role')},
            {'id': 'home.zenoxFeature', 'kind': 'section', 'key': 'home.zenoxFeature', 'title': 'Zenox Academy feature',
             'help': 'Intro is the main paragraph; "body" is the line with the programme dates.'},
            {'id': 'home.latestPosts', 'kind': 'section', 'key': 'home.latestPosts', 'title': 'Latest blog posts',
             'help': 'The three newest published posts appear here automatically.'},
        ],
    },
    'about': {
        'title': 'About page', 'path': '/about', 'icon': 'person',
        'blocks': [
            {'id': 'about.hero', 'kind': 'section', 'key': 'about.hero', 'title': 'Page heading'},
            {'id': 'about.chapters', 'kind': 'list', 'title': 'My story',
             'help': 'Three chapters with a photo each. Separate paragraphs with an empty line.',
             'list': lst('portfolio.storychapter', label='title', subtitle='eyebrow')},
            {'id': 'about.timeline', 'kind': 'section', 'key': 'about.timeline', 'title': 'Timeline',
             'list': lst('portfolio.timelineentry', title='Years', label='year')},
            {'id': 'about.howIWork', 'kind': 'section', 'key': 'about.howIWork', 'title': 'How I work',
             'list': lst('portfolio.pillar', filter={'group': 'how_i_work'}, add={'group': 'how_i_work'},
                         title='Rules', label='title')},
            {'id': 'about.education', 'kind': 'record', 'model': 'core.education', 'title': 'Education'},
            {'id': 'about.skills', 'kind': 'list', 'title': 'Skills and tools',
             'list': lst('core.skillgroup', label='name', subtitle='items')},
            {'id': 'about.bios', 'kind': 'section', 'key': 'about.bios', 'title': 'Short bios',
             'list': lst('portfolio.bio', title='Bios', label='label')},
            {'id': 'about.cta', 'kind': 'section', 'key': 'about.cta', 'title': 'Closing call to action'},
        ],
    },
    'work': {
        'title': 'Work page', 'path': '/work', 'icon': 'work',
        'blocks': [
            {'id': 'work.hero', 'kind': 'section', 'key': 'work.hero', 'title': 'Page heading'},
            {'id': 'work.ventures', 'kind': 'section', 'key': 'work.ventures', 'title': 'Where I work today',
             'list': lst('portfolio.role', filter={'section': 'venture'}, add={'section': 'venture'},
                         title='Current roles', label='organisation', subtitle='role')},
            {'id': 'work.earlierRoles', 'kind': 'section', 'key': 'work.earlierRoles', 'title': 'Earlier roles',
             'list': lst('portfolio.role', filter={'section': 'earlier'}, add={'section': 'earlier'},
                         title='Roles', label='organisation', subtitle='role')},
            {'id': 'work.cta', 'kind': 'section', 'key': 'work.cta', 'title': 'Closing call to action'},
        ],
    },
    'community': {
        'title': 'Community page', 'path': '/community', 'icon': 'groups',
        'blocks': [
            {'id': 'community.hero', 'kind': 'section', 'key': 'community.hero', 'title': 'Page heading and photo'},
            {'id': 'community.currentRoles', 'kind': 'section', 'key': 'community.currentRoles',
             'title': 'Where I show up now',
             'list': lst('portfolio.role', filter={'section': 'community_current'},
                         add={'section': 'community_current'}, title='Roles', label='organisation', subtitle='role')},
            {'id': 'community.pastRoles', 'kind': 'section', 'key': 'community.pastRoles', 'title': 'Groups I have led',
             'list': lst('portfolio.role', filter={'section': 'community_past'},
                         add={'section': 'community_past'}, title='Roles', label='organisation', subtitle='role')},
            {'id': 'community.events', 'kind': 'section', 'key': 'community.events', 'title': 'Events',
             'help': 'The first event is shown first: keep the latest at the top.',
             'list': lst('portfolio.event', title='Events', label='name', subtitle='role')},
            {'id': 'community.cta', 'kind': 'section', 'key': 'community.cta', 'title': 'Closing call to action'},
        ],
    },
    'blog': {
        'title': 'Blog page', 'path': '/blog', 'icon': 'article',
        'blocks': [
            {'id': 'blog.hero', 'kind': 'section', 'key': 'blog.hero', 'title': 'Page heading'},
            {'id': 'blog.posts', 'kind': 'posts', 'title': 'Posts',
             'help': 'Published posts appear on the blog page newest first. Drafts stay hidden.'},
            {'id': 'blog.empty', 'kind': 'section', 'key': 'blog.empty', 'title': 'When there are no posts'},
            {'id': 'blog.postFooter', 'kind': 'section', 'key': 'blog.postFooter', 'title': 'Under each post'},
            {'id': 'blog.cta', 'kind': 'section', 'key': 'blog.cta', 'title': 'Closing call to action'},
        ],
    },
    'contact': {
        'title': 'Contact page', 'path': '/contact', 'icon': 'call',
        'blocks': [
            {'id': 'contact.hero', 'kind': 'section', 'key': 'contact.hero', 'title': 'Page heading'},
            {'id': 'contact.direct', 'kind': 'profile', 'key': 'contact.direct', 'title': 'Direct contact details',
             'help': 'Emails, phone and the social logos shown beside the form.'},
            {'id': 'contact.formUnavailable', 'kind': 'section', 'key': 'contact.formUnavailable',
             'title': 'If the form is switched off'},
            {'id': 'contact.messages', 'kind': 'messages', 'title': 'Messages people sent'},
        ],
    },
    'privacy': {
        'title': 'Privacy page', 'path': '/privacy', 'icon': 'shield',
        'blocks': [
            {'id': 'privacy.hero', 'kind': 'section', 'key': 'privacy.hero', 'title': 'Page heading',
             'help': '"Body" holds the "last updated" date.'},
            {'id': 'privacy.sections', 'kind': 'list', 'title': 'Sections',
             'list': lst('portfolio.privacysection', label='title')},
        ],
    },
    'site': {
        'title': 'Every page', 'path': '/', 'icon': 'web',
        'intro': 'Content shared by all pages: your profile, the footer and the "page not found" page.',
        'blocks': [
            {'id': 'site.profile', 'kind': 'profile', 'title': 'Your profile',
             'help': 'Name, job title, emails, social links, roles and the home page photos.'},
            {'id': 'site.footerCta', 'kind': 'section', 'key': 'site.footerCta', 'title': 'Footer call to action',
             'list': lst('portfolio.organisation', filter={'in_footer': True}, title='Footer "Places" links',
                         label='name')},
            {'id': 'site.notFound', 'kind': 'section', 'key': 'site.notFound', 'title': '"Page not found" page'},
            {'id': 'site.seo', 'kind': 'list', 'title': 'Search titles and descriptions (SEO)',
             'help': 'What Google shows for each page.',
             'list': lst('portfolio.page', label='seo_title', subtitle='key')},
        ],
    },
}

# Which page and block each Section key lives on (for links from the "All section texts" list).
SECTION_HOME = {block['key']: (page_key, block['id'])
                for page_key, page in PAGES.items() for block in page['blocks'] if block.get('key')}


def filter_q(spec):
    return Q(**spec['filter']) if spec.get('filter') else Q()
