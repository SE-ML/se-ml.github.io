# SE4ML site source (V5)

This branch (`source`) holds the generator for https://se-ml.github.io. The built site is on `master`, which GitHub Pages serves.

The old site (Jekyll, 2025 design) is parked on branch `jekyll-2025` and tag `v1-source`; its built pages are archived at https://se-ml.github.io/2025/. Do not deploy from it: it would overwrite the current site.

## Build

Needs Python 3, no packages.

```
SEML_PUBLISH=1 SEML_ROOT=/ python3 tools/build.py
```

This writes the pages, redirects for the old addresses, `sitemap.xml` and `robots.txt` into this folder. Without the two variables it builds a noindex preview rooted at `/se-ml/v5-clean/`.

## Deploy

Copy the generated files (everything except `tools/`, `content/`, `DESIGN.md`, `AUDIT.md`, `README.md`) over a checkout of `master`, without deleting files that are not generated (`2025/`, `skills/`, `assets/pdf`, `assets/img`, the Google verification file, `.nojekyll`). Commit and push `master`.

## Content

- `content/site.json`: practices, patterns, articles (scraped from the old site by `tools/fetch.py`)
- `content/pages.json`, `content/courses.json`, `content/editorial.json`: other pages and edited copy
- `assets/`: CSS, JS, images, favicon, social image

Design notes and the change log are in `DESIGN.md`; the old vs new content audit is in `AUDIT.md`.
