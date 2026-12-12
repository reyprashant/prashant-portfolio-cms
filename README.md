# prashant-portfolio-cms

The content management system (CMS) for [prashantadhikari.com](https://prashantadhikari.com). Sign in at **prashantadhikari.com/admin/**. Every piece of text, every image, every list and every blog post on the site is edited here, in the Django admin. The public site itself is a separate Next.js app ([reyprashant/prashant-portfolio](https://github.com/reyprashant/prashant-portfolio)) that reads this CMS through a small JSON API.

This repository started as a clone of [hexa01/django-portfolio-template](https://github.com/hexa01/django-portfolio-template) by Sushan Poudel (MIT licence). The upstream apps are kept unchanged; this project adds two apps on top: `portfolio` and `api`.

```
 Admin (you) ──edit──▶  Django CMS  (prashantadhikari.com/admin/, routed by nginx)
                          │  PostgreSQL: content, posts, messages
                          │  media/: uploaded images (WebP)
                          │
          GET /api/v1/content/, /posts/   ◀── Next.js site (prashantadhikari.com)
          POST /api/v1/contact/           ◀── contact form (server-to-server, token)
                          │
                          └── after each save: POST /api/revalidate ──▶ site refreshes
```

## For editors

Sign in at **prashantadhikari.com/admin**. The admin is built for people who are not developers:

- **Dashboard:** key numbers (posts, unread messages, content items, images), a card for every website page, a "needs your attention" list, quick actions, recent changes and messages.
- **Page editor:** each website page shown block by block, in the order visitors see it, with the current text and pictures. Click anything to edit it; Save returns to the same place.
- **Edit on the website:** opens the real site with an orange Edit button on every section.
- **Lists:** drag to reorder; untick Visible to hide an item without deleting it.
- **Plain language** labels and help on every field, and a warning before you leave unsaved changes.

The guide for editors is [documentation/EDITING.md](documentation/EDITING.md).

## Run it locally (no Docker needed)

Requires Python 3.12 or newer.

```bash
git clone https://github.com/reyprashant/prashant-portfolio-cms && cd prashant-portfolio-cms
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
export SECRET_KEY=dev DEBUG=True TIME_ZONE=Asia/Kathmandu CMS_PUBLIC_URL=http://127.0.0.1:8055
.venv/bin/python manage.py migrate                 # SQLite file db.sqlite3 when DATABASE_URL is unset
.venv/bin/python manage.py import_portfolio        # load the site's current content and images
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver 127.0.0.1:8055
```

Open http://127.0.0.1:8055/admin/, or http://localhost:3000/admin/ when the Next.js app runs with `CMS_URL=http://127.0.0.1:8055` (it forwards /admin to the CMS in development; see the frontend's `docs/CMS.md`).

With Docker and PostgreSQL instead: `cp .env.example .env`, set the values, `docker compose up`, then run the same `import_portfolio` and `createsuperuser` with `docker compose exec web python manage.py ...`.

## Documentation

| File | Contents |
| --- | --- |
| [documentation/EDITING.md](documentation/EDITING.md) | Day-to-day editing: which screen changes what, images, posts, messages |
| [documentation/API.md](documentation/API.md) | The JSON API the frontend reads, field by field |
| [documentation/CONFIGURATION.md](documentation/CONFIGURATION.md) | Every environment variable |
| [documentation/DEPLOYMENT.md](documentation/DEPLOYMENT.md) | Running it on the server next to the site, nginx, HTTPS, backups |
| [documentation/ARCHITECTURE.md](documentation/ARCHITECTURE.md) | How the apps fit together and how to extend the content model |
| [documentation/UPSTREAM_README.md](documentation/UPSTREAM_README.md) | The original template's README |

## Project layout

```
portfolio/   content models, admin (Unfold theme), dashboard, page editor, sign-in protection,
             import command, revalidation signals, headless middleware
  page_map.py          every website page block by block (drives the page editor and edit mode)
  admin_settings.py    admin look and sidebar
  admin_templates/     dashboard template
  seed/      the site's content exported from the frontend (portfolio.json + images)
api/         JSON views and serializers for the frontend, tests
core/ blog/ contact/ projects/   upstream apps (profile, image library, posts, messages)
config/      settings and URLs
```

## Dependencies

Installs use `requirements.txt` (pinned, including `django-unfold==0.112.0` for the admin theme). `pyproject.toml` lists the same packages for Poetry; run `poetry lock` once to bring `poetry.lock` up to date with it.

## Tests

```bash
SECRET_KEY=dev .venv/bin/python manage.py test
```

The `api` tests cover the import, the API contract, the contact endpoint, headless mode, revalidation, every admin screen, sign-in (hint, lockout), the dashboard, every page editor and the return-to-page flow. Two upstream tests use PostgreSQL full-text search and fail on SQLite; they pass on PostgreSQL.

## Licence

MIT, as the upstream template. See [LICENSE](LICENSE).
