# SE-ML v5 "Clean": design

Started 2026-12-20. A fresh start: nothing reused from V1–V4 except the lessons (the owner rejected "product launch" looks; liked research-blog structure).

## Brief
- **Subject:** se-ml.github.io, Software Engineering for Machine Learning (LIACS, Leiden). Four authors: Alex Serban, Koen van der Blom, Holger Hoos, Joost Visser.
- **Audience:** ML engineers and tech leads with a problem this week; researchers who cite the catalogue.
- **Job:** find a practice or a pattern fast, read the long articles comfortably, cite the work.
- **Owner's direction:** very simple. Structure and restraint from the Anthropic research/blog pages, reading comfort and type from Folia (xserban.github.io/folia), so SE-ML sits in the same family as the owner's other sites.
- **Content:** all copied from the live site on the fetch date in `content/site.json` (`tools/fetch.py`). No invented text. Our own wording: the home lede (condensed from the live home page), section labels, and the series label "2025 review" (TO VERIFY with the authors).
- **Not ported:** the adoption charts on 45 practice pages (plotly, survey data); each practice page links to the original for them. The /ranking, /effects and /eu pages.

## Concepts
| | Idea | Anchor | Signature | O/F/Fe/P |
|---|---|---|---|---|
| **A. A pattern language (chosen)** | The site reads as one language: every practice and pattern is an entry with the same anatomy, and the catalogue can be read as names or as what each one is for | The catalogue is written in pattern form (Intent, Motivation, Applicability) and the 2026 article is "Towards a Pattern Language for Agentic Coding" | **Names ⇄ Intents**: one switch turns the 57 names into the 57 intent sentences, in place | 4 / 5 / 5 / 2 |
| B. Generation to control (the 2026 thesis) | Pages get stricter as you go deeper: loose at the top, ruled and checked in the entries | "the engineering problem shifts from generation to control" | Rules tighten as you scroll | 4 / 3 / 3 / 3 |
| C. The lifecycle line | One horizontal line Data → Governance runs through every page and marks where you are | the six categories follow the ML lifecycle | the line fills to your category | 2 / 4 / 4 / 4 |

Pick **A**: it is literally what the site is, it costs almost nothing in weight, and it keeps the page quiet. From C we keep only the order of the six categories.

```
Idea:        Every practice and pattern is an entry in one language: a name, an intent, the same anatomy.
Metaphor:    a pattern book (Alexander, Gamma): numbered entries, cross-references, one form for all.
Signature:   Names ⇄ Intents on the catalogue; the entry's name carries over into its page (view transition).
Emotion:     calm, exact, "I can find it".
Motion verb: settle (things arrive 4–8 px and stop; nothing bounces).
Screenshot:  the catalogue in Intents mode: 57 plain sentences of what good ML engineering does.
```

## System
- **Palette (day, the default; night only by the toggle):** ground `#FFFFFF`, surface `#F4F5F3`, ink `#16181C`, muted `#5A606B`, line `#E4E5E7`, accent `#0E6B55` (pine). Survey answer ramp: `#DADDD9`, `#A3AAA5`, `#7DBBA6`, `#0E6B55`. **Night:** ground `#121417`, surface `#1A1D21`, ink `#E1E4E8`, muted `#9AA1AC`, line `#2A2E34`, accent `#5CCBA9`. Accent only on links in text, focus and the active control.
- **Type:** Space Grotesk (titles, UI, numbers; 400/500/700) and Literata (reading text, intents). Same families as Folia and xserban, so the three sites read as one family. No mono family.
- **Scale:** h1 home clamp(2.6rem, 6vw, 4.6rem)/1.02, -0.045em; h1 entry clamp(2rem, 4vw, 3rem)/1.06; h2 1.45rem; body reading 1.125rem/1.7 Literata, 66ch; UI 0.95rem; meta 0.82rem muted.
- **Grid:** 12 columns, max 1240px, gutter 24px. Reading pages: text column 66ch starting at column 3 on wide screens, contents rail in columns 10–12.
- **Shape:** no radius on content; 999px only on the small filter controls. Hairlines, no boxes, no shadows.
- **Motion:** cross-document view transitions (`@view-transition`), 260 ms, ease-out. Entry names morph from list to page. Row hover: the name moves 4 px right and an arrow settles in. Off under reduced motion.
- **Idle:** a still site, by decision. A reading site should not move while you read; life is in hover, focus and the transitions.

