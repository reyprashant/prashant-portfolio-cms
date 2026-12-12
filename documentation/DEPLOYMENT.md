# Deployment

The CMS runs on the same server as prashantadhikari.com, at **cms.prashantadhikari.com**, in its own Docker Compose project (Django with Gunicorn, plus PostgreSQL 16). nginx on the host terminates HTTPS, proxies to the CMS on `127.0.0.1:8055` and serves uploads from disk.

```
                 ┌──────────────── server (nginx, HTTPS) ────────────────┐
browser ──▶ prashantadhikari.com      ──▶ 127.0.0.1:3000  Next.js site     │
editor  ──▶ cms.prashantadhikari.com  ──▶ 127.0.0.1:8055  Django CMS ─▶ db │
                         /media/      ──▶ /srv/prashant-portfolio-cms/media │
                 └────────────────────────────────────────────────────────┘
```

## 1. DNS

Add an **A record** `cms` pointing to the server's IP (the same IP as the main site), in Namecheap under *Advanced DNS*. Wait until `dig +short cms.prashantadhikari.com` returns the IP.

## 2. Code and settings

```bash
sudo mkdir -p /srv && cd /srv
sudo git clone https://github.com/reyprashant/prashant-portfolio-cms && sudo chown -R $USER: prashant-portfolio-cms
cd prashant-portfolio-cms
cp .env.example .env        # fill in the production values: see CONFIGURATION.md
mkdir -p media
```

Set `APP_UID`/`APP_GID` in `.env` to `id -u`/`id -g` of the user that owns `media/`.

## 3. Start, import, create the admin user

```bash
docker compose -f docker-compose.server.yml up -d --build      # migrations run on start
docker compose -f docker-compose.server.yml exec web python manage.py import_portfolio
docker compose -f docker-compose.server.yml exec web python manage.py createsuperuser
curl -s http://127.0.0.1:8055/api/v1/health/                    # {"ok": true, ...}
```

`import_portfolio` loads the content and images in `portfolio/seed/`. Run it once; after that, edit in the admin. Re-running it needs `--replace` and overwrites admin edits.

## 4. nginx and HTTPS

```bash
sudo cp deploy/nginx-cms.conf /etc/nginx/sites-available/cms.prashantadhikari.com
sudo ln -s /etc/nginx/sites-available/cms.prashantadhikari.com /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d cms.prashantadhikari.com --redirect
```

Check: `https://cms.prashantadhikari.com/admin/` shows the login page, `/` redirects to prashantadhikari.com, and `/api/v1/content/` returns JSON.

## 5. Connect the site

In the frontend's server `.env` (see its `docs/CMS.md`):

```dotenv
CMS_URL=https://cms.prashantadhikari.com
CMS_API_TOKEN=<same as CMS_API_TOKEN here>
CMS_REVALIDATE_SECRET=<same as FRONTEND_REVALIDATE_SECRET here>
```

Rebuild the frontend (`docker compose up --build -d`): `CMS_URL` is needed at build time so images from the CMS host are allowed.

Test the loop: change a section heading in the admin, reload the page on the site, and the change shows. The CMS log shows nothing on success; on failure it logs `Frontend revalidation failed`.

## Updating

```bash
cd /srv/prashant-portfolio-cms && git pull
docker compose -f docker-compose.server.yml up -d --build
```

To take upstream template fixes: `git fetch upstream && git merge upstream/main`. Upstream files were not edited apart from `config/settings.py`, `config/urls.py`, `.gitignore` and `.env.example`, so merges stay small.

## Backups

The upstream script backs up the database and `media/` daily and keeps 7 days:

```
15 3 * * * cd /srv/prashant-portfolio-cms && ./deploy/backup.sh >> backups/backup.log 2>&1
```

Copy `backups/` off the server now and then.

## If the CMS is down

The site keeps working. Pages already cached keep their content. A page that has to be rebuilt while the CMS is unreachable uses the content built into the frontend, and checks the CMS again a minute later. The contact form still emails messages if Resend is configured; otherwise it shows its error message until the CMS is back.
