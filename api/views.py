"""JSON API for the Next.js frontend.

Read endpoints are public and return only published content (the same content the public site shows).
The contact endpoint is server-to-server: the frontend's server action calls it with ``CMS_API_TOKEN``.
See documentation/API.md.
"""

import hashlib
import hmac
import json
from datetime import timedelta

from django.conf import settings
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.cache import cache_control
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from blog.models import Post
from contact.models import ContactSubmission

from . import serializers

RATE_LIMIT = 5  # stored messages per client address per hour; the frontend limits first
MAX_FIELD = {'name': 100, 'email': 254, 'organisation': 150, 'topic': 150, 'message': 5000}


def _json(data, status=200):
    return JsonResponse(data, status=status, json_dumps_params={'ensure_ascii': False})


@require_GET
@cache_control(public=True, max_age=60)
def content(request):
    return _json(serializers.bundle())


@require_GET
@cache_control(public=True, max_age=60)
def posts(request):
    return _json({'posts': [serializers.post_summary(p) for p in serializers.published_posts()]})


@require_GET
@cache_control(public=True, max_age=60)
def post(request, slug):
    found = serializers.published_posts().filter(slug=slug).first()
    if found is None:
        raise Http404('No published post with that address.')
    return _json(serializers.post_detail(found))


def _authorised(request):
    token = getattr(settings, 'CMS_API_TOKEN', '')
    sent = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
    return bool(token) and hmac.compare_digest(sent, token)


@csrf_exempt  # token-authenticated server-to-server call, no browser session involved
@require_POST
def contact(request):
    if not _authorised(request):
        return _json({'error': 'unauthorised'}, status=401)
    try:
        data = json.loads(request.body or b'{}')
    except json.JSONDecodeError:
        return _json({'error': 'invalid JSON'}, status=400)

    fields = {key: str(data.get(key, '')).strip()[:limit] for key, limit in MAX_FIELD.items()}
    if not fields['name'] or '@' not in fields['email'] or not fields['message']:
        return _json({'error': 'name, email and message are required'}, status=400)

    # The frontend passes the visitor's address; only a salted hash is stored, for rate limiting.
    client = str(data.get('clientIp', ''))[:64]
    ip_hash = hashlib.sha256(f'{settings.SECRET_KEY}:{client}'.encode()).hexdigest()
    recent = ContactSubmission.objects.filter(ip_hash=ip_hash, created_at__gte=timezone.now() - timedelta(hours=1))
    if client and recent.count() >= RATE_LIMIT:
        return _json({'error': 'rate limited'}, status=429)

    message = fields['message']
    if fields['organisation']:
        message = f'Organisation: {fields["organisation"]}\n\n{message}'
    submission = ContactSubmission.objects.create(
        name=fields['name'], email=fields['email'], subject=fields['topic'], message=message, ip_hash=ip_hash,
    )
    return _json({'ok': True, 'id': submission.pk}, status=201)


@require_GET
def health(request):
    """Liveness for the frontend and monitoring: database reachable, latest content change."""
    latest = Post.objects.order_by('-id').values_list('id', flat=True).first()
    return _json({'ok': True, 'latestPostId': latest})