## Pages
| Page | Layout family |
|---|---|
| Home | statement + two-entry split + featured lead and dated list + compact publications |
| Practices | controls bar + grouped index (names or intents) |
| Practice (57) | entry page: name, facts line, intent as lede, sections, same-category list |
| Patterns | intro + numbered sequence (the order is real: it follows a task) |
| Pattern (9) | entry page with a 1–9 stepper, "Correct use / If skipped" pair, long form |
| Writing | dated index by year |
| Article (11) | Folia-style reader with a contents rail |
| About | people and publications |
| 404 | an entry that does not exist yet, in the same anatomy |

## Genericness test
- A generic model lands on: hero + three feature cards + blog grid with images. Changed: no cards, no images on lists, the two catalogues as a typographic split with true counts, posts as a dated list.
- Generic accent would be blue/indigo. Changed to pine, which also separates SE-ML from Folia's blue inside the shared family.

## Round 2 (2026-12-20, owner feedback)
- **All original text verbatim, nothing hidden.** Home, practices intro, category quotes, the practices diagram, the date and author lines, the nav labels (Engineering practices, Agentic coding, Publications, Blog, Team) and page titles are the live site's own. Our additions are small: counts, covers, the series navigator, the area filter, the Names ⇄ Intents switch.
- **Adoption charts** on the 45 practice pages that have them: the same survey data as the live plotly charts, redrawn as 100% stacked bars with a legend, the Completely share at the end of each bar, and a data table under each chart.
- **Article page:** a wide cover band on top (drawn from one real number in the post), text column, and on the right a sticky rail with the series navigator and the contents. Practice and pattern pages use the same right rail.
- **Series:** defined in `content/editorial.json` (name, parts, labels). The navigator, the end-of-article previous/next part, the PART n/N mark on covers and the shelf on the blog page all come from that file, so a new series is one entry there.
- **Blog = research index:** the series shelf, then all posts with an area filter (counts) and a Gallery/List switch. Areas and the series name are our wording: TO VERIFY.

## Round 3 (2026-12-20): Folia reading system, atlas, courses
- **Reading, from Folia V3 final:** Aa panel in the header (text size, serif or sans; kept in localStorage `seml-read`); one 68ch reading column; on articles with their own numbered references, Folia margin notes (the references a paragraph cites appear beside it; inside lists, under the item); the contents as a tiny fixed rail at the far right on wide screens; the Intent as Folia's tinted key-idea box. The series navigator sits in the margin beside the article header. The other practices of a category move to the end of the page.
- Margin notes only where the numbering is unambiguous (the 2026 article). The 2025 series cites a grouped list in the overview post whose numbering we cannot resolve safely, so those citations stay as plain text.
- **Adoption atlas** (lab element X01) is now `adoption.html`, linked from the practices page and from every practice's Adoption section. The team-size gradient (X02) is dropped.
- **Courses:** `courses.html` lists Folia courses by reference (`tools/fetch_courses.py` copies only titles, parts and status from xserban.github.io/folia; each lecture opens on Folia). Add a Folia series slug to `COURSES` in that script to list another.

