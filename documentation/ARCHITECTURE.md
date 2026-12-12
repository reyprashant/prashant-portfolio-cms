# Architecture

## Two projects, one contract

| | Repository | Role |
| --- | --- | --- |
| Frontend | `reyprashant/prashant-portfolio` (Next.js 16) | Renders every page; owns design, routing, SEO markup, the contact form UI |
| CMS | `reyprashant/prashant-portfolio-cms` (Django 5.2) | Stores and edits content; serves it as JSON; stores contact messages |

The contract between them is the JSON in [API.md](API.md). Neither project imports code from the other.

The frontend still contains the content it had before the CMS existed (`src/data`, `src/content/blog`). That copy is its fallback when the CMS is unreachable, and the source of the CMS seed. It is not edited any more.

## Apps in this repository

```
upstream (unchanged)                   added
────────────────────                   ─────
core      profile, social links,       portfolio  content models for the Next.js site, admin,
          image library, education,               import_portfolio command, revalidation signals,
          skill groups                            headless middleware
blog      posts, categories, tags      api        JSON views and serializers, contact endpoint, tests
contact   contact submissions
projects  (hidden in the admin)
```

`portfolio` builds on upstream models instead of copying them:

- `SiteDetails` is one-to-one with `core.SiteProfile` and appears inline on the profile screen.
- `PostOrigin` is one-to-one with `blog.Post` and appears inline on the post screen.
- Image fields point at `core.Image`, so uploads share upstream's processing.

The admin classes subclass upstream's, so upstream improvements still apply.

### Content model

- **Page**: SEO for each route (fixed rows).
- **Section**: one row per section header, keyed `page.section` (fixed rows created by the import). The API returns a section's generic fields (eyebrow, heading lines, intro, body, two links, image). The frontend mapper (`src/lib/cms/content.ts`) turns them into each component's props. This keeps about 34 different section headers in one simple model.
- **List models**: Stat, FeatureCard, Programme, Pillar, Organisation, Testimonial, Role, Event, TimelineEntry, StoryChapter, Bio, PrivacySection. All share `Ordered` (order, visible) and most `ImageRef` (image, position).

### Request flow

1. A visitor requests a page. Next.js serves it from its prerendered cache.
2. The cache holds the result of `getContent()`, tagged `cms`, which called `GET /api/v1/content/` once.
3. The editor saves in the admin. `portfolio/signals.py` runs `request_revalidation()` after the commit, which calls `POST /api/revalidate` on the frontend.
4. The frontend expires the tag. The next request fetches fresh JSON and re-renders.

If step 3 fails, the cache still refreshes after 15 minutes. If the CMS is down at step 4, the frontend falls back to its built-in content for that render and retries a minute later.

## Admin for editors

- **Theme**: [Unfold](https://unfoldadmin.com) (MIT). `portfolio/admin_settings.py` holds colours, logo and the sidebar, which is grouped by website page. Every admin class inherits Unfold's `ModelAdmin`, and upstream classes are combined with it rather than edited.
- **Dashboard**: `portfolio/dashboard.py` (data) and `portfolio/admin_templates/admin/index.html` (template). Styles are in `portfolio/static/portfolio/admin.css` (prefix `pa-`), built on Unfold's colour variables. Unfold's CSS is precompiled, so new Tailwind classes would not exist.
- **Page editor**: `portfolio/page_map.py` describes each website page as an ordered list of blocks. `portfolio/page_editor.py` renders them at `/admin/pages/<page>/`.
- **Return to page**: `ReturnToPageMixin` sends every form back to its `?next=` address after Save. It only follows addresses on this host.
- **Edit mode on the site**: the frontend marks sections with `data-cms-edit="<page>.<block>"`, using the same ids as `page_map.py`. Its `EditMode` component adds buttons linking to `/admin/pages/<page>/#<block>`. When adding a block, add the id in both places.

## Adding a new kind of content

Example: a "Talks" list on the About page.

1. **Model**: add `Talk(Ordered, ImageRef)` to `portfolio/models.py`, register an `OrderedAdmin` for it in `portfolio/admin.py`, add `'portfolio.Talk'` to `WATCHED` in `portfolio/signals.py`, and run `makemigrations`. Add a block for it in `portfolio/page_map.py`, and a sidebar entry under "All content" in `portfolio/admin_settings.py`.
2. **API**: add it to the right function in `api/serializers.py` (for example `about()` → `'talks': [...]`), and extend the test in `api/tests.py`.
3. **Frontend types**: add the field to `CmsBundle` in `src/lib/cms/types.ts` and to `SiteContent` in `src/lib/cms/model.ts`.
4. **Frontend fallback**: add a default in `src/data/about.ts` and wire it in `src/lib/cms/defaults.ts`.
5. **Mapper**: map it in `mapBundle()` in `src/lib/cms/content.ts`.
6. **Component**: read it from `(await getContent()).about.talks`, and mark its section with `cmsEdit="about.talks"` for edit mode.

For a new section header only (no list), skip the model. Add the key to the frontend export (`scripts/cms/export-seed.ts`) for fresh installs. On an existing CMS, create the row with a data migration or `python manage.py shell -c "from portfolio.models import Section; Section.objects.create(key='about.talks', note='About: talks heading')"`: sections cannot be added from the admin, so that keys always match what the frontend asks for. Then do steps 2 to 6.
