"""Tell the Next.js frontend that content changed, so it refreshes its cached copy.

The frontend caches the content bundle (tag "cms"). After any admin save or delete, this posts to
``FRONTEND_REVALIDATE_URL`` with the shared ``FRONTEND_REVALIDATE_SECRET``. The call runs after the database
commit, in a background thread, with a short timeout: a slow or offline frontend never slows the admin down, and
the frontend also refreshes on its own every 15 minutes.
"""

import json
import logging
import threading
import urllib.request

from django.conf import settings
from django.db import transaction

logger = logging.getLogger(__name__)

_suppressed = threading.local()


class suppressed:
    """Context manager: no revalidation calls inside (bulk imports send one at the end instead)."""

    def __enter__(self):
        _suppressed.active = True

    def __exit__(self, *exc):
        _suppressed.active = False


def _post(url, secret, reason):
    body = json.dumps({'tags': ['cms'], 'reason': reason}).encode()
    request = urllib.request.Request(
        url, data=body, method='POST',
        headers={'Content-Type': 'application/json', 'Authorization': f'Bearer {secret}'},
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            if response.status >= 300:
                logger.warning('Frontend revalidation returned %s', response.status)
    except Exception as error:  # network errors, timeouts, HTTP errors: log and move on
        logger.warning('Frontend revalidation failed: %s', error)


def request_revalidation(reason='content changed'):
    if getattr(_suppressed, 'active', False):
        return
    url = getattr(settings, 'FRONTEND_REVALIDATE_URL', '')
    secret = getattr(settings, 'FRONTEND_REVALIDATE_SECRET', '')
    if not url or not secret:
        return
    transaction.on_commit(lambda: threading.Thread(target=_post, args=(url, secret, reason), daemon=True).start())
