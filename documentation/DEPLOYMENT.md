# Deployment

The CMS runs on the same server as the site and on the **same domain**:

```
https://prashantadhikari.com/          ─▶ Next.js site    (127.0.0.1:3000)
https://prashantadhikari.com/admin/    ─▶ Django CMS      (127.0.0.1:8055)  sign in, dashboard
https://prashantadhikari.com/static/   ─▶ Django CMS      admin CSS and JavaScript
https://prashantadhikari.com/media/    ─▶ media/ on disk  uploaded images
https://prashantadhikari.com/api/v1/   ─▶ Django CMS      content the site reads
```

nginx on the host terminates HTTPS and routes by path. The CMS runs in its own Docker Compose project (Django with Gunicorn, plus PostgreSQL 16). No new DNS record or certificate is needed.

`www.prashantadhikari.com/admin` redirects to `prashantadhikari.com/admin/`, like every other `www` address.

## 1. Code and settings

```bash
sudo mkdir -p /srv && cd /srv
sudo git clone https://github.com/reyprashant/prashant-portfolio-cms && sudo chown -R $USER: prashant-portfolio-cms
cd prashant-portfolio-cms
cp .env.example .env        # fill in the production values: CONFIGURATION.md has the full example
mkdir -p media
```

Set `APP_UID`/`APP_GID` in `.env` to `id -u`/`id -g` of the user that owns `media/`.

## 2. Start, import, create the admin user

```bash
docker compose -f docker-compose.server.yml up -d --build      # migrations run on start
docker compose -f docker-compose.server.yml exec web python manage.py import_portfolio
curl -s http://127.0.0.1:8055/api/v1/health/                    # {"ok": true, ...}
```

Create the admin account. Type the password into the command yourself; it is not stored anywhere in the repository:

```bash
docker compose -f docker-compose.server.yml exec \
  -e DJANGO_SUPERUSER_USERNAME=prashant \
  -e DJANGO_SUPERUSER_EMAIL=prashantadhikari1216@gmail.com \
  -e DJANGO_SUPERUSER_PASSWORD='<your password>' \
  web python manage.py createsuperuser --noinput
```

To change it later: sign in, then **Change password** at the top right. Or run `docker compose -f docker-compose.server.yml exec web python manage.py changepassword prashant`.

## 3. nginx

Open the site's nginx file (`/etc/nginx/sites-available/prashantadhikari.com`). Inside the HTTPS `server` block for `prashantadhikari.com`, paste the location blocks from [deploy/nginx-admin-locations.conf](../deploy/nginx-admin-locations.conf) above the existing `location / { ... proxy_pass http://127.0.0.1:3000; }`. Then:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

Check:

- `https://prashantadhikari.com/admin` shows the sign-in page;
- `https://prashantadhikari.com/api/v1/content/` returns JSON;
- the site's pages still load.

## 4. Connect the site

In the site's server `.env`:

```dotenv
CMS_URL=https://prashantadhikari.com
CMS_API_TOKEN=<same as CMS_API_TOKEN in the CMS .env>
CMS_REVALIDATE_SECRET=<same as FRONTEND_REVALIDATE_SECRET in the CMS .env>
```

Rebuild the site (`docker compose up --build -d` in its folder). Then test the loop: change a section heading in the admin and reload the page. If it does not change, the CMS log shows `Frontend revalidation failed`.

## Sign-in protection

- After `ADMIN_HINT_AFTER` (3) wrong passwords from one connection, the sign-in page shows `ADMIN_PASSWORD_HINT`, if one is set.
- After `ADMIN_LOCKOUT_FAILURES` (10), that connection cannot sign in for `ADMIN_LOCKOUT_MINUTES` (15).
- A successful sign-in resets the count.

A hint makes the password easier to guess for anyone who reaches the page. Keep it vague, or leave `ADMIN_PASSWORD_HINT` empty.

## Updating

```bash
cd /srv/prashant-portfolio-cms && git pull
docker compose -f docker-compose.server.yml up -d --build
```

To take upstream template fixes: `git fetch upstream && git merge upstream/main`. Upstream files were only touched in `config/settings.py`, `config/urls.py`, `.gitignore` and `.env.example`, so merges stay small.

## Backups

The upstream script backs up the database and `media/` daily and keeps 7 days:

```
15 3 * * * cd /srv/prashant-portfolio-cms && ./deploy/backup.sh >> backups/backup.log 2>&1
```

Copy `backups/` off the server now and then.

## If the CMS is down

The site keeps working. Cached pages keep their content. A page rebuilt while the CMS is unreachable uses the content built into the site, and tries the CMS again a minute later. `/admin/` shows nginx's 502 page until the CMS is back.
