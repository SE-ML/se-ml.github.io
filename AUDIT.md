# Audit: old se-ml.github.io vs V5 (2026-12-21)

Method: every file on the live `master` branch (242 files, 119 HTML pages) mapped to the V5 build; for each mapped page, the old live text split into sentences and checked against the new page.

## Coverage
- 89 of 119 old pages have a V5 page or a redirect at the same address.
- Articles (11) and the 9 pattern pages: complete (0 to 1 sentences missing each).
- EU, effects, ranking, publications: complete.

## Missing in V5: to decide
1. **Related practices** on each practice page (the "Related" cards). Scraped into content/site.json but never rendered. Easy to add.
2. **Category quotes** on the practices page (six, e.g. "Whoever owns the data pipeline will own the production pipeline…").
3. **One-line pattern descriptions** on the patterns index ("Use the agent first to map the relevant subsystem…"). The V5 index uses other text.
4. **Article summaries** on the articles index (one line per post).
5. **Image credits and images** in three articles: mlops ("Image from Toward End-to-End MLOps Tools Map…"), agentic 2025 ("Image from Practical Considerations for Agentic LLM Systems"), agentic-patterns 2026 ("Image from 18 Months of Agentic Coding…"). V5 shows a generated cover instead; the third-party figures and their credits are gone.
6. **Agent skills**: 7 advisor pages and their reference files under /skills/ (SKILL.md + references/*.md). Not linked from the old site or its sitemap, but live and public.
7. **News items**: 8 short notices under /news/ (catalogue live, survey live, papers accepted, awesome list…). Not linked anywhere on the old site.
8. **/members.html**: V5 redirects /members/ but not /members.html.

## Removed on purpose (owner decisions)
- Survey invitation and Qualtrics link (survey closed); "take the survey" calls on reports.
- Pointer to the 2020 report on the homepage.
- Date on practice pages; boilerplate "This practice was ranked as … / helps to increase … / addresses requirements from the EU guidelines" (now the facts line with difficulty and inline effect/EU links).
- "Click to read more" link text.

## Must carry over at the switch (or links break)
- `assets/pdf/` (4 PDFs linked from V5 by absolute URL: both 2020 reports, agentic_coding.pdf, "How to engineer machines that learn").
- `assets/img/` figures linked by absolute URL: SE4ML-practices-diagram.png, trustworthy_adoption.png, decision_drivers.png, AutoML-by-organisation.png.
- `google2c4b2fb20142dba7.html` (Google Search Console verification).
- `skills/` if they stay public; `assets/img/jenga-rollback.html`, `vibe-vs-agentic-table.html` (unlinked standalone figures).
- Not needed: old CSS/JS/webfonts/favicons, `example_pdf.pdf`, the two `00-default` template pages.

## Owner decisions (2026-12-21)
1 related practices: restored. 2 quotes: no. 3 pattern one-liners: dropped. 4 article summaries: ignore. 5 article images: ignore. 6 skills: no issue. 7 news: fine to drop. 8 /members.html: redirect added.