## Round 4 (2026-12-20): white only, dark footer, the whole site
- **White only for now:** the night mode and its button are gone; saved night settings are ignored.
- **Footer:** dark ink band, four columns (identity, Site, Research, Elsewhere), pine-light hover.
- **Every page of the live site now has a V5 page** (crawl of se-ml.github.io: 91 pages, 14 top-level). New: `effects.html`, `eu.html`, `ranking.html`, `report2020.html`, `automl-report2020.html`, `survey.html`, copied by `tools/fetch_pages.py` into `content/pages.json`, text verbatim.
  - Effects and EU: the original lists, plus one table that draws them together (practice × effect, practice × requirement) and marks the practices that serve more than one. The EU picture is the live site's own image, linked from se-ml.github.io.
  - Ranking: original text; the practices grouped by the difficulty their pages show (12 / 18 / 16; 11 without one).
  - Reports: text plus a PDF button and a link to the Drive preview (no embedded Drive frame).
  - Practice pages carry Effect and EU requirement tags, as the live badges did; the difficulty links to the local ranking page.
- All links to the live site's pages are rewritten to local pages on every page; only PDFs and "Current site" point live.

## Round 5 (2026-12-20): light footer, a complete site
- Footer: tried light grey (owner: awful); now pure black #000 with white links, grey #A3A3A3 secondary text, pine-light hover.
- **Complete and working:** 92 pages; every local link and anchor resolves (link check over all pages); the source's relative practice links (`../02-data_version/`), `DOI:` hrefs, empty `nan` links and a `localhost:4000` link are repaired at build time.
- **Drop-in replacement:** redirect pages at all 88 old addresses (`/best_practices/<slug>/`, `/agentic_patterns/…`, `/blog/YYYY/name/`, `/members`, `/practices/`, `/survey/`…), so old links and search results land on the new pages.
- Canonical, Open Graph and Twitter tags on every page; `assets/og.png` (from `tools/og-card.html`, real counts); `sitemap.xml`; `robots.txt` blocks all in the lab. EU picture copied to `assets/img/eu.jpg`.
- Publish build: `SEML_PUBLISH=1 SEML_ROOT=/ python3 tools/build.py` drops noindex, opens robots.txt and points the 404 page at the site root.
- Dead external links in the original content (TO VERIFY with the owner, not changed): mapr.com ebook (domain gone), the towardsdatascience "deep learning environment" article (404), the Gartner "preparing and architecting" PDF (404). Publisher links answering 403 (ACM, ISO, Bloomberg) block bots and work in a browser.

## Round 6 (2026-12-21): home
- Home: a third big number, 39 lectures (Folia course), beside 57 practices and 9 patterns; the three titles on one line each at 1360px and wider (.88rem), wrapping below that.
- Removed from home: the publications list, the separate courses list, and the clause "or read our report on the State of Engineering Practices for Machine Learning" (owner: old report). The report page itself stays.
- More room around the black footer.

## Round 7 (2026-12-21): practices page redesigned
- The category diagram of the current site (PNG) is rebuilt in HTML with its topic lines verbatim: Governance framing, the Data/Training/Team/Deployment 2x2 core with the "+", Coding alongside. Each category is a button that filters the list (and stays in sync with the Category dropdown).
- Filters: search plus four dropdowns (Category, Difficulty, Effect, EU requirement), combined; the state is kept in the URL, so a filtered view can be shared. Effect and EU data come from the effects/EU pages.
- The list: number, title, difficulty only. Removed: intents (and the Names/Intents switch), the category quotes, the counts next to the category names. Category names larger, in the accent.
- v6.1: the diagram moved out of the side column to a full-width band between the intro and the filter bar; Governance drawn as a tinted band around the core on all four sides (label and topics in its left part; the whole band is its button; turns solid pine when chosen). More space between categories (72px), no rule above each category's first practice.
- v6.2: the diagram now sits inside the intro as "Figure 1", right before "…grouped into 6 categories, as illustrated in the diagram above", breaking out a little wider than the text like an article figure.
- v6.4–6.5 (owner): the diagram is the first thing under the title, at full content width, as on the original page; no caption. Each category in it is a link that scrolls to that category in the list (the dropdowns do the filtering).
- Survey (owner: closed; no references): the practices intro drops "We are continuously running a global survey…"; the "Results of the survey" block is now "Adoption and effects" (45 practices with adoption data · 12/18/16 by difficulty · 4 effects from 19 practices · 14 practices for trustworthy ML); our captions on the atlas and ranking pages no longer say "survey"; the footer drops the Survey link; the reports drop "To contribute… take the survey!". Ranking and Effects keep their method sentence ("Using the results from our survey…") as it says where the data came from, without the link. The survey page stays for old links: a "The survey is closed." note, past tense, no call to action or share buttons. Blog posts of 2020–2021 are unchanged (dated articles).

