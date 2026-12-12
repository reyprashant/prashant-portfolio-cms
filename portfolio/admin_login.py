"""Admin sign-in with a password hint after repeated failures, and a lockout.

Wraps the admin's login view (installed in portfolio/admin.py). Behaviour, all set in the environment:

* After ``ADMIN_HINT_AFTER`` failed attempts (default 3) from the same connection within
  ``ADMIN_LOCKOUT_MINUTES``, the login page shows ``ADMIN_PASSWORD_HINT`` under the form. No hint is shown when
  the variable is empty. The hint lives only in the server's environment, never in the repository.
* After ``ADMIN_LOCKOUT_FAILURES`` failed attempts (default 10) the connection is locked out for
  ``ADMIN_LOCKOUT_MINUTES`` (default 15): sign-in attempts get HTTP 429 without the password being checked.
* A successful sign-in clears the count.

Connections are identified by a salted hash of the client address (the last X-Forwarded-For entry, which the
proxy adds, or REMOTE_ADDR).
"""

import hashlib
from datetime import timedelta

from django.conf import settings
from django.shortcuts import render
from django.template.response import TemplateResponse
from django.utils import timezone

from .models import FailedLogin

LOGIN_TEMPLATE = 'portfolio/admin_login.html'


def _setting(name, default):
    return getattr(settings, name, default)


def client_key(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    ip = forwarded.split(',')[-1].strip() if forwarded else request.META.get('REMOTE_ADDR', '')
    return hashlib.sha256(f'{settings.SECRET_KEY}:admin-login:{ip}'.encode()).hexdigest()


def recent_failures(key):
    since = timezone.now() - timedelta(minutes=_setting('ADMIN_LOCKOUT_MINUTES', 15))
    FailedLogin.objects.filter(created_at__lt=since).delete()  # keep the table small
    return FailedLogin.objects.filter(ip_hash=key, created_at__gte=since).count()


def wrap_login(original_login):
    def login(request, extra_context=None):
        key = client_key(request)
        failures = recent_failures(key)
        lockout_after = _setting('ADMIN_LOCKOUT_FAILURES', 10)
        minutes = _setting('ADMIN_LOCKOUT_MINUTES', 15)

        if request.method == 'POST' and failures >= lockout_after:
            from django.contrib import admin

            context = {**admin.site.each_context(request), 'locked_out': True, 'minutes': minutes,
                       'title': 'Too many attempts'}
            return render(request, LOGIN_TEMPLATE, context, status=429)

        response = original_login(request, extra_context=extra_context)

        if request.method == 'POST':
            signed_in = response.status_code in (301, 302) and request.user.is_authenticated
            if signed_in:
                FailedLogin.objects.filter(ip_hash=key).delete()
            else:
                FailedLogin.objects.create(ip_hash=key)
                failures += 1

        hint = _setting('ADMIN_PASSWORD_HINT', '')
        if isinstance(response, TemplateResponse) and response.context_data is not None:
            show_hint = bool(hint) and failures >= _setting('ADMIN_HINT_AFTER', 3)
            response.context_data.update({
                'password_hint': hint if show_hint else '',
                'attempts_left': max(0, lockout_after - failures) if failures else None,
            })
        return response

    return login
