"""Headless mode: the CMS host serves the admin, the API and uploads, and nothing else.

The upstream template renders its own public pages (home, blog, projects...). When this Django project is used as
the CMS for the Next.js site, those pages would duplicate the real site, so with ``HEADLESS=True`` every other
path redirects to the same path on ``FRONTEND_URL``, and robots.txt asks search engines not to crawl the CMS host.
"""

from django.conf import settings
from django.http import HttpResponse, HttpResponsePermanentRedirect

ALLOWED_PREFIXES = ('/admin/', '/api/', '/media/', '/static/', '/health/')


class HeadlessMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if getattr(settings, 'HEADLESS', False):
            path = request.path
            if path == '/robots.txt':
                return HttpResponse('User-agent: *\nDisallow: /\n', content_type='text/plain')
            if not path.startswith(ALLOWED_PREFIXES):
                frontend = getattr(settings, 'FRONTEND_URL', '').rstrip('/')
                if frontend:
                    return HttpResponsePermanentRedirect(f'{frontend}{request.get_full_path()}')
        response = self.get_response(request)
        if getattr(settings, 'HEADLESS', False):
            response.headers.setdefault('X-Robots-Tag', 'noindex, nofollow')
        return response