### v6.6 practices: one list with lenses (2026-12-21)
- Problem (owner): diagram, "Adoption and effects" block, four dropdowns and the list told the same story four times.
- Now three elements: diagram (map, jumps to a category), toolbar, list.
- Removed: the "Adoption and effects" block and the dropdowns (category was redundant with the diagram).
- Toolbar: search + lens switch (Difficulty · Adoption · Effects · EU requirement) + a "read more" link per lens (ranking, atlas, effects, EU pages) + a one-line note explaining the lens + count / active filter / Clear.
- The lens changes each row's right column. Adoption = Mostly + Completely by team size (atlas default), one dot per group, line from lowest to highest, label "27 to 40%"; no single averaged figure (the source never states one). "no data" for the 12 practices without charts. Effects/EU rows with no tag stay blank.
- Values in the right column are buttons: click a difficulty, effect or requirement to filter by it; click again or Clear to undo. A filter stays on across lenses (filter Agility, then read its adoption). State in the URL: q, lens, d / eff / eu.
- Phone: lens is a 4-column pill, "EU requirement" shortens to "EU".
- QA: Agility 7, Transparency 4, advanced 16, reset 57; axe 0; no overflow at 390px; 0 console errors.
- v6.7: practices head. Diagram smaller (54rem max, topics on one line), centred (owner went left, then back to centred); intro text set to the same 54rem column. Title stays on the page grid.
- v6.8: practice header. Position, category and difficulty on one centred baseline; back / next arrows around '1 / 57' (dimmed at the ends), as on the original site.
- v6.9: practice facts line: category links to its place in the list; effects and EU requirements inline (each links to its group; replaces the tag row); Difficulty links to the adoption atlas at that practice (adoption.html#p-N marks and opens the row), or to the ranking for the 12 without data.
- v6.10: contents rail starts level with the intent box (articles: the first heading), moves up with the page, then holds at 7rem.
- v6.11: rail no longer jumps on load: hidden (html.js) until the script has placed it, then fades in over .25s. Without JS it shows at its fixed top.
- v6.12: EU page top split 50 / 50, text left, picture right (phone: picture first). The picture is capped at its native 475px (it was ~700px and blurry), centred in its half.
- v6.13: matrix caption only when some practice sits under more than one group (gone on EU: 0; kept on effects: 4).
- v6.14: patterns page: title on one line (≥1000px); 'The current set includes the following nine patterns:' removed (owner).
- v6.15: pattern list: focus subtitle removed; description in muted grey (ink on hover).
- v6.16: patterns title sized from the container (6.3cqi, ≥1000px) so it spans both columns: 146 to 1287px against a 148 to 1292px content box at 1440.
- v6.17: patterns intro, owner edits: first paragraph no longer frames agentic coding as new (academic register), second opens "We synthesise nine patterns…". Rest verbatim.
- v6.18: nav order Practices · Agentic coding · Articles · Courses · Publications · Team; 'Blog' renamed 'Articles' (owner). Page title 'Articles and updates' kept.
- v6.19: articles page is one timeline, newest first, grouped by year (year left in accent, like the practices list). Gallery and the Gallery/List switch removed (owner: list by default). The series appears once, as a tinted block at the date of its newest part, with its parts in order; it no longer repeats as cards. Area chips filter; a series shows when any part is in the area (URL ?area=).
- v6.20: articles: no year groups (owner); one list newest first, small cover per row (date · area above the title), series block with a mini cover per part. Phone: summaries hidden, covers 7rem.
- v6.21: article pages: margin notes off (references stay at the bottom, as in the source); right-hand series box removed, articles are one column; a series article opens with a strip of all parts (mini cover, 'Part n · label', title; current part in accent, others dimmed; scrolls sideways on phones); contents rail starts level with the top of the article.
- v6.22: article contents rail starts level with the first paragraph, under the title block (same rule as practices, where it starts at the intent).
- v6.23: series strip without the mini covers (owner): part label and title only; the article's own cover stays below.
- v6.24: series parts labelled 'Part n' only; the 'Overview / Area n' labels dropped everywhere (owner).
- v6.25: series strip moved under the article title, opened by 'This article is part n of N in the series <name>' (name links to the series on the Articles page).
- v6.26: article header: the line above the title (area · date · series part) removed (owner: no area tag; date is in the line under the title, the series in the strip).
- v6.27: covers without the 'n = … articles' caption (owner), everywhere.
- v6.28: article titles span the full column (no 20ch cap; balance off, pretty wrap).
- v6.29: courses page: Folia mentions removed (intro line, 'Course on Folia', 'Read it on Folia' became 'Start the course'); course objective rewritten in an academic register as a complete course on engineering frontier models (owner), from the course description and its eight parts (TO VERIFY wording with owner). Footer 'Elsewhere · Folia' link kept.
- v6.30: courses: course title and objective span the full width (owner).
- v6.31: courses: tighter gap between the page title and the first course (~70px to ~30px).
- v6.32: publications page title 'Publications' (was 'Our publications'), matching the nav.
- v6.33: team page: 'More information:' line removed.
- v6.34: team: Alex Serban links to https://xserban.github.io/ (owner), replacing cs.ru.nl/~aserban.
- v6.35: course lectures: version number dropped from the line under each lecture (date and length kept).
- v6.36: course lectures show length only (no version, no date); one sentence under each of the 8 parts, written from its lecture titles (TO VERIFY wording).
- v6.37: courses: part sentences and lecture durations hidden for now (owner); PART_AIM kept in build.py, unused.
- v6.38: footer 'Elsewhere' column removed (GitHub, Folia, Current site links go with it); footer is identity + Site + Research.
- v6.39: footer headings 'Explore' and 'Data and reports' (owner disliked 'Site' / 'Research').
- Wordmark: studies moved to the SE-ML lab as E08 (lab/se-ml/e08-wordmark, listed on the SE-ML lab page; v5 elements X06 redirects there). Owner shortlist A (SE⁴ML), B (se⁴ml), D (se4ml, green 4); round 2 adds A1–A3, B1–B2, D1–D4. Logo not chosen yet.
- Wordmark round 3 (E08): owner kept D1, B1, D3, D4; refinements D1a–c, B1a–b, D3a–c, D4a–b; layouts per mark (horizontal and stacked lockups, footer, phone header, social card, app icon).
- v6.40 Wordmark B1 adopted (owner): header and footer read se4ml with the 4 in the accent; it rises into an exponent on the first page of a visit (sessionStorage 'seml-rise', 'risen' class from the head script), lifts a little further on hover/focus, still under reduced motion. Favicon assets/mark.svg redrawn as se⁴ on ink. Footer line 'Prototype in the Podd lab…' removed. og.png still shows the old mark.
- v6.41 Home: hero lifted (top padding 32–64px), tighter gaps under the title; the three numbers smaller (3.4rem max) with their unit beside them: 57 practices, 9 patterns, 39 lectures.
- v6.42 Footer: wordmark removed; the footer starts with the full name only.
- v6.43 Home title: 'for' kept on the first line (Machine Learning nowrap, no balance).
- v6.44 Home on phones: the three number entries stack flush left (number + unit, then the link), divided by hairlines.
- 2026-12-21 Preview published (owner OK): repo se-ml/v5 (public), GitHub Pages at https://se-ml.github.io/v5/, built with SEML_ROOT=/v5/, noindex kept. Live site untouched. Redeploy: build with SEML_ROOT=/v5/, rsync output (no tools/content/elements/DESIGN.md) into the repo, push; then rebuild the lab copy.
- v6.45 Practice pages: 'Related practices' restored from the source (54 of 57; the other 3 had none on the old site), in the contents rail too. /members.html redirects to team.html. Audit decisions (AUDIT.md): no category quotes, no pattern one-liners, no article summaries, no third-party article images, news and skills not carried as pages.
- 2026-12-21 Preview redeployed to se-ml/v5 (commit a1ff881): related practices, members.html, homepage and wordmark changes. Owner to review before the switch.
- 2026-12-21 LIVE: V5 published to se-ml.github.io (master 581cab2; old site tag v1-final, archive /2025/ noindex). Rebuild for live: SEML_PUBLISH=1 SEML_ROOT=/ python3 tools/build.py, copy output over the repo root keeping 2025/, assets/pdf, assets/img extras, skills/, google2c4b2fb20142dba7.html, .nojekyll; then rebuild the lab copy.
- 2026-12-21 Page titles say SE4ML instead of SE-ML (live, commit f051a5d).
- 2026-12-21 Publications and Team descriptions say SE4ML (live, d914b33).
- 2026-12-22 Generator source is now the `source` branch (default) of se-ml.github.io (b5a0a6d, README with build and deploy steps). Old Jekyll source parked on branch `jekyll-2025` and tag `v1-source`. Rebuild from a clone of `source`; deploy to `master`.
- 2026-12-22 SEO & AI-search updates (live): removed `noindex` from published redirect stubs (keeping `canonical` + 0s `refresh`), added Schema.org JSON-LD (`ResearchOrganization`, `WebSite`, `CollectionPage`, `TechArticle`, `Article`, `Report`, `AboutPage`, `WebPage`, `BreadcrumbList`), added `<time datetime>` attributes, fixed duplicate title (`writing/2020-report2020.html` vs `report2020.html`), sharpened generic/hub titles and expanded short/truncated/duplicate meta descriptions, and generated `llms.txt`.
- 2026-12-22 Mobile performance & accessibility (live): self-hosted `Literata` (normal + italic) and `Space Grotesk` variable `.woff2` fonts in `assets/fonts/` with latin preloads (removes render-blocking Google Fonts request and third-party IP transfer); fixed CSS cascade bug in `assets/site.css` where desktop `.dg-frame` / `.dg-in` overrode the `@media (max-width: 760px)` mobile stack and crushed `.dg-coding` to 1 px.
- 2026-12-22 Phase 2 companion pages & internal linking (live): added `/checklist.html` (interactive, printable, copy-as-Markdown checklist of all 57 practices grouped by Basic/Medium/Advanced/Recent AI & MLOps tiers, with localStorage persistence) and `/mlops-ai-engineering.html` (2020–2026 bridge guide mapping the 57 practices, 108-paper synthesis, and 9 agentic patterns to MLOps, observability, LLM guardrails, inference cost, and governance); added footer links, unobtrusive pointers + `dateModified` on `practices.html`, and links from `patterns.html` and all 9 pattern pages to `writing/2026-agentic-patterns.html`. Sitemap now 93 URLs.
- 2026-12-27: courses: outline fetched again from Folia (11 parts, 63 lectures; was 8 parts, 39 lectures). `PART_AIM` in build.py (unused) still describes the old eight parts.
- 2026-12-27: courses: "Choose a path" (diagram and reading lists of six paths) above the full list, which now has the title "All lectures in order". The part is `content/paths-<slug>.html`, written by `mainpage.py --seml` of the course; links go to Folia.
- 2026-12-27, later: courses: the large diagram replaced by a matrix (one column for each lecture, one row for all lectures and for each path) with one list below it; `<!--ALL-->` in `content/paths-<slug>.html` is replaced by the full list.
