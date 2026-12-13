"""Serve uploaded files (/media/...) from Django when nginx does not.

Django only serves MEDIA_ROOT itself with DEBUG on. On a server where nginx simply proxies /media/ to the CMS
(no ``alias``), set ``SERVE_MEDIA=True`` and this view serves them instead. Fine for a portfolio's traffic;
nginx reading the folder directly is faster if that ever matters.

Uploads are treated as untrusted: the browser must not guess their type or run anything inside them.
"""

import mimetypes

from django.conf import settings
from django.views.static import serve

# Python 3.12 (the Docker image) has no built-in type for these, and python:*-slim ships no /etc/mime.types,
# so they would go out as application/octet-stream. With nosniff the browser then downloads them.
for _type, _ext in (('image/webp', '.webp'), ('image/avif', '.avif')):
    mimetypes.add_type(_type, _ext)

MAX_AGE = 30 * 24 * 60 * 60  # 30 days; uploaded file names change when the file changes


def serve_media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response['Cache-Control'] = f'public, max-age={MAX_AGE}'
    response['X-Content-Type-Options'] = 'nosniff'
    response['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox"
    return response
