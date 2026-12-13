"""Serve uploaded files (/media/...) from Django when nginx does not.

Django only serves MEDIA_ROOT itself with DEBUG on. On a server where nginx simply proxies /media/ to the CMS
(no ``alias``), set ``SERVE_MEDIA=True`` and this view serves them instead. Fine for a portfolio's traffic;
nginx reading the folder directly is faster if that ever matters.

Uploads are treated as untrusted: the browser must not guess their type or run anything inside them.
"""

from django.conf import settings
from django.views.static import serve

MAX_AGE = 30 * 24 * 60 * 60  # 30 days; uploaded file names change when the file changes


def serve_media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response['Cache-Control'] = f'public, max-age={MAX_AGE}'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox"
    return response
