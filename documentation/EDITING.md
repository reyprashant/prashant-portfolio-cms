# Editing the site

Sign in at https://prashantadhikari.com/admin/ with your username. After three wrong passwords the page shows your password hint; after ten, sign-in pauses for 15 minutes. Every save appears on prashantadhikari.com within a few seconds. Reload the page to see it.

## Where things live

**Your details: Core > Site profile.** Name, job title (the "role" field), tagline (the line under the big home heading), personal email, location and social links (the logos in the footer and on the contact page) are at the top. The **Site details** box below holds the work email, phone (shown only when filled in), current roles (one per line, primary first), languages, topics for search engines, the home page H1, and the two hero photos.

**Page titles for Google: Portfolio site > Pages.** One row per page. The search description should be 140 to 160 characters; the list shows the count. Change "updated" when the page's content really changes, so the sitemap stays honest.

**Headings, intros and buttons: Portfolio site > Sections.** Every section of every page has one row, named by page and section (`home.whatIDo`, `community.events`...). Filter by page on the right. In a section:

- **Eyebrow**: the small label above the heading.
- **Heading**: one line per line, usually in capitals.
- **Accent line**: which line is orange (1 or 2), or empty for none.
- **Intro / body**: the paragraph(s). Some sections use body for a second line, for example the Zenox programme dates or the privacy policy's "last updated" date.
- **Button text and link**: a path like `/contact` or a full `https://` address.
- **Image**: for the sections that show one (community band, Zenox feature, community page photo).

The **note** at the top of each section says where it appears.

**Lists.** Stats, What I do cards, Programmes, Pillars, Organisations, Testimonials, Roles, Events, Timeline entries, Story chapters, Bios and Privacy sections all work the same way:

- **Order**: lower numbers first. Edit it straight from the list and press Save at the bottom.
- **Visible**: untick to hide something without deleting it.
- **Lines fields** (points, beats): one item per line.
- **Paragraph fields** (story chapters, bios, privacy): leave a blank line between paragraphs.

**Roles** feed both the Work and Community pages. The *section* field decides where a role appears. The optional *anchor* (for example `zenox`) makes a link target like `/work#zenox`; the header menu links to some of these, so keep those anchors.

**Events** show in order: keep the latest at the top (order 0).

**Organisations** fill the home page list. Tick *in footer "Places"* for the ones in the footer.

## Images

Upload in **Core > Images**, or with the **+** next to any image field. Each upload is converted to WebP, scaled to fit 1600 × 1600 and stripped of camera and location data. Write the **alt text** as a description of the photo: it is read by screen readers and search engines.

**Image position** (for example `50% 20%`) moves the crop: the first number is left to right, the second top to bottom. `50% 20%` keeps the top of a portrait in frame.

Hero photos: the desktop one is shown roughly square with the face right of centre; the mobile one is a 3:4 portrait.

## Blog posts

**Blog > Posts**. Write in Markdown; the toolbar has a preview and an image picker. Fill in:

- **Excerpt**: the summary shown in lists and search results. Aim for 140 to 160 characters.
- **Status**: *Published* to show the post. A future **published date** schedules it.
- **Cover**: optional. Add a description.
- **Category** and **tags**.
- **First published in**, at the bottom: for pieces that appeared elsewhere first, such as the CFC Pokhara periodical. It shows as a credit line under the post.
- **Original address**: only if the post's main copy lives on another site (for example Medium). Search engines then treat that address as the original.

The editorial checklist on each post gives suggestions. It never blocks saving.

## Messages

**Contact > Contact submissions** lists every message sent through the site's contact form, newest first. Tick *read* as you deal with them. Delete a message when someone asks you to, and delete it from your inbox too if it was also emailed.

## Hidden upstream screens

The template this CMS is built on also has projects, focus areas, experience, certifications and page texts. The Next.js site does not use them, so their admin screens are hidden. Their data is kept. To show them again, remove them from `HIDDEN_UPSTREAM` in `portfolio/admin.py`.
