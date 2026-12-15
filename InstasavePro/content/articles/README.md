# Editorial articles

The site shows up to **5** blogs (`MAX_ARTICLES` in `app.py`). Currently 3 are live; 2 slots are free.

Live: `instagram-growth-2026-guide`, `instagram-highlights-without-login`, `instagram-carousel-posts-online-free`.

To add a blog: put its HTML file here (copy an existing one for the styling), then add an entry (`slug`, `title`, `description`, `file`) to `index.json`. It appears at `/blog/<slug>`, on `/blog`, on the home page and in the sitemap. Remove a blog by deleting its entry and file.
