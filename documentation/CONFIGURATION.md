# Configuration

All settings come from environment variables, read from `.env` in development and from the server's `.env` with Docker. The upstream template's settings are listed in [UPSTREAM_README.md](UPSTREAM_README.md#configuration). The table below covers only what this project adds or changes.

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///db.sqlite3` | Upstream required it. A local SQLite file is now the default for quick editing. Docker sets PostgreSQL. |
| `TIME_ZONE` | `UTC` | Set `Asia/Kathmandu` so post dates fall on the right day. |
| `HEADLESS` | `False` | `True` in production: every path except `/admin/`, `/api/`, `/media/`, `/static/` and `/health/` redirects (301) to the same path on `FRONTEND_URL`, robots.txt disallows everything, and responses carry `X-Robots-Tag: noindex`. It also sets `SITE_INDEXABLE=False`. |
| `FRONTEND_URL` | empty | The public site, e.g. `https://prashantadhikari.com`. Target of headless redirects. |
| `CMS_PUBLIC_URL` | empty | The public origin the CMS is reached at: `https://prashantadhikari.com` when the admin shares the site's domain. Image URLs in the API are made absolute with it. Without it they are relative and the frontend cannot load them. |
| `SERVE_MEDIA` | `False` | `True` when nginx proxies `/media/` to the CMS instead of reading the folder with `alias`. Django then serves uploaded files itself (with `DEBUG` off it otherwise returns 404 for them). |
| `FRONTEND_REVALIDATE_URL` | empty | e.g. `https://prashantadhikari.com/api/revalidate`. Called after every content change. |
| `FRONTEND_REVALIDATE_SECRET` | empty | Shared secret for that call. Must equal `CMS_REVALIDATE_SECRET` on the frontend. Both revalidate values must be set, or no call is made. |
| `CMS_API_TOKEN` | empty | Shared secret the frontend uses to store contact messages. Must equal `CMS_API_TOKEN` on the frontend. Empty: the contact endpoint refuses every request. |
| `ADMIN_PASSWORD_HINT` | empty | Shown under the sign-in form after repeated failed attempts. Empty: no hint. Keep it vague: anyone who reaches the page can read it. |
| `ADMIN_HINT_AFTER` | `3` | Failed attempts from one connection before the hint shows. |
| `ADMIN_LOCKOUT_FAILURES` | `10` | Failed attempts from one connection before sign-in is locked. |
| `ADMIN_LOCKOUT_MINUTES` | `15` | How long the lockout and the failure count last. |
| `ADMIN_COOKIE_PATH` | `/` | `/admin` when the admin shares the site's domain, so public pages never get its cookies. No trailing slash. |

Generate secrets with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Production `.env` (example)

The admin is served on the site's own domain (prashantadhikari.com/admin/, see DEPLOYMENT.md).

```dotenv
SECRET_KEY=<random>
DEBUG=False
ALLOWED_HOSTS=prashantadhikari.com,localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=https://prashantadhikari.com
SECURE_HSTS_SECONDS=31536000
TIME_ZONE=Asia/Kathmandu
WEB_PORT=8055
POSTGRES_DB=portfolio
POSTGRES_USER=portfolio
POSTGRES_PASSWORD=<random>

HEADLESS=True
FRONTEND_URL=https://prashantadhikari.com
CMS_PUBLIC_URL=https://prashantadhikari.com
FRONTEND_REVALIDATE_URL=https://prashantadhikari.com/api/revalidate
FRONTEND_REVALIDATE_SECRET=<random A>
CMS_API_TOKEN=<random B>

ADMIN_COOKIE_PATH=/admin
ADMIN_PASSWORD_HINT=<optional>
```

On the site's server `.env`: `CMS_URL=https://prashantadhikari.com`, `CMS_REVALIDATE_SECRET=<random A>`, `CMS_API_TOKEN=<random B>`.

`localhost,127.0.0.1` in `ALLOWED_HOSTS` keep the container's health check working.
