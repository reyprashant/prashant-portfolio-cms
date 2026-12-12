# API

Base path: `/api/v1/`. JSON, UTF-8. Code: `api/views.py` (endpoints) and `api/serializers.py` (shapes).

The frontend's TypeScript mirror of these shapes is `src/lib/cms/types.ts` in the frontend repository. When a field is added here, add it there and map it in `src/lib/cms/content.ts`. The tests in `api/tests.py` check the contract.

## Read endpoints (public)

They return only what the public site shows: visible rows and published posts. Responses carry `Cache-Control: public, max-age=60`.

### `GET /api/v1/content/`

Everything the site renders except post bodies, in one response.

```jsonc
{
  "version": 1,
  "generatedAt": "2026-12-14T09:00:00+05:45",
  "site":      { "name", "monogram", "jobTitle", "description", "location", "locality", "country",
                 "roles": [], "knowsAbout": [], "languages": [], "alumniOf", "portrait": ImageAsset,
                 "social": [NavLink], "places": [NavLink],
                 "contact": { "email", "workEmail", "phone" } },
  "pages":     { "home": PageSeo, "about": PageSeo, "work", "community", "blog", "contact", "privacy" },
  "home":      { "hero": {...}, "stats": [], "whatIDo": Section+cards, "programmes": Section+items,
                 "communityBand": Section+pillars, "zenoxFeature": Section, "organisations": Section+items,
                 "testimonials": Section+items, "latestPosts": Section, "footerCta": Section },
  "work":      { "hero", "venturesHead", "ventures": [Role], "earlierRoles": Section+items, "cta" },
  "community": { "hero", "currentRoles", "pastRoles", "events": Section+items, "cta" },
  "about":     { "hero", "chapters": [], "timeline", "howIWork", "education", "skills", "bios", "cta" },
  "blog":      { "hero", "empty", "postFooter", "cta", "posts": [PostSummary] },
  "contact":   { "hero", "direct", "formUnavailable" },
  "privacy":   { "hero", "sections": [{ "id", "title", "paragraphs": [] }] },
  "notFound":  Section
}
```

**Section** (one `portfolio.Section` row):

```jsonc
{ "eyebrow": "", "headingLines": ["LINE ONE", "LINE TWO"], "accentLine": 1,   // 0-based; absent = none
  "intro": "", "body": "", "cta": Cta | null, "secondary": Cta | null, "image": ImageAsset | null }
```

**ImageAsset**: `{ "src": "https://cms.../media/library/...webp", "alt", "width", "height", "position"? }`. `src` is absolute when `CMS_PUBLIC_URL` is set.

**Cta**: `{ "label", "href", "external"? }` (`external` is true for `http(s)://` links).

**Role**: `{ "id"?, "organisation", "role", "dates", "about"?, "points": [], "link"?: Cta, "image"?: ImageAsset }`.

**PageSeo**: `{ "title", "description", "path", "label", "updated": "YYYY-MM-DD" }`.

### `GET /api/v1/posts/`

`{ "posts": [PostSummary] }`, newest first.

**PostSummary**: `{ "slug", "title", "description", "date", "updated"?, "category"?, "tags": [], "readingMinutes", "cover"?: ImageAsset, "originallyPublished"?: { "publication", "organisation"?, "url"?, "note"? } }`.

`description` is the post's SEO description, or its excerpt.

### `GET /api/v1/posts/<slug>/`

A PostSummary plus `"html"` (the rendered Markdown, image addresses absolute), `"toc"` (`[{ "id", "name", "level" }]`) and `"canonicalUrl"` when the post names an original address. 404 for drafts, scheduled posts and unknown slugs.

### `GET /api/v1/health/`

`{ "ok": true, "latestPostId": 2 }`. For monitoring.

## Write endpoint (server-to-server)

### `POST /api/v1/contact/`

Stores a contact form message (Contact > Contact submissions in the admin).

```
Authorization: Bearer <CMS_API_TOKEN>
Content-Type: application/json

{ "name": "...", "email": "...", "organisation": "...", "topic": "...", "message": "...", "clientIp": "..." }
```

| Status | Meaning |
| --- | --- |
| 201 | Stored: `{ "ok": true, "id": 12 }` |
| 400 | Invalid JSON, or name, email or message missing |
| 401 | Missing or wrong token |
| 429 | More than 5 messages from the same client address in an hour |

`clientIp` is only hashed with the secret key for the rate limit; the address itself is not stored. The frontend validates, rate-limits and spam-checks the form before calling this.

## Frontend revalidation (outgoing)

After any save or delete of content the API exposes (see `WATCHED` in `portfolio/signals.py`), once the database transaction commits, the CMS sends:

```
POST <FRONTEND_REVALIDATE_URL>
Authorization: Bearer <FRONTEND_REVALIDATE_SECRET>
{ "tags": ["cms"], "reason": "portfolio.Section changed" }
```

It runs in a background thread with a 5-second timeout, and failures are only logged. The frontend also refreshes on its own every 15 minutes.
