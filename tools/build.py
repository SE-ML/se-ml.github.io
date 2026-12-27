"""Build the static prototype from content/site.json (the authors' text) and content/editorial.json (our layer).
Run from anywhere: python3 tools/build.py

Rule: every text the live site shows stays, verbatim. We only add small things: counts, covers, the series
navigator, the research-index filters, and the adoption charts redrawn from the same data.
"""
import datetime, html, json, os, re
from collections import Counter, OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / 'content' / 'site.json').read_text())
ED = json.loads((ROOT / 'content' / 'editorial.json').read_text())
PAGES = json.loads((ROOT / 'content' / 'pages.json').read_text()) if (ROOT / 'content' / 'pages.json').exists() else {}
COURSES = json.loads((ROOT / 'content' / 'courses.json').read_text())['courses'] if (ROOT / 'content' / 'courses.json').exists() else []
LIVE = S['source']
# Publishing switches. In the lab: noindex, and the site lives under /se-ml/v5-clean/.
# To publish on se-ml.github.io:  SEML_PUBLISH=1 SEML_ROOT=/ python3 tools/build.py
PUBLISH = os.environ.get('SEML_PUBLISH') == '1'
SITE_ROOT = os.environ.get('SEML_ROOT', '/se-ml/v5-clean/')
SITE_URL = 'https://se-ml.github.io'
BUILT = []  # every page written, for the sitemap
CATS = ['Data', 'Training', 'Coding', 'Deployment', 'Team', 'Governance']
DIFF = {'basic': 1, 'medium': 2, 'advanced': 3}
LEVELS = ['Not at all', 'Partially', 'Mostly', 'Completely']
e = lambda s: html.escape(str(s), quote=True)


def slugify(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]


def plain(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


# ---------- SEO / structured data helpers ----------
ORG = {
    '@type': 'ResearchOrganization',
    '@id': f'{SITE_URL}/#organization',
    'name': 'SE4ML — Software Engineering for Machine Learning',
    'alternateName': ['SE4ML', 'SE-ML'],
    'url': f'{SITE_URL}/',
    'parentOrganization': {
        '@type': 'EducationalOrganization',
        'name': 'Leiden Institute of Advanced Computer Science (LIACS), Leiden University',
        'url': 'https://www.universiteitleiden.nl/en/science/computer-science',
    },
}

AUTHOR_URLS = {'Alex Serban': 'https://xserban.github.io/'}


def iso_date(text):
    t = re.sub(r'\s+', ' ', str(text or '')).strip()
    for fmt, out in (('%B %d, %Y', '%Y-%m-%d'), ('%B, %Y', '%Y-%m'), ('%B %Y', '%Y-%m')):
        try:
            return datetime.datetime.strptime(t, fmt).strftime(out)
        except ValueError:
            pass
    return None


def parse_authors(text):
    raw = re.sub(r'\s+', ' ', str(text or '')).strip()
    if '•' in raw:
        raw = raw.split('•', 1)[1].strip()
    names = [n.strip() for n in raw.split(',') if n.strip()]
    if not names:
        return {'@id': ORG['@id']}
    out = []
    for n in names:
        person = {'@type': 'Person', 'name': n}
        if n in AUTHOR_URLS:
            person['url'] = AUTHOR_URLS[n]
        out.append(person)
    return out


def _clean_text(s):
    return re.sub(r'\s+', ' ', plain(s or '')).strip()


def meta_desc(primary, fallback='', limit=158):
    text = _clean_text(primary)
    fb = _clean_text(fallback)
    if len(text) < 80 and fb:
        if text and text[-1] not in '.!?':
            text += '.'
        for sent in re.split(r'(?<=[.!?])\s+', fb):
            if not sent:
                continue
            cand = f'{text} {sent}'.strip() if text else sent
            if len(cand) <= limit:
                text = cand
            elif not text or len(text) < 80:
                text = cand
                break
            else:
                break
            if len(text) >= 100:
                break
    if len(text) <= limit:
        return text
    # Trim cleanly on a sentence boundary if >= 80 chars, else word boundary + ellipsis.
    head = text[:limit]
    m = list(re.finditer(r'[.!?](?=\s|$)', head))
    if m and m[-1].end() >= 80:
        return head[:m[-1].end()].strip()
    cut = text[:limit - 1].rsplit(' ', 1)[0].rstrip(' ,;:-—–')
    return cut + '…'


def page_title(title, suffix=' · SE4ML'):
    return title if len(title) > 65 else f'{title}{suffix}'


def jsonld_tag(obj):
    data = json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/ld+json">{data}</script>'


def breadcrumbs(items):
    full = [('Home', f'{SITE_URL}/')] + list(items)
    return {
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': idx, 'name': name, 'item': url}
            for idx, (name, url) in enumerate(full, 1)
        ],
    }


def graph_head(nodes):
    return jsonld_tag({'@context': 'https://schema.org', '@graph': nodes})


def time_tag(date_str):
    iso = iso_date(date_str)
    return f'<time datetime="{iso}">{e(date_str)}</time>' if iso else f'<time>{e(date_str)}</time>'


def meta_with_time(meta_str):
    if '•' in meta_str:
        date_part, rest = meta_str.split('•', 1)
        return f'{time_tag(date_part.strip())} • {e(rest.strip())}'
    iso = iso_date(meta_str)
    return f'<time datetime="{iso}">{e(meta_str.strip())}</time>' if iso else e(meta_str)


# ---------- data ----------
practices, patterns, posts = S['practices'], S['patterns'], S['posts']
by_slug = {p['slug']: p for p in posts}
AREA = {slug: area for area, slugs in ED['areas'].items() for slug in slugs}
for p in posts:
    parts = [x.strip() for x in p['meta'].split('•')]
    p['authors'] = parts[1] if len(parts) > 1 else ''
    p['area'] = AREA.get(p['slug'], 'Engineering practices')
    p['minutes'] = max(1, round(len(plain(p['body']).split()) / 230))
    p['year'] = p['date'][-4:]
SERIES = []
for s in ED['series']:
    s = dict(s)
    s['posts'] = [by_slug[x] for x in s['parts'] if x in by_slug]
    SERIES.append(s)
    for k, p in enumerate(s['posts']):
        p['series'] = (s, k)
by_cat = OrderedDict((c, [p for p in practices if p['cat'] == c]) for c in CATS)


def related(p):
    """The source's Related practices, as a list of the V5 practice pages (owner: keep them)."""
    by_slug = {q['slug']: q for q in practices}
    out = []
    for slug in re.findall(r'best_practices/([^/"#]+)', p['sections'].get('Related', '')):
        q = by_slug.get(slug)
        if q and q is not p and q not in out:
            out.append(q)
    if not out:
        return ''
    return '<ul class="rel">' + ''.join(f'<li><a href="{q["slug"]}.html"><span class="c">{e(q["cat"])}</span><span class="t">{e(q["title"])}</span><span class="arr" aria-hidden="true">→</span></a></li>' for q in out) + '</ul>'


def internal(body, r):
    """Point links to the live site's own pages at the prototype's pages."""
    known_p = {p['slug'] for p in practices}
    known_a = {p['slug'] for p in patterns}

    def sub(m):
        url = m.group(1).strip()
        if url.startswith('http://localhost:4000'):  # a development link left in one post
            url = LIVE + url[len('http://localhost:4000'):]
        mm = re.match(r'(?:\.\./)+([^/#"]+)/?$', url)  # the source's relative links between practice pages
        if mm and mm.group(1) in known_p:
            return f'href="{r}practice/{mm.group(1)}.html"'
        if url.startswith('DOI:'):
            return f'href="https://doi.org/{url[4:].strip()}"'
        if url != m.group(1):
            return f'href="{url}"'
        path = re.sub(r'^/+', '/', url[len(LIVE):]) if url.startswith(LIVE) else None
        if path is None:
            return m.group(0)
        mm = re.match(r'/best_practices/([^/#]+)/?(#.*)?$', path)
        if mm and mm.group(1) in known_p:
            return f'href="{r}practice/{mm.group(1)}.html"'
        mm = re.match(r'/agentic_patterns/([^/#]+)/?(#.*)?$', path)
        if mm and mm.group(1) in known_a:
            return f'href="{r}pattern/{mm.group(1)}.html"'
        if re.match(r'/agentic_patterns/?$', path):
            return f'href="{r}patterns.html"'
        if re.match(r'/practices/?(#.*)?$', path):
            return f'href="{r}practices.html"'
        mm = re.match(r'/(effects|eu|ranking|survey|report2020|automl-report2020)/?(#.*)?$', path)
        if mm:
            return f'href="{r}{mm.group(1)}.html{mm.group(2) or ""}"'
        if re.match(r'/members/?$', path):
            return f'href="{r}team.html"'
        if re.match(r'/publications/?$', path):
            return f'href="{r}publications.html"'
        if re.match(r'/blog/?$', path):
            return f'href="{r}writing.html"'
        mm = re.match(r'/blog/(\d{4})/([^/#]+)/?(#.*)?$', path)
        if mm:
            return f'href="{r}writing/{mm.group(1)}-{mm.group(2)}.html{mm.group(3) or ""}"'
        return m.group(0)
    body = re.sub(r'<a href="nan"[^>]*>([\s\S]*?)</a>', r'\1', body)  # empty links in the source
    if not ('/blog/' in r or 'writing' in r):
        body = re.sub(r'<a href="' + re.escape(LIVE) + r'/survey/?"[^>]*>\s*([\s\S]*?)\s*</a>', r'\1', body)  # owner: the survey is closed
    return re.sub(r'href="([^"]+)"', sub, body)


def add_ids(body):
    toc, seen = [], set()

    def sub(m):
        t = plain(m.group(1))
        i = slugify(t) or 'section'
        while i in seen:
            i += '-x'
        seen.add(i)
        toc.append((i, t))
        return f'<h2 id="{i}">{m.group(1)}</h2>'
    return re.sub(r'<h2>(.*?)</h2>', sub, body), toc


def ext(body):
    body = re.sub(r'(<a [^>]*>)\s*&gt;\s*', r'\1', body)  # stray ">" before some link texts in the source
    return re.sub(r'<a href="(https?://(?!se-ml\.github\.io)[^"]+)"', r'<a href="\1" rel="noopener"', body)


def links(raw):
    return re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', raw)


# ---------- covers: one real number per post, drawn in the site's ink and accent ----------
INK, ACC, MUT = 'var(--ink)', 'var(--accent)', 'var(--muted)'


def _c(x, y, r, f):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{f}"/>'


def motif(kind, n):
    s = ''
    if kind == 'graph':
        pts = [(40 + i * (240 / (n - 1)), 110 if i % 2 else 55) for i in range(n)]
        s += '<path d="M' + 'L'.join(f'{x:.1f} {y}' for x, y in pts) + f'" fill="none" stroke="{INK}" stroke-width="1.5"/>'
        s += f'<path d="M{pts[0][0]:.1f} {pts[0][1]}L{pts[2][0]:.1f} {pts[2][1]}M{pts[4][0]:.1f} {pts[4][1]}L{pts[6][0]:.1f} {pts[6][1]}" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="3 4"/>'
        s += ''.join(_c(x, y, 7 if i == n - 1 else 5, ACC if i == n - 1 else INK) for i, (x, y) in enumerate(pts))
    elif kind == 'tiles':
        cols, sz, g = 12, 16, 5
        x0 = (320 - (cols * sz + (cols - 1) * g)) / 2
        for i in range(n):
            x, y = x0 + (i % cols) * (sz + g), 46 + (i // cols) * (sz + g)
            s += (f'<rect x="{x:.1f}" y="{y}" width="{sz}" height="{sz}" fill="none" stroke="{INK}" stroke-width="1.2"/>' if i % 5 == 2
                  else f'<rect x="{x:.1f}" y="{y}" width="{sz}" height="{sz}" fill="{ACC if i == n - 1 else INK}"/>')
    elif kind == 'orbit':
        import math
        s += f'<circle cx="160" cy="80" r="56" fill="none" stroke="{INK}" stroke-width="1.2"/><circle cx="160" cy="80" r="32" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="3 4"/><rect x="148" y="68" width="24" height="24" fill="{ACC}"/>'
        s += ''.join(_c(160 + 56 * math.cos(i / n * 2 * math.pi - .6), 80 + 56 * math.sin(i / n * 2 * math.pi - .6), 6, INK) for i in range(n))
    elif kind == 'loop':
        import math
        s += f'<ellipse cx="160" cy="80" rx="118" ry="44" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="2 4"/>'
        s += ''.join(_c(160 + 118 * math.cos(i / n * 2 * math.pi), 80 + 44 * math.sin(i / n * 2 * math.pi), 4, ACC if i == 0 else INK) for i in range(n))
    elif kind == 'columns':
        w, g = 34, 14
        x0 = (320 - (n * w + (n - 1) * g)) / 2
        s += ''.join(f'<rect x="{x0 + i * (w + g):.1f}" y="34" width="{w}" height="92" fill="{ACC if i == n - 1 else "none"}" stroke="{INK}" stroke-width="1.2"/>' for i in range(n))
    elif kind == 'ticks':
        per = 36
        s += ''.join(f'<line x1="{52 + (i % per) * 6}" y1="{38 + (i // per) * 30}" x2="{52 + (i % per) * 6}" y2="{60 + (i // per) * 30}" stroke="{ACC if i >= n - 1 else INK}" stroke-width="1.4"/>' for i in range(n))
    elif kind == 'rings':
        s += ''.join(f'<circle cx="{112 + i * 48}" cy="80" r="46" fill="none" stroke="{ACC if i == 1 else INK}" stroke-width="1.4"/>' for i in range(n))
    elif kind == 'steps':
        d, w, h = 'M40 130', 240 / n, 80 / n
        for i in range(n):
            d += f'H{40 + (i + 1) * w:.1f}V{130 - (i + 1) * h:.1f}'
        s += ''.join(_c(x, y, 3, MUT) for x, y in [(60, 70), (92, 104), (118, 52), (150, 92), (178, 40), (204, 118), (236, 66), (262, 100)])
        s += f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="2"/>' + _c(280, 50, 6, ACC)
    elif kind == 'checks':
        for i in range(n):
            y = 38 + i * 36
            s += f'<rect x="70" y="{y}" width="20" height="20" fill="none" stroke="{INK}" stroke-width="1.4"/>'
            if i != 1:
                s += f'<path d="M74 {y + 10}l4 4 8-9" fill="none" stroke="{ACC}" stroke-width="2.4"/>'
            s += f'<rect x="104" y="{y + 6}" width="{[150, 110, 170][i % 3]}" height="8" fill="{INK}" opacity="{0.3 if i == 1 else 1}"/>'
    elif kind == 'catalogue':
        cols, sz, g = 19, 11, 3
        x0 = (320 - (cols * sz + (cols - 1) * g)) / 2
        i = 0
        for k, c in enumerate(CATS):
            for _ in by_cat[c]:
                s += f'<rect x="{x0 + (i % cols) * (sz + g):.1f}" y="{50 + (i // cols) * (sz + g)}" width="{sz}" height="{sz}" fill="{ACC if k % 2 else INK}" opacity="{1 if k % 2 else .85}"/>'
                i += 1
    return s


def cover(p, wide=False):
    kind, n, unit = ED['covers'].get(p['slug'], ['checks', 3, ''])
    vb = '-110 22 540 132' if wide else '0 0 320 180'  # wide: a short band, the field extends sideways
    tag = ''
    if p.get('series'):
        s, k = p['series']
        tag = f'<text x="{416 if wide else 306}" y="{36 if wide else 22}" text-anchor="end" class="cv-t">PART {k + 1} / {len(s["posts"])}</text>'
        tag += ''.join(f'<rect x="{(416 if wide else 306) - (len(s["posts"]) - j) * 9 + 2}" y="{42 if wide else 28}" width="7" height="2" fill="{ACC if j == k else MUT}"/>' for j in range(len(s['posts'])))
    label = ''  # owner: no 'n = …' caption on covers
    return (f'<svg class="cover" viewBox="{vb}" role="img" aria-label="Cover figure: {e(f"{n} {unit}" if unit else "abstract figure")} for {e(p["title"])}">'
            f'<rect x="-200" y="0" width="720" height="180" class="cv-bg"/>{motif(kind, n)}{label}{tag}</svg>')


# ---------- shell ----------
NAV = [('practices.html', 'Engineering practices'), ('patterns.html', 'Agentic coding'), ('writing.html', 'Articles'), ('courses.html', 'Courses'), ('publications.html', 'Publications'), ('team.html', 'Team')]
MOON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z"/></svg>'


def tidy_levels(body):
    """No heading skips a level (the source sometimes goes from the title straight to h4)."""
    prev = 1

    def fix(m):
        nonlocal prev
        close, lvl, rest = m.group(1), int(m.group(2)), m.group(3)
        if close:
            return m.group(0)
        new = min(lvl, prev + 1)
        prev = new
        fix.map.append((lvl, new))
        return f'<h{new}{rest}>'
    fix.map = []
    out = re.sub(r'<(/?)h([1-6])([^>]*)>', fix, body)
    it = iter(fix.map)
    return re.sub(r'</h([1-6])>', lambda m: f'</h{next(it)[1]}>', out)


def page(path, title, desc, body, current='', cls='', head='', tail=''):
    r = '' if path == '404.html' else '../' * path.count('/')
    body = internal(body, r)
    body = tidy_levels(body).replace('<pre>', '<pre tabindex="0">')
    if path != '404.html':
        BUILT.append(path)
    nav = ''.join(f'<a href="{r}{h}"{" aria-current=\"page\"" if h == current else ""}>{t}</a>' for h, t in NAV)
    doc = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{'' if PUBLISH else '<meta name="robots" content="noindex">'}
{f'<base href="{SITE_ROOT}">' if path == '404.html' else ''}
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE_URL}/{'' if path == 'index.html' else path}">
<meta property="og:type" content="{'article' if path.startswith(('writing/', 'practice/', 'pattern/')) else 'website'}">
<meta property="og:site_name" content="Software Engineering for Machine Learning">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{SITE_URL}/{'' if path == 'index.html' else path}">
<meta property="og:image" content="{SITE_URL}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="color-scheme" content="light">
<script>document.documentElement.classList.add('js');try{{if(sessionStorage.getItem('seml-rise'))document.documentElement.classList.add('risen');else sessionStorage.setItem('seml-rise','1')}}catch(_){{}}try{{var t=JSON.parse(localStorage.getItem('seml-read')||'{{}}');if(t.size)document.documentElement.style.setProperty('--rs',t.size);if(t.font)document.documentElement.dataset.font=t.font}}catch(_){{}}</script>
<link rel="preload" href="{r}assets/fonts/space-grotesk-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{r}assets/fonts/literata-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{r}assets/site.css">
<link rel="icon" href="{r}assets/mark.svg" type="image/svg+xml">
<script src="{r}assets/site.js" defer></script>
{head}</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <a class="brand" href="{r}index.html" aria-label="SE4ML home"><span class="wm" aria-hidden="true">se<span class="r">4</span><span class="m">ml</span></span></a>
  <nav class="nav" aria-label="Main">{nav}</nav>
  <div class="aa"><button class="aab" type="button" aria-expanded="false" aria-controls="aap" aria-label="Text settings">Aa</button>
    <div class="aap" id="aap" hidden><div class="r"><span>Text size</span><span class="rseg"><button type="button" data-size="-1" aria-label="Smaller text">A−</button><button type="button" data-size="1" aria-label="Larger text">A+</button></span></div>
    <div class="r"><span>Body font</span><span class="rseg"><button type="button" data-font="serif">Serif</button><button type="button" data-font="sans">Sans</button></span></div></div></div>
</header>
<main id="main">
{body}
</main>
{tail}<footer class="foot">
  <div class="foot-in">
    <div class="f-id">
      <a class="f-brand" href="{r}index.html"><span>Software Engineering for Machine Learning</span></a>
      <p><a href="https://www.universiteitleiden.nl/en/science/computer-science" rel="noopener">Leiden Institute of Advanced Computer Science (LIACS),</a> The Netherlands</p>
    </div>
    <nav class="f-col" aria-label="Explore"><h2>Explore</h2><ul>{''.join(f'<li><a href="{r}{h}">{t}</a></li>' for h, t in NAV)}</ul></nav>
    <nav class="f-col" aria-label="Data and reports"><h2>Data and reports</h2><ul><li><a href="{r}checklist.html">Readiness checklist</a></li><li><a href="{r}mlops-ai-engineering.html">MLOps &amp; AI guide</a></li><li><a href="{r}adoption.html">Adoption atlas</a></li><li><a href="{r}ranking.html">Ranking</a></li><li><a href="{r}effects.html">Effects</a></li><li><a href="{r}eu.html">EU guidelines</a></li><li><a href="{r}report2020.html">2020 report</a></li><li><a href="{r}automl-report2020.html">2020 AutoML report</a></li></ul></nav>
  </div>
</footer>
</body>
</html>
'''
    out = ROOT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)


def meter(d):
    n = DIFF.get(d, 0)
    bars = ''.join(f'<i{" class=on" if k < n else ""}></i>' for k in range(3))
    return f'<span class="diff" data-d="{e(d)}"><span class="bars" aria-hidden="true">{bars}</span>{e(d)}</span>'


def post_meta(p):
    bits = [f'<span class="kind">{e(p["area"])}</span>', time_tag(p['date'])]
    if p.get('series'):
        s, k = p['series']
        bits.append(f'Series, part {k + 1} of {len(s["posts"])}')
    return ' · '.join(bits)


def step(x, arrow, label):
    """Small back / next arrow beside the position counter; a dimmed arrow at either end of the list."""
    if not x:
        return f'<span class="step off" aria-hidden="true">{arrow}</span>'
    return f'<a class="step" href="{x[0]}" aria-label="{label}: {e(x[1])}" title="{e(x[1])}">{arrow}</a>'


def pn(prev_, next_, lp='Previous', ln='Next', r=''):
    a = f'<a class="p" href="{r}{prev_[0]}"><span>{lp}</span>{e(prev_[1])}</a>' if prev_ else '<span></span>'
    b = f'<a class="n" href="{r}{next_[0]}"><span>{ln}</span>{e(next_[1])}</a>' if next_ else ''
    return a + b


def crail(toc):
    """Folia's contents rail: tiny, fixed at the far right, only on wide screens."""
    if len(toc) < 2:
        return ''
    return f'<nav class="crail" aria-label="Contents"><ol>{"".join(f"<li><a href=\"#{a}\">{e(t)}</a></li>" for a, t in toc)}</ol></nav>'


def margin_notes(body):
    """Folia's margin notes: a paragraph that cites [n] gets its references beside it.
    Only for posts with their own numbered list ('[n] text' paragraphs); others are left as they are."""
    refs = {}
    for m in re.finditer(r'<p>(?:<a></a>)?\s*\[(\d+)\]\s*([\s\S]*?)</p>', body):
        refs[int(m.group(1))] = m.group(2).strip()
    if len(refs) < 3:
        return body, 0
    body = re.sub(r'<a href="#ref\d+"[^>]*>(\[[\d,\s]+\])</a>', r'\1', body)
    body = re.sub(r'<p>(?:<a></a>)?\s*\[(\d+)\]', lambda m: f'<p id="ref-{m.group(1)}" class="ref"><span class="rn">[{m.group(1)}]</span>', body)
    used = 0

    def para(m):
        nonlocal used
        inner = m.group(1)
        if 'class="ref"' in m.group(0):
            return m.group(0)
        nums = [int(n) for g in re.findall(r'\[(\d+(?:\s*,\s*\d+)*)\]', inner) for n in re.split(r'\s*,\s*', g)]
        nums = [n for n in dict.fromkeys(nums) if n in refs]
        if not nums:
            return m.group(0)
        used += 1
        inner = re.sub(r'\[(\d+(?:\s*,\s*\d+)*)\]', lambda c: '[' + ', '.join(f'<a class="cite" href="#ref-{n}">{n}</a>' if int(n) in refs else n for n in re.split(r'\s*,\s*', c.group(1))) + ']', inner)
        notes = ''.join(f'<p><b>{n}</b>{refs[n]}</p>' for n in nums)
        return f'<div class="blk"><p>{inner}</p><aside class="note">{notes}</aside></div>'
    body = re.sub(r'<p>((?:(?!</p>)[\s\S])*?)</p>', para, body)
    return body, used


# ---------- adoption charts (same data as the live plotly charts, redrawn) ----------
def adoption(p):
    if not p.get('adoption'):
        return ''
    figs = ''
    for k, ch in enumerate(p['adoption']):
        rows, trs = '', ''
        for gi, g in enumerate(ch['groups']):
            vals = [ser['values'][gi] for ser in ch['series']]
            if all(v is None for v in vals):
                rows += f'<li><span class="g">{e(g)}</span><span class="bar empty">no answers</span></li>'
                trs += f'<tr><th scope="row">{e(g)}</th>' + '<td>n/a</td>' * len(vals) + '</tr>'
                continue
            segs = ''.join(f'<span class="s l{j}" style="width:{(v or 0):.2f}%" title="{e(ch["series"][j]["name"])}: {(v or 0):.1f}%"></span>' for j, v in enumerate(vals))
            label = ', '.join(f'{ch["series"][j]["name"]} {(v or 0):.1f}%' for j, v in enumerate(vals))
            rows += f'<li><span class="g">{e(g)}</span><span class="bar" role="img" aria-label="{e(g)}: {e(label)}">{segs}</span><span class="v">{(vals[3] or 0):.0f}%</span></li>'
            trs += f'<tr><th scope="row">{e(g)}</th>' + ''.join(f'<td>{"n/a" if v is None else f"{v:.1f}"}</td>' for v in vals) + '</tr>'
        figs += f'''<figure class="chart"><figcaption>{e(ch["title"])}</figcaption><ul class="bars-list">{rows}</ul>
<details><summary>Data table</summary><table><thead><tr><th scope="col">Group</th>{"".join(f'<th scope="col">{e(s["name"])}</th>' for s in ch["series"])}</tr></thead><tbody>{trs}</tbody></table></details></figure>'''
    legend = ''.join(f'<li><span class="sw l{j}"></span>{e(n)}</li>' for j, n in enumerate(LEVELS))
    return f'''<h2 id="adoption">Adoption</h2>
<div class="adoption"><ul class="legend" aria-label="Answers">{legend}</ul><p class="chart-note">Percentage of answers per group. The number at the end of each bar is the share answering Completely. <a href="../adoption.html">Compare with all practices in the adoption atlas</a>.</p><div class="charts">{figs}</div></div>'''


# ---------- home ----------
def home_course_entries():
    return ''.join(f'''
  <a class="entry" href="courses.html#c-{c["slug"]}">
    <span class="num">{sum(len(p["lectures"]) for p in c["parts"])}<span class="unit">lectures</span></span>
    <span class="what"><span class="name">{e(c["title"])} <span class="arr" aria-hidden="true">→</span></span></span>
  </a>''' for c in COURSES)


def home_courses():
    if not COURSES:
        return ''
    rows = ''.join(f'''<li><a href="courses.html#c-{c["slug"]}"><span class="meta">Course on Folia · {len(c["parts"])} parts · {sum(len(p["lectures"]) for p in c["parts"])} lectures</span><span class="t">{e(c["title"])}</span><span class="arr" aria-hidden="true">→</span></a></li>''' for c in COURSES)
    return f'''<section class="latest wrap" aria-labelledby="courses-h">
  <div class="sec-h"><h2 id="courses-h">Courses</h2><a class="more" href="courses.html">All <span aria-hidden="true">→</span></a></div>
  <ul class="rows">{rows}</ul>
</section>'''



def home():
    lead, rest = posts[0], posts[1:6]
    raw = S['home_raw']
    paras = ''.join(re.findall(r'<p>[\s\S]*?</p>', raw))
    paras = ext(internal(paras, ''))
    # owner, 2026-12-21: drop the pointer to the 2020 report (old); the rest of the sentence stays
    paras = re.sub(r'\s*or read our report on the\s*<a [^>]*>[\s\S]*?</a>', '', paras)
    cats = ' · '.join(f'{c} {len(v)}' for c, v in by_cat.items())
    pubs = ''.join(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' for u, t in links(S['publications_raw']))
    body = f'''
<section class="hero wrap">
  <h1>Software Engineering for <span class="nw">Machine Learning</span></h1>
  <p class="aff"><a href="https://www.universiteitleiden.nl/en/science/computer-science" rel="noopener">Leiden Institute of Advanced Computer Science (LIACS),</a> The Netherlands</p>
  <div class="hero-text">{paras}</div>
</section>
<section class="split wrap{" three" if COURSES else ""}" aria-label="Catalogues and courses">
  <a class="entry" href="practices.html">
    <span class="num">{len(practices)}<span class="unit">practices</span></span>
    <span class="what"><span class="name">Engineering best practices for Machine Learning <span class="arr" aria-hidden="true">→</span></span></span>
  </a>
  <a class="entry" href="patterns.html">
    <span class="num">{len(patterns)}<span class="unit">patterns</span></span>
    <span class="what"><span class="name">Agentic Coding: A Pattern Language <span class="arr" aria-hidden="true">→</span></span></span>
  </a>{home_course_entries()}
</section>
<section class="latest wrap" aria-labelledby="latest-h">
  <div class="sec-h"><h2 id="latest-h">Articles and updates</h2><a class="more" href="writing.html">All {len(posts)} <span aria-hidden="true">→</span></a></div>
  <a class="lead" href="writing/{lead["slug"]}.html">
    <span class="lead-art">{cover(lead)}</span>
    <span class="lead-tx"><span class="meta">{post_meta(lead)}</span>
    <span class="t">{e(lead["title"])}</span>
    <span class="s">{e(lead["summary"])}</span></span>
  </a>
  <ul class="rows">{''.join(f'<li><a href="writing/{p["slug"]}.html"><span class="meta">{post_meta(p)}</span><span class="t">{e(p["title"])}</span><span class="arr" aria-hidden="true">→</span></a></li>' for p in rest)}</ul>
</section>
'''
    home_desc = 'Engineering best practices for machine learning, a pattern language for agentic coding, and research articles from LIACS, Leiden.'
    home_ld = graph_head([
        ORG,
        {
            '@type': 'WebSite',
            '@id': f'{SITE_URL}/#website',
            'name': 'SE4ML: Software Engineering for Machine Learning',
            'alternateName': ['SE4ML', 'SE-ML'],
            'url': f'{SITE_URL}/',
            'description': home_desc,
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
    ])
    page('index.html', 'SE4ML: Software Engineering for Machine Learning', home_desc, body, cls='home', head=home_ld)


# ---------- practices ----------
# The category diagram of the current site (assets/img/SE4ML-practices-diagram.png), as HTML. Topic lines verbatim.
DIAGRAM = {
    'Data': ['Ingesting external sources', 'Versioning, storage, sharing', 'Labeling', 'Bias and fairness control'],
    'Training': ['Feature engineering', 'Model evaluation', 'Testing and peer review', 'Training automation'],
    'Team': ['Formation', 'Collaboration', 'Communication', 'Decision making'],
    'Deployment': ['Automated deployment', 'Shadow models', 'Logging and monitoring', 'Roll-back'],
    'Coding': ['Test automation', 'Continuous integration', 'Quality control', 'Security assurance'],
    'Governance': ['Establish values', 'Ensure transparency', 'Assess risks', 'Independent audits'],
}


def team_range(p):
    """Mostly + Completely by team size (the atlas default): one value per group with an answer. None when there is no data."""
    ch = next((c for c in p.get('adoption') or [] if c['title'] == 'Adoption by team size'), None)
    if not ch:
        return None
    ser = {x['name']: x['values'] for x in ch['series']}
    pts = [(g, ser['Mostly'][i] + ser['Completely'][i]) for i, g in enumerate(ch['groups'])
           if ser['Mostly'][i] is not None and ser['Completely'][i] is not None]
    return pts or None


def adoption_strip(p):
    pts = team_range(p)
    if not pts:
        return '<span class="lv-none">no data</span>'
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    dots = ''.join(f'<circle cx="{v:.1f}" cy="5" r="2.6"/>' for _, v in pts)
    label = ', '.join(f'{g} {v:.0f}%' for g, v in pts)
    return (f'<span class="ad" role="img" aria-label="Mostly or Completely by team size: {e(label)}">'
            f'<svg viewBox="-3 0 106 10" aria-hidden="true"><line class="ad-t" x1="0" x2="100" y1="5" y2="5"/><line class="ad-t" x1="50" x2="50" y1="2" y2="8"/>'
            f'<line class="ad-r" x1="{lo:.1f}" x2="{hi:.1f}" y1="5" y2="5"/>{dots}</svg>'
            f'<span class="ad-v" aria-hidden="true">{lo:.0f} to {hi:.0f}%</span></span>')


def practices_index():
    def area(c):
        return f'<a class="dg-a dg-{c.lower()}" href="#{c.lower()}"><span class="dg-n">{c}</span><span class="dg-t">{"<br>".join(e(t) for t in DIAGRAM[c])}</span></a>'
    diagram = f'''<figure class="dg" aria-label="The six categories of practices; each links to its part of the list">
  <div class="dg-frame">
    {area("Governance")}
    <div class="dg-in">
      <div class="dg-core">{area("Data")}{area("Training")}{area("Team")}{area("Deployment")}<span class="dg-plus" aria-hidden="true">+</span></div>
      {area("Coding")}
    </div>
  </div>
</figure>'''
    eff = {x: [g['name'] for g in PAGES.get('effects', {}).get('groups', []) if x in g['practices']] for x in BYSLUG}
    eu = {x: [g['name'] for g in PAGES.get('eu', {}).get('groups', []) if x in g['practices']] for x in BYSLUG}

    def tagbtns(kind, names):
        if not names:
            return ''
        return ''.join(f'<button type="button" class="tg" data-f="{kind}" data-v="{e(n)}">{e(n)}</button>' for n in names)
    groups = ''
    for c, items in by_cat.items():
        rows = ''
        for p in items:
            d = p['difficulty']
            rows += (f'<li data-d="{e(d)}" data-eff="{e("|".join(eff[p["slug"]]))}" data-eu="{e("|".join(eu[p["slug"]]))}" data-q="{e((p["title"] + " " + p["intent"]).lower())}">'
                     f'<a href="practice/{p["slug"]}.html"><span class="n">{p["n"]}</span><span class="t" style="view-transition-name:p-{p["slug"]}">{e(p["title"])}</span></a>'
                     f'<span class="lv lv-d"><button type="button" class="tg tg-d" data-f="d" data-v="{e(d)}" aria-label="Show only {e(d)} practices">{meter(d)}</button></span>'
                     f'<span class="lv lv-a">{adoption_strip(p)}</span>'
                     f'<span class="lv lv-e">{tagbtns("eff", eff[p["slug"]])}</span>'
                     f'<span class="lv lv-u">{tagbtns("eu", eu[p["slug"]])}</span></li>')
        groups += f'<section class="pc-g" id="{c.lower()}" aria-labelledby="g-{c.lower()}"><h2 id="g-{c.lower()}">{c}</h2><ol class="pc-list">{rows}</ol></section>'

    lenses = [('d', 'Difficulty', 'ranking.html', 'How the ranking works'),
              ('a', 'Adoption', 'adoption.html', 'Open the adoption atlas'),
              ('e', 'Effects', 'effects.html', 'About the effects'),
              ('u', 'EU requirement', 'eu.html', 'About the EU requirements')]
    seg = ''.join(f'<button type="button" data-lens="{k}" aria-pressed="{"true" if k == "d" else "false"}">{n.replace(" requirement", '<span class="m-hide"> requirement</span>')}</button>' for k, n, _, _ in lenses)
    abouts = ''.join(f'<a class="lens-about" data-for="{k}" href="{h}"{"" if k == "d" else " hidden"}>{t} <span class="arr" aria-hidden="true">→</span></a>' for k, _, h, t in lenses)
    notes = {'d': 'Difficulty is ranked from how often teams adopt each practice. Select a level to show only those practices.',
             'a': 'Share of teams answering Mostly or Completely, one dot per team size; the line spans the lowest to the highest group.',
             'e': 'The effects each practice goes with. Select an effect to show only its practices.',
             'u': 'The EU requirements for trustworthy AI each practice addresses. Select one to show only its practices.'}
    note = ''.join(f'<p class="lens-note" data-for="{k}"{"" if k == "d" else " hidden"}>{t}</p>' for k, t in notes.items())
    intro = ext(internal(S['practices_intro'], ''))
    intro = re.sub(r'^(<br>\s*)+', '', intro.strip())
    intro = '<p>' + re.sub(r'(\s*<br>\s*){2,}', '</p><p>', intro) + '</p>'
    intro = re.sub(r'<p>\s*</p>', '', intro)
    intro = re.sub(r'\s*We are continuously running a\s*(?:<a [^>]*>)?\s*global survey\s*(?:</a>)?\s*among ML engineering teams to measure the adoption of these practices\.', '', intro)  # owner: no reference to the survey
    body = f'''
<section class="page-h wrap pc-head">
  <h1>Engineering best practices for <span class="nw">Machine Learning</span></h1>
  {diagram}
  <div class="intro-text read">{intro}</div>
  <p class="sub see">Use the <a href="checklist.html">readiness checklist</a> or read the <a href="mlops-ai-engineering.html">MLOps &amp; AI engineering guide</a>.</p>
</section>
<div class="pc-bar wrap" role="search" aria-label="Find practices">
  <label class="search"><span class="vh">Search practices</span><input type="search" id="q" placeholder="Search {len(practices)} practices" autocomplete="off"><kbd aria-hidden="true">/</kbd></label>
  <div class="lens" role="group" aria-label="Show for each practice">{seg}</div>
  {abouts}
  <div class="pc-row2">{note}<div class="pc-state"><span id="count" aria-live="polite"></span> <span id="chip"></span><button type="button" id="reset" hidden>Clear</button></div></div>
</div>
<div class="pc wrap" id="cat" data-lens="d">{groups}<p class="none" hidden>No practice matches.</p></div>'''
    pr_title = f'Machine Learning Best Practices: {len(practices)} Engineering Guidelines · SE4ML'
    pr_desc = f'{len(practices)} machine learning best practices across six categories (Data, Training, Coding, Deployment, Team, Governance), with adoption data, effects, and EU guidelines.'
    pr_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': pr_title,
            'description': pr_desc,
            'url': f'{SITE_URL}/practices.html',
            'dateModified': datetime.date.today().isoformat(),
            'isPartOf': {'@id': f'{SITE_URL}/#website'},
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Engineering practices', f'{SITE_URL}/practices.html')]),
    ])
    page('practices.html', pr_title, pr_desc, body, 'practices.html', 'catalogue-page', head=pr_ld)


def practice_pages():
    for i, p in enumerate(practices):
        siblings = by_cat[p['cat']]
        k = siblings.index(p)
        prev_ = (practices[i - 1]['slug'] + '.html', practices[i - 1]['title']) if i else None
        next_ = (practices[i + 1]['slug'] + '.html', practices[i + 1]['title']) if i + 1 < len(practices) else None
        sec = ''
        for name in ['Motivation', 'Applicability', 'Description']:
            if p['sections'].get(name):
                part = ext(internal(p["sections"][name], "../"))
                if '<h3' not in part:  # the source jumps from the section title to h4
                    part = re.sub(r'<(/?)h4>', r'<\1h3>', part)
                sec += f'<h2 id="{slugify(name)}">{name}</h2>{part}'
        sec += adoption(p)
        rel = related(p)
        if rel:
            sec += f'<h2 id="related">Related practices</h2>{rel}'
        if p['sections'].get('Read more'):
            sec += f'<h2 id="read-more">Read more</h2>{ext(internal(p["sections"]["Read more"], "../"))}'
        toc = [(slugify(n), n) for n in ['Motivation', 'Applicability', 'Description'] if p['sections'].get(n)]
        if p.get('adoption'):
            toc.append(('adoption', 'Adoption'))
        if rel:
            toc.append(('related', 'Related practices'))
        if p['sections'].get('Read more'):
            toc.append(('read-more', 'Read more'))
        same = ''.join(f'<li{" aria-current=\"page\"" if q is p else ""}><a href="{q["slug"]}.html"><span class="n">{q["n"]}</span>{e(q["title"])}</a></li>' for q in siblings)
        body = f'''
<div class="reader wrap">
<article class="entry-page">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="../practices.html">Engineering practices</a> / <a href="../practices.html#{p["cat"].lower()}">{e(p["cat"])}</a></nav>
  <h1 style="view-transition-name:p-{p["slug"]}">{e(p["title"])}</h1>
  {f'<p class="facts">{e(authors)}</p>' if (authors := re.sub(r"^[^•]*•\s*", "", p.get("meta", "")) if "•" in p.get("meta", "") else "") else ""}
  <p class="facts pfacts">{step(prev_, "←", "Previous practice")}<span class="pos">{p["n"]} / {len(practices)}</span>{step(next_, "→", "Next practice")}<span class="dot" aria-hidden="true">·</span><a class="fl" href="../practices.html#{p["cat"].lower()}">{e(p["cat"])}</a><span class="dot" aria-hidden="true">·</span><a class="diff-link" href="{f"../adoption.html#p-{p['n']}" if p.get("adoption") else "../ranking.html"}" title="{"See its adoption in the atlas" if p.get("adoption") else "How the ranking works"}">Difficulty: {meter(p["difficulty"])}</a>{fact_tags(p)}</p>
  <div class="intent key"><h2 class="lab">Intent</h2><p>{e(p["intent"])}</p></div>
  <div class="read">{sec}</div>
  <nav class="pn" aria-label="Previous and next practice">{pn(prev_, next_)}</nav>
  <section class="more-list" aria-labelledby="sib-h"><h2 id="sib-h">{e(p["cat"])} practices <span>{k + 1} of {len(siblings)}</span></h2><ol class="sib">{same}</ol></section>
</article>
</div>
{crail(toc)}'''
        p_url = f'{SITE_URL}/practice/{p["slug"]}.html'
        p_desc = meta_desc(p['intent'], p['sections'].get('Motivation') or p['sections'].get('Description', ''))
        p_ld = graph_head([
            {
                '@type': 'TechArticle',
                'headline': p['title'],
                'description': p_desc,
                'url': p_url,
                'mainEntityOfPage': p_url,
                'author': parse_authors(p.get('meta', '')),
                'publisher': ORG,
                'articleSection': p['cat'],
                'inLanguage': 'en',
            },
            breadcrumbs([
                ('Engineering practices', f'{SITE_URL}/practices.html'),
                (p['cat'], f'{SITE_URL}/practices.html#{p["cat"].lower()}'),
                (p['title'], p_url),
            ]),
        ])
        page(f'practice/{p["slug"]}.html', page_title(p['title']), p_desc, body, 'practices.html', 'entry-pg', head=p_ld)


# ---------- patterns ----------
def patterns_index():
    rows = ''.join(f'''<li><a href="pattern/{p["slug"]}.html"><span class="n">{p["n"]}</span><span class="tx"><span class="t" style="view-transition-name:a-{p["slug"]}">{e(p["title"])}</span><span class="i">{e(p["intent"])}</span></span><span class="arr" aria-hidden="true">→</span></a></li>''' for p in patterns)
    raw = S['patterns_intro']
    raw = raw[:raw.rfind('</p>') + 4].replace('<br>', '')  # drop the old List/Table tabs after the text
    intro = ext(internal(raw, ''))
    # owner: the opening no longer presents agentic coding as new (option C, 2026-12-21)
    intro, k = re.subn(r'Agentic coding is a software development practice in which developers delegate\s+substantial parts of discovery,\s+specification, implementation, and verification to AI agents\.\s+The relevant question is therefore not only what\s+these systems can generate, but how their use should be organised, supervised, and constrained in real\s+development settings\.',
                       'In agentic coding, developers delegate substantial parts of discovery, specification, implementation, and verification to AI agents. Our concern is therefore less with the generative capabilities of these systems than with how their use should be organised, supervised, and constrained in real development settings.', intro)
    assert k == 1, 'patterns intro: opening sentence not found'
    intro, k = re.subn(r'This page presents nine patterns for structuring this work\.', 'We synthesise nine patterns for structuring this work.', intro)
    assert k == 1, 'patterns intro: second paragraph not found'
    body = f'''
<section class="page-h wrap pt-head">
  <h1>Agentic Coding: A Pattern Language</h1>
  <p class="sub see">Read the companion essay: <a href="writing/2026-agentic-patterns.html">Towards a Pattern Language for Agentic Coding</a>.</p>
</section>
<div class="wrap two">
  <div class="read intro-text">{intro}</div>
  <div><h2 class="seq-h">Pattern Catalog</h2><ol class="seq">{rows}</ol></div>
</div>'''
    pt_title = 'Agentic Coding: A Pattern Language · SE4ML'
    pt_desc = 'Nine patterns for supervised human-AI software development, from discovery to cleanup.'
    pt_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': pt_title,
            'description': pt_desc,
            'url': f'{SITE_URL}/patterns.html',
            'isPartOf': {'@id': f'{SITE_URL}/#website'},
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Agentic coding', f'{SITE_URL}/patterns.html')]),
    ])
    page('patterns.html', pt_title, pt_desc, body, 'patterns.html', 'patterns-page', head=pt_ld)


def pattern_pages():
    for i, p in enumerate(patterns):
        s = p['sections']
        long_body, toc = add_ids(ext(internal(s.get('Long form', ''), '../')))
        toc = [('problem', 'Problem'), ('pattern', 'Pattern')] + toc
        steps = ''.join(f'<li><a href="{q["slug"]}.html"{" aria-current=\"page\"" if q is p else ""} title="{e(q["title"])}"><span class="vh">{q["n"]}. {e(q["title"])}</span><span aria-hidden="true">{q["n"]}</span></a></li>' for q in patterns)
        prev_ = (patterns[i - 1]['slug'] + '.html', patterns[i - 1]['title']) if i else None
        next_ = (patterns[i + 1]['slug'] + '.html', patterns[i + 1]['title']) if i + 1 < len(patterns) else None
        body = f'''
<div class="reader wrap">
<article class="entry-page">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="../patterns.html">Agentic coding</a></nav>
  <ol class="stepper" aria-label="The nine patterns">{steps}</ol>
  <h1 style="view-transition-name:a-{p["slug"]}">{e(p["title"])}</h1>
  <p class="facts">{e(p.get("meta", ""))}</p>
  <p class="facts">{p["n"]} / {len(patterns)} · {e(p["focus"])}</p>
  <div class="intent key"><h2 class="lab">Intent</h2><p>{e(p["intent"])}</p></div>
  <div class="pair">
    <div><h2>Correct Use</h2>{s.get("Correct Use", "")}</div>
    <div class="skip-side"><h2>Failure Mode If Skipped</h2>{s.get("Failure Mode If Skipped", "")}</div>
  </div>
  <div class="read">
    <h2 id="problem">Problem</h2>{s.get("Problem", "")}
    <h2 id="pattern">Pattern</h2>{s.get("Pattern", "")}
    {long_body}
  </div>
  <p class="sub see">Background essay: <a href="../writing/2026-agentic-patterns.html">Towards a Pattern Language for Agentic Coding</a>.</p>
  <nav class="pn" aria-label="Previous and next pattern">{pn(prev_, next_)}</nav>
</article>
</div>
{crail(toc)}'''
        pt_url = f'{SITE_URL}/pattern/{p["slug"]}.html'
        pt_desc = meta_desc(p['intent'], s.get('Problem', ''))
        pt_meta = p.get('meta', '')
        pt_date = iso_date(pt_meta.split('•', 1)[0]) if '•' in pt_meta else iso_date(pt_meta)
        pt_article = {
            '@type': 'TechArticle',
            'headline': p['title'],
            'description': pt_desc,
            'url': pt_url,
            'mainEntityOfPage': pt_url,
            'author': parse_authors(pt_meta),
            'publisher': ORG,
            'articleSection': 'Agentic coding',
            'inLanguage': 'en',
        }
        if pt_date:
            pt_article['datePublished'] = pt_date
        pt_ld = graph_head([
            pt_article,
            breadcrumbs([
                ('Agentic coding', f'{SITE_URL}/patterns.html'),
                (p['title'], pt_url),
            ]),
        ])
        page(f'pattern/{p["slug"]}.html', page_title(p['title']), pt_desc, body, 'patterns.html', 'entry-pg', head=pt_ld)


# ---------- blog: research index ----------
def series_shelf(s, r=''):
    ps = s['posts']
    path = ''.join(f'<li><a href="{r}writing/{p["slug"]}.html"><span class="art">{cover(p)}</span><span class="pl">Part {k + 1}</span><span class="t">{e(p["title"])}</span><span class="d">{e(p["date"])}</span></a></li>' for k, p in enumerate(ps))
    return f'''<section class="shelf" aria-labelledby="s-{s["id"]}">
  <div class="shelf-h"><p class="meta">Series · {len(ps)} parts · {e(ps[0]["date"])} to {e(ps[-1]["date"])}</p><h2 id="s-{s["id"]}">{e(s["name"])}</h2><a class="more" href="{r}writing/{ps[0]["slug"]}.html">Start with part 1 <span aria-hidden="true">→</span></a></div>
  <ol class="path">{path}</ol>
</section>'''


def writing_index():
    """One list, newest first, with a small illustration per article. A series appears once, as a block, at the date of its newest part."""
    areas = list(ED['areas'].keys())
    acount = Counter(p['area'] for p in posts)
    chips = ''.join(f'<button type="button" data-area="{e(a)}" aria-pressed="false">{e(a)} <span>{acount[a]}</span></button>' for a in areas)
    thumb = lambda p: f'<span class="art" aria-hidden="true">{cover(p)}</span>'

    def row(p):
        return (f'<li class="tl-a" data-area="{e(p["area"])}"><a href="writing/{p["slug"]}.html">{thumb(p)}'
                f'<span class="tx"><span class="k">{time_tag(p["date"])} · {e(p["area"])}</span><span class="t">{e(p["title"])}</span><span class="s">{e(p["summary"])}</span></span></a></li>')

    def series_row(sr):
        ps = sr['posts']
        parts = ''.join(f'<li><a href="writing/{p["slug"]}.html">{thumb(p)}<span class="pn-n">{k + 1}</span><span class="tx"><span class="t">{e(p["title"])}</span><span class="k">{time_tag(p["date"])}</span></span></a></li>' for k, p in enumerate(ps))
        y0, y1 = ps[0]['date'][-4:], ps[-1]['date'][-4:]
        span = f'{ps[0]["date"].split()[0]} to {ps[-1]["date"].split()[0]} {y1}' if y0 == y1 else f'{ps[0]["date"]} to {ps[-1]["date"]}'
        return (f'<li class="tl-s" data-area="{e("|".join(sorted({p["area"] for p in ps})))}"><section aria-labelledby="s-{sr["id"]}">'
                f'<p class="tl-k">Series · {len(ps)} parts · {e(span)}</p><h2 id="s-{sr["id"]}">{e(sr["name"])}</h2>'
                f'<ol class="tl-parts">{parts}</ol></section></li>')

    in_series = {p['slug'] for sr in SERIES for p in sr['posts']}
    newest = {min(sr['posts'], key=posts.index)['slug']: sr for sr in SERIES}
    items = ''.join(series_row(newest[p['slug']]) if p['slug'] in newest else row(p) for p in posts if p['slug'] in newest or p['slug'] not in in_series)
    body = f'''
<section class="page-h wrap">
  <h1>Articles and updates</h1>
</section>
<div class="controls wrap ri-controls">
  <div class="chips" role="group" aria-label="Area"><button type="button" data-area="" aria-pressed="true">All <span>{len(posts)}</span></button>{chips}</div>
</div>
<div class="wrap tl-wrap" id="ri"><ol class="tl">{items}</ol></div>'''
    w_title = 'Articles on Software Engineering for ML · SE4ML'
    w_desc = 'Research articles, literature studies, and survey reports on software engineering for machine learning and agentic coding from LIACS, Leiden.'
    w_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': w_title,
            'description': w_desc,
            'url': f'{SITE_URL}/writing.html',
            'isPartOf': {'@id': f'{SITE_URL}/#website'},
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Articles', f'{SITE_URL}/writing.html')]),
    ])
    page('writing.html', w_title, w_desc, body, 'writing.html', 'writing-page', head=w_ld)


def series_strip(p):
    """A series article opens with the whole series: every part as a small cover, the current one marked."""
    if not p.get('series'):
        return ''
    sr, k = p['series']
    ps = sr['posts']
    li = ''.join(f'''<li><a href="{q["slug"]}.html"{' aria-current="page"' if j == k else ''}><span class="pl">Part {j + 1}</span><span class="t">{e(q["title"])}</span></a></li>''' for j, q in enumerate(ps))
    return f'''<nav class="sstrip" aria-label="Series: {e(sr["name"])}">
  <p class="sstrip-h">This article is part {k + 1} of {len(ps)} in the series <a href="../writing.html#s-{sr["id"]}">{e(sr["name"])}</a>.</p>
  <ol>{li}</ol>
</nav>'''


def series_box(p):
    if not p.get('series'):
        return ''
    s, k = p['series']
    items = ''.join(f'<li{" aria-current=\"page\"" if j == k else ""}><a href="{q["slug"]}.html"><span class="pl">{j + 1}</span><span>{e(q["title"])}</span></a></li>' for j, q in enumerate(s['posts']))
    return f'''<nav class="series" aria-label="Series: {e(s["name"])}"><p class="meta">Series · part {k + 1} of {len(s["posts"])}</p><h2>{e(s["name"])}</h2>
<ol>{items}</ol><div class="ruler" aria-hidden="true">{"".join(f'<i class="{"on" if j <= k else ""}"></i>' for j in range(len(s["posts"])))}</div></nav>'''


def article_pages():
    for i, p in enumerate(posts):
        src = p['body']
        if src.count('<h2>') < src.count('<h3>'):  # most posts start their sections at h3
            src = src.replace('<h3>', '<h2>').replace('</h3>', '</h2>').replace('<h4>', '<h3>').replace('</h4>', '</h3>')
        b, toc = add_ids(ext(internal(src, '../')))
        if p.get('series'):
            s, k = p['series']
            ps = s['posts']
            prev_ = (ps[k - 1]['slug'] + '.html', ps[k - 1]['title']) if k else None
            next_ = (ps[k + 1]['slug'] + '.html', ps[k + 1]['title']) if k + 1 < len(ps) else None
            nav = f'<nav class="pn series-pn" aria-label="Previous and next part">{pn(prev_, next_, f"Part {k} · previous", f"Part {k + 2} · next")}</nav>'
            if not next_:
                nav = nav.replace('</nav>', f'<p class="end">This is the last part of {e(s["name"])}.</p></nav>')
        else:
            newer, older = (posts[i - 1] if i else None), (posts[i + 1] if i + 1 < len(posts) else None)
            nav = f'<nav class="pn" aria-label="Older and newer articles">{pn((older["slug"] + ".html", older["title"]) if older else None, (newer["slug"] + ".html", newer["title"]) if newer else None, "Older", "Newer")}</nav>'
        # owner: references stay at the bottom, as in the source (margin notes off)
        body = f'''
<div class="reader wrap article">
  <div class="a-cover">{cover(p, wide=True)}</div>
  <article>
    <div class="blk head-blk">
      <header class="a-h">
        <h1>{e(p["title"])}</h1>
        <p class="facts">{meta_with_time(p["meta"])} · {p["minutes"]} min read</p>
        {series_strip(p)}
      </header>
    </div>
    <div class="read prose">{b}</div>
    {nav}
  </article>
</div>
{crail(toc)}'''
        a_url = f'{SITE_URL}/writing/{p["slug"]}.html'
        a_title = 'Announcing the 2020 SE4ML Survey Report · SE4ML' if p['slug'] == '2020-report2020' else page_title(p['title'])
        a_desc = meta_desc(p['summary'])
        a_date = iso_date(p['date'])
        a_schema = {
            '@type': 'Article',
            'headline': p['title'],
            'description': a_desc,
            'url': a_url,
            'mainEntityOfPage': a_url,
            'author': parse_authors(p['authors']) if p.get('authors') else ORG,
            'publisher': ORG,
            'articleSection': p['area'],
            'inLanguage': 'en',
        }
        if a_date:
            a_schema['datePublished'] = a_date
        a_ld = graph_head([
            a_schema,
            breadcrumbs([
                ('Articles', f'{SITE_URL}/writing.html'),
                (p['title'], a_url),
            ]),
        ])
        page(f'writing/{p["slug"]}.html', a_title, a_desc, body, 'writing.html', 'reader-pg', head=a_ld)


# ---------- effects, EU guidelines, ranking, reports, survey (the smaller pages of the live site) ----------
BYSLUG = {p['slug']: p for p in practices}
SHORT = {'Effects of the practices': 'effects', 'EU Guidelines for Trustworthy AI': 'eu'}


def anchor(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def fact_tags(p):
    """Effects and EU requirements, inline in the facts line, each linking to its group."""
    out = ''
    for key, label in (('effects', 'Effect'), ('eu', 'EU')):
        names = [g['name'] for g in PAGES.get(key, {}).get('groups', []) if p['slug'] in g['practices']]
        if names:
            links = ', '.join(f'<a class="fl" href="../{key}.html#{anchor(n)}">{e(n)}</a>' for n in names)
            out += f'<span class="dot" aria-hidden="true">·</span><span>{label}{"s" if len(names) > 1 and key == "effects" else ""}: {links}</span>'
    return out


def tags_of(p):
    out = []
    for key, label in (('effects', 'Effect'), ('eu', 'EU requirement')):
        for g in PAGES.get(key, {}).get('groups', []):
            if p['slug'] in g['practices']:
                out.append(f'<li><a href="../{key}.html#{anchor(g["name"])}"><span>{label}</span>{e(g["name"])}</a></li>')
    return f'<ul class="tags" aria-label="Effects and EU requirements">{"".join(out)}</ul>' if out else ''


def intro_of(body):
    """The text before the first group heading, verbatim."""
    cut = re.search(r'<h[2-4]>', body)
    return internal(ext(body[:cut.start()] if cut else body), '')


def group_lists(key):
    out = ''
    for g in PAGES[key]['groups']:
        rows = ''.join(f'<li><a href="practice/{q["slug"]}.html"><span class="n">{q["n"]}</span><span class="t">{e(q["title"])}</span><span class="c">{e(q["cat"])}</span></a></li>' for q in (BYSLUG[x] for x in g['practices'] if x in BYSLUG))
        out += f'<section class="pgrp" id="{anchor(g["name"])}" aria-labelledby="h-{anchor(g["name"])}"><h2 id="h-{anchor(g["name"])}">{e(g["name"])} <span>{len(g["practices"])}</span></h2><ol class="plist">{rows}</ol></section>'
    return out


def matrix(key, col_label):
    """Practices (rows) against groups (columns): which practice serves which group. Same data as the lists below it."""
    groups = PAGES[key]['groups']
    seen = []
    for g in groups:
        for x in g['practices']:
            if x not in seen and x in BYSLUG:
                seen.append(x)
    seen.sort(key=lambda x: BYSLUG[x]['n'])
    head = ''.join(f'<th scope="col"><a href="#{anchor(g["name"])}">{e(g["name"])}</a></th>' for g in groups)
    body = ''
    for x in seen:
        q = BYSLUG[x]
        cells = ''.join(f'<td>{"<span class=\"dot\" aria-hidden=\"true\"></span><span class=\"sr\">yes</span>" if x in g["practices"] else "<span class=\"sr\">no</span>"}</td>' for g in groups)
        k = sum(x in g['practices'] for g in groups)
        body += f'<tr{" class=\"multi\"" if k > 1 else ""}><th scope="row"><a href="practice/{x}.html"><span class="n">{q["n"]}</span>{e(q["title"])}</a></th>{cells}</tr>'
    multi = sum(1 for x in seen if sum(x in g['practices'] for g in groups) > 1)
    return f'''<figure class="matrix-fig">
  <div class="tbl-wrap"><table class="matrix"><caption class="sr">Practices by {col_label}</caption><thead><tr><th scope="col">Practice</th>{head}</tr></thead><tbody>{body}</tbody></table></div>
  {f'<figcaption>{len(seen)} practices across {len(groups)} {col_label}. {multi} of them appear under more than one; their rows are marked. Same lists as below, drawn as one table.</figcaption>' if multi else ''}
</figure>'''


def small_page(key, cls=''):
    d = PAGES[key]
    return d, internal(ext(d['body']), '')


def effects_page():
    d = PAGES['effects']
    body = f'''
<section class="page-h wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / Effects</nav>
  <h1>{e(d["title"])}</h1>
  <div class="sub read">{intro_of(d["body"])}</div>
</section>
<div class="wrap">{matrix("effects", "effects")}<div class="groups">{group_lists("effects")}</div></div>'''
    eff_title = 'Effects of ML Engineering Practices · SE4ML'
    eff_desc = meta_desc('Which sets of machine learning engineering practices predict agility, software quality, team effectiveness, and traceability in empirical studies.')
    eff_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': eff_title,
            'description': eff_desc,
            'url': f'{SITE_URL}/effects.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('Effects', f'{SITE_URL}/effects.html'),
        ]),
    ])
    page('effects.html', eff_title, eff_desc, body, 'practices.html', head=eff_ld)


def eu_page():
    d = PAGES['eu']
    f = d.get('figure') or {}
    cap = re.sub(r'<img[^>]*>', '', f.get('caption', ''))
    n = len(d['groups'])
    body = f'''
<section class="page-h wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / EU guidelines</nav>
  <h1>{e(d["title"])}</h1>
</section>
<div class="wrap eu-top">
  <div class="read">{intro_of(d["body"])}</div>
  <figure class="eu-fig"><img src="assets/img/eu.jpg" alt="The seven requirements for trustworthy AI of the EU High-Level Expert Group on AI, around the note that they are to be evaluated throughout the AI system's life cycle" width="475" height="478">
  <figcaption>{cap}</figcaption></figure>
</div>
<div class="wrap">{matrix("eu", "requirements")}
<p class="fig-note">The page lists practices for {n} of the 7 requirements in the picture.</p>
<div class="groups">{group_lists("eu")}</div></div>'''
    eu_title = 'EU Guidelines for Trustworthy AI in ML · SE4ML'
    eu_desc = meta_desc('Machine learning engineering practices mapped to the EU High-Level Expert Group requirements for trustworthy AI.')
    eu_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': eu_title,
            'description': eu_desc,
            'url': f'{SITE_URL}/eu.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('EU guidelines', f'{SITE_URL}/eu.html'),
        ]),
    ])
    page('eu.html', eu_title, eu_desc, body, 'practices.html', head=eu_ld)


def ranking_page():
    d, b = small_page('ranking')
    f = d.get('figure')
    levels = [('basic', 'Basic'), ('medium', 'Medium'), ('advanced', 'Advanced')]
    cols = ''
    for key, lab in levels:
        qs = [q for q in practices if (q.get('difficulty') or '').lower() == key]
        rows = ''.join(f'<li><a href="practice/{q["slug"]}.html"><span class="n">{q["n"]}</span><span class="t">{e(q["title"])}</span><span class="c">{e(q["cat"])}</span></a></li>' for q in qs)
        cols += f'<section class="pgrp" aria-labelledby="rk-{key}"><h2 id="rk-{key}">{lab} <span>{len(qs)}</span></h2><ol class="plist">{rows}</ol></section>'
    rest = [q for q in practices if (q.get('difficulty') or '').lower() not in {k for k, _ in levels}]
    fig = f'<figure class="eu-fig"><img src="{e(f["src"])}" alt="The practices ranked by adoption" loading="lazy"><figcaption>{re.sub(r"<img[^>]*>", "", f["caption"])}</figcaption></figure>' if f else ''
    body = f'''
<section class="page-h wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / Ranking</nav>
  <h1>{e(d["title"])}</h1>
</section>
<div class="wrap eu-top"><div class="read">{b}</div>{fig}</div>
<div class="wrap"><p class="fig-note">The practice pages, grouped by the difficulty each one shows. {len(rest)} practices carry no difficulty yet. <a href="adoption.html">See the adoption behind the ranking in the adoption atlas</a>.</p>
<div class="groups three">{cols}</div></div>'''
    rk_title = 'Ranking ML Engineering Practices by Adoption · SE4ML'
    rk_desc = meta_desc('How 57 machine learning engineering practices are ranked by empirical adoption into basic, medium, and advanced difficulty levels.')
    rk_ld = graph_head([
        ORG,
        {
            '@type': 'WebPage',
            'name': rk_title,
            'description': rk_desc,
            'url': f'{SITE_URL}/ranking.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('Ranking', f'{SITE_URL}/ranking.html'),
        ]),
    ])
    page('ranking.html', rk_title, rk_desc, body, 'practices.html', head=rk_ld)


def report_page(key):
    d, b = small_page(key)
    pdf = re.search(r'<a href="([^"]+\.pdf)"', b)
    b = re.sub(r'<p><a href="[^"]+\.pdf">[\s\S]*?</a></p>', '', b)
    b = re.sub(r'<p>To contribute to future versions of our survey report[\s\S]*?</p>', '', b)  # owner: the survey is closed
    actions = (f'<a class="btn" href="{pdf.group(1)}" rel="noopener">Download the report (PDF)</a>' if pdf else '') + (f'<a class="more" href="{e(d["embed"].replace("/preview", "/view"))}" rel="noopener">Open the preview on Google Drive <span aria-hidden="true">→</span></a>' if d.get('embed') else '')
    body = f'''
<div class="reader wrap">
<article class="entry-page">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="publications.html">Publications</a> / Report</nav>
  <p class="meta">Survey report · 2020</p>
  <h1>{e(d["title"])}</h1>
  <div class="read">{b}</div>
  <p class="actions">{actions}</p>
</article>
</div>'''
    r_url = f'{SITE_URL}/{key}.html'
    r_title = f'{d["title"]} · SE4ML'
    r_desc = meta_desc(b)
    r_ld = graph_head([
        {
            '@type': 'Report',
            'name': d['title'],
            'headline': d['title'],
            'description': r_desc,
            'url': r_url,
            'datePublished': '2020',
            'author': ORG,
            'publisher': ORG,
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Publications', f'{SITE_URL}/publications.html'),
            (d['title'], r_url),
        ]),
    ])
    page(f'{key}.html', r_title, r_desc, body, 'publications.html', head=r_ld)


def survey_page():
    d, b = small_page('survey')
    b = re.sub(r'(<br>\s*)+</p>', '</p>', b)
    b = re.sub(r'<p>Please share the survey:\s*</p>\s*<p>[\s\S]*?</p>', '', b)
    share = re.findall(r'<a href="((?:https://twitter|mailto:\?)[^"]+)"', internal(ext(d['body']), ''))
    survey = re.search(r'href="(https://leidenuniv[^"]+)"', b)
    b = re.sub(r'<h3>[\s\S]*?</h3>', '', b)
    for a_, b_ in [('We are running an online survey', 'We ran an online survey'),
                   ('We do not collect any personal information. All answers are processed confidentially.', 'We did not collect any personal information. All answers were processed confidentially.'),
                   ('We will share the lessons learnt from the survey through a freely available publication.', ''),
                   (', or you would like to share feedback on the survey with us after you have taken it,', ',')]:
        b = re.sub(r'\s+'.join(map(re.escape, a_.split())), b_, b)  # the call to take the survey (owner: the survey is closed)
    body = f'''
<div class="reader wrap">
<article class="entry-page">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="publications.html">Publications</a> / Survey</nav>
  <h1>{e(d["title"])}</h1>
  <div class="closed"><p><b>The survey is closed.</b> Its results are in the <a href="report2020.html">2020 report</a>, the <a href="adoption.html">adoption atlas</a>, the <a href="ranking.html">ranking</a> and the <a href="effects.html">effects of the practices</a>.</p></div>
  <div class="read">{b}</div>
</article>
</div>'''
    sv_title = '2020 ML Engineering Practices Survey (Closed) · SE4ML'
    sv_desc = 'Archive of the closed SE4ML global survey on engineering best practices for machine learning, with links to the 2020 report, adoption atlas, and effects.'
    sv_ld = graph_head([
        ORG,
        {
            '@type': 'WebPage',
            'name': sv_title,
            'description': sv_desc,
            'url': f'{SITE_URL}/survey.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Publications', f'{SITE_URL}/publications.html'),
            ('Survey', f'{SITE_URL}/survey.html'),
        ]),
    ])
    page('survey.html', sv_title, sv_desc, body, 'publications.html', head=sv_ld)


# ---------- adoption atlas (lab element X01, now a page) ----------
def adoption_page():
    data = [{k: p[k] for k in ('n', 'slug', 'title', 'cat', 'difficulty', 'adoption')} for p in practices]
    fig = (ROOT / 'content' / 'atlas-body.html').read_text().replace('../../practice/', 'practice/')
    with_data = sum(1 for p in practices if p.get('adoption'))
    body = f'''
<section class="page-h wrap">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / Adoption</nav>
  <h1>Adoption atlas</h1>
  <p class="sub">The adoption of {with_data} of the {len(practices)} practices, side by side: how far each practice is adopted, and how much that depends on the team.</p>
  <p class="sub see">The difficulty of each practice is ranked by its adoption: see <a href="ranking.html">Ranking the practices by adoption</a>.</p>
</section>
<div class="wrap atlas-page">{fig}</div>'''
    ad_title = 'ML Engineering Practices Adoption Atlas · SE4ML'
    ad_desc = 'Adoption of the ML engineering practices, compared across team size, experience, data type and organisation type.'
    ad_ld = graph_head([
        ORG,
        {
            '@type': 'WebPage',
            'name': ad_title,
            'description': ad_desc,
            'url': f'{SITE_URL}/adoption.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('Adoption atlas', f'{SITE_URL}/adoption.html'),
        ]),
    ])
    head = '<link rel="stylesheet" href="assets/atlas.css">\n' + ad_ld
    tail = f'<script>window.SEML_ADOPTION = {json.dumps(data, ensure_ascii=False)};</script>\n<script src="assets/atlas.js" defer></script>\n'
    page('adoption.html', ad_title, ad_desc, body, 'practices.html', 'atlas-pg', head, tail)


# The objective of each course, written from the course's own description and the order of its parts (owner review: TO VERIFY wording).
COURSE_AIM = {
    'frontier-systems': [
        'This course offers a complete treatment of the engineering of frontier-scale machine learning systems, with particular attention to large language models. It examines the full life cycle of such systems, from the hardware on which they are trained to the methods by which they are evaluated and governed.',
        'Its aim is to equip researchers and practitioners with the systems knowledge required to design, train and operate frontier models, and to reason about the trade-offs between performance, reliability and cost that arise at this scale.',
    ],
}

# A few words per part, written from the part's own lecture titles. Not shown for now (owner, 2026-12-21).
PART_AIM = {
    'frontier-systems': [
        'How to reason about the machine: performance bounds, accelerators and interconnects, the software stack, and how delivered performance is measured.',
        'How raw text becomes training data: acquisition and filtering, deduplication and decontamination, the allocation of the token budget, and loading at scale.',
        'The design of the model itself: the decoder block, attention and its alternatives, sparse experts and optimisers, and low-precision training.',
        'How training is spread across thousands of accelerators: data, tensor, sequence, pipeline and expert parallelism, and how they are composed.',
        'Keeping long training runs alive: failure rates and causes, checkpointing, detection and recovery, and silent data corruption.',
        'What happens after pretraining: context extension, preference optimisation, reinforcement learning with verifiable rewards and agents, and the systems that run it.',
        'Serving models at scale: the serving engine, the KV cache, distributed serving, faster decoding, quantisation, and running a fleet.',
        'Knowing what a model does and what it costs: the statistics of evaluation, benchmarks, production monitoring, safeguards, and the accounting of a deployment.',
    ],
}


def part_aim(c, k):
    aims = PART_AIM.get(c['slug'], [])
    return f'<p class="cp-aim">{e(aims[k])}</p>' if k < len(aims) else ''


def courses_page():
    blocks = ''
    for c in COURSES:
        n = sum(len(p['lectures']) for p in c['parts'])
        parts = ''.join(f'''<section class="cpart" aria-labelledby="cp-{k}"><h3 id="cp-{k}">{e(pt["name"])}</h3><ol>{''.join(f'<li><a href="{e(l["url"])}" rel="noopener"><span class="n">{e(l["n"])}</span><span class="t">{e(l["title"])}</span></a></li>' for l in pt["lectures"])}</ol></section>''' for k, pt in enumerate(c['parts']))
        pf = ROOT / 'content' / f'paths-{c["slug"]}.html'  # diagram and reading lists, written by mainpage.py of the course (not part of this repository)
        grid = f'<div class="course-parts">{parts}</div>'
        body_list = pf.read_text().replace('<!--ALL-->', grid) if pf.exists() else grid
        blocks += f'''<section class="course" aria-labelledby="c-{c["slug"]}">
  <div class="course-h"><p class="meta">Course · {len(c["parts"])} parts · {n} lectures</p><h2 id="c-{c["slug"]}">{e(c["title"])}</h2>{"".join(f'<p class="lede">{e(t)}</p>' for t in COURSE_AIM.get(c["slug"], [c["lede"]]))}
  <a class="more" href="{e(c["url"])}" rel="noopener">Start the course <span aria-hidden="true">→</span></a></div>
  {body_list}
</section>'''
    body = f'''
<section class="page-h wrap courses-h">
  <h1>Courses</h1>
</section>
<div class="wrap">{blocks}</div>'''
    c_title = 'Machine Learning Engineering Courses · SE4ML'
    c_desc = 'Open courses on frontier machine learning systems engineering from LIACS, Leiden—covering hardware, data, architectures, parallelism, serving, and evaluation.'
    c_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': c_title,
            'description': c_desc,
            'url': f'{SITE_URL}/courses.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Courses', f'{SITE_URL}/courses.html')]),
    ])
    page('courses.html', c_title, c_desc, body, 'courses.html', head=c_ld)


# ---------- publications, team, 404 ----------
def others():
    pubs = ''.join(f'<li><a href="{e(u)}" rel="noopener">{e(t)}</a></li>' for u, t in links(S['publications_raw']))
    pub_title = 'Publications on Software Engineering for ML · SE4ML'
    pub_desc = 'Peer-reviewed research papers, survey reports, and literature studies from the SE4ML project at LIACS, Leiden University.'
    pub_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': pub_title,
            'description': pub_desc,
            'url': f'{SITE_URL}/publications.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Publications', f'{SITE_URL}/publications.html')]),
    ])
    page('publications.html', pub_title, pub_desc, f'''
<section class="page-h wrap"><h1>Publications</h1></section>
<div class="wrap list-page"><ol class="publist one">{pubs}</ol></div>''', 'publications.html', head=pub_ld)
    homepage = {'Alex Serban': 'https://xserban.github.io/'}  # owner, 2026-12-21: his own site replaces the old cs.ru.nl page
    people = ''.join(f'<li><a href="{e(homepage.get(t, u))}" rel="noopener">{e(t)}</a></li>' for u, t in links(S['team_raw']))
    tm_title = 'SE4ML Team · LIACS, Leiden University'
    tm_desc = 'Researchers behind the Software Engineering for Machine Learning (SE4ML) project at LIACS, Leiden University.'
    tm_ld = graph_head([
        ORG,
        {
            '@type': 'AboutPage',
            'name': tm_title,
            'description': tm_desc,
            'url': f'{SITE_URL}/team.html',
            'publisher': {'@id': ORG['@id']},
            'inLanguage': 'en',
        },
        breadcrumbs([('Team', f'{SITE_URL}/team.html')]),
    ])
    page('team.html', tm_title, tm_desc, f'''
<section class="page-h wrap"><h1>Team</h1></section>
<div class="wrap list-page"><ul class="plain">{people}</ul></div>''', 'team.html', head=tm_ld)


# ---------- Phase 2 companion pages: checklist & MLOps/AI guide ----------
def checklist_page():
    today = datetime.date.today().isoformat()
    tiers = [
        ('basic', 'Foundation · Basic', 'The 12 most widely adopted practices from the SE4ML empirical survey—recommended starting point for any ML team.'),
        ('medium', 'Scaling · Medium', '18 practices adopted by teams operating multiple models and shared data or feature pipelines.'),
        ('advanced', 'Mature · Advanced', '16 high-rigor practices covering automation, bias testing, security, continuous integration, and governance.'),
        ('not ranked', 'Recent AI & MLOps Additions', '11 practices added from the 2022–2025 literature synthesis covering observability, layered guardrails, verification layers, fallback architectures, inference cost, and Responsible AI governance.'),
    ]
    toc = []
    sections = ''
    for key, label, desc in tiers:
        tid = slugify(key if key != 'not ranked' else 'recent')
        items = [p for p in practices if (p.get('difficulty') or 'not ranked').lower() == key]
        assert items, f'Empty checklist tier: {key}'
        toc.append((tid, f'{label.split("·")[-1].strip()} ({len(items)})'))
        rows = ''.join(
            f'<li class="chk-row" data-slug="{e(p["slug"])}">'
            f'<label class="chk-box"><input type="checkbox" data-slug="{e(p["slug"])}" aria-label="Mark {e(p["title"])} as done"></label>'
            f'<div class="chk-tx"><a class="chk-t" href="practice/{p["slug"]}.html">{e(p["title"])}</a>'
            f'<p class="chk-i">{e(_clean_text(p["intent"]))}</p></div>'
            f'<span class="chk-c">{e(p["cat"])}</span></li>'
            for p in items
        )
        sections += (
            f'<section class="chk-tier" id="{tid}" aria-labelledby="h-{tid}">'
            f'<h2 id="h-{tid}">{e(label)} <span>{len(items)}</span></h2>'
            f'<p class="chk-sub">{e(desc)}</p>'
            f'<ol class="chk-list">{rows}</ol></section>'
        )
    body = f'''
<div class="reader wrap">
<article class="entry-page" id="checklist">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / Readiness checklist</nav>
  <h1>ML Engineering Readiness Checklist</h1>
  <p class="sub">All {len(practices)} empirical SE4ML practices grouped by adoption tier. Progress saves locally in your browser.</p>
  <p class="sub see">Compare adoption across teams in the <a href="adoption.html">adoption atlas</a>, or read the <a href="mlops-ai-engineering.html">MLOps &amp; AI engineering guide</a>.</p>
  <div class="chk-bar" role="region" aria-label="Checklist actions">
    <span id="chk-count" class="chk-count" aria-live="polite">0 / {len(practices)} checked</span>
    <div class="chk-actions">
      <button type="button" id="chk-copy" class="chk-btn">Copy as Markdown</button>
      <button type="button" id="chk-print" class="chk-btn">Print / PDF</button>
      <button type="button" id="chk-clear" class="chk-btn" hidden>Reset</button>
    </div>
  </div>
  {sections}
</article>
</div>
{crail(toc)}'''
    c_url = f'{SITE_URL}/checklist.html'
    c_title = f'Machine Learning Engineering Checklist: {len(practices)} Practices · SE4ML'
    c_desc = f'Interactive, printable checklist of {len(practices)} empirical machine learning engineering practices grouped by adoption tier—Basic, Medium, Advanced, and AI/MLOps.'
    c_ld = graph_head([
        ORG,
        {
            '@type': 'CollectionPage',
            'name': c_title,
            'description': c_desc,
            'url': c_url,
            'dateModified': today,
            'isPartOf': {'@id': f'{SITE_URL}/#website'},
            'publisher': {'@id': ORG['@id']},
            'mainEntity': {
                '@type': 'ItemList',
                'numberOfItems': len(practices),
                'itemListElement': [
                    {'@type': 'ListItem', 'position': idx, 'name': p['title'], 'url': f'{SITE_URL}/practice/{p["slug"]}.html'}
                    for idx, p in enumerate(practices, 1)
                ],
            },
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('Readiness checklist', c_url),
        ]),
    ])
    page('checklist.html', c_title, c_desc, body, 'practices.html', 'entry-pg', head=c_ld)


def guide_links(slugs):
    out = []
    for slug in slugs:
        assert slug in BYSLUG, f'Unknown practice slug in mlops_guide_page: {slug}'
        q = BYSLUG[slug]
        out.append(f'<li><a href="practice/{q["slug"]}.html"><span class="c">{e(q["cat"])}</span><span class="t">{e(q["title"])}</span><span class="arr" aria-hidden="true">→</span></a></li>')
    return '<ul class="rel">' + ''.join(out) + '</ul>'


def mlops_guide_page():
    today = datetime.date.today().isoformat()
    toc = [
        ('foundation', 'Empirical foundation'),
        ('data-versioning', 'Data & versioning'),
        ('mlops-cicd', 'MLOps & CI/CD'),
        ('observability', 'Observability & feedback'),
        ('llm-systems', 'LLM systems & cost'),
        ('responsible-ai', 'Responsible AI & governance'),
        ('agentic-coding', 'Agentic coding'),
        ('faq', 'FAQ'),
    ]
    body = f'''
<div class="reader wrap">
<article class="entry-page">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / MLOps &amp; AI Engineering</nav>
  <h1>MLOps &amp; AI Engineering Best Practices</h1>
  <p class="facts">Updated {time_tag(today)} · Synthesis of {len(practices)} practices, 108 papers (2022–2025), and {len(patterns)} agentic patterns</p>
  <div class="intent key"><h2 class="lab">Overview</h2><p>How the SE4ML empirical catalogue of {len(practices)} practices connects to modern MLOps pipelines, LLM-based agentic systems, inference cost governance, and EU trustworthy AI requirements.</p></div>
  <div class="read">
    <h2 id="foundation">Empirical foundation (2020–2026)</h2>
    <p>SE4ML started with a catalogue of engineering best practices for machine learning validated through a global practitioner survey and published in the <em>Journal of Systems and Software</em>. The survey produced empirical <a href="adoption.html">adoption data</a>, a three-tier <a href="ranking.html">difficulty ranking</a> (12 Basic, 18 Medium, 16 Advanced), and groupings by observed <a href="effects.html">engineering effects</a> and <a href="eu.html">EU guidelines for trustworthy AI</a>.</p>
    <p>A follow-up study analyzed <strong>108 articles published between 2022 and 2025</strong> (<a href="writing/2025-five-y.html">trends and challenges</a>), expanding the catalogue to <strong>{len(practices)} practices</strong> by adding 11 practices focused on observability, layered guardrails, verification layers, fallback architectures, inference cost, and Responsible AI governance. In 2026, a companion <a href="patterns.html">pattern language of {len(patterns)} patterns</a> captured disciplined human-AI development workflows for agentic coding.</p>
    <p>If you want a practical starting point, open the <a href="checklist.html">ML Engineering Readiness Checklist</a> (printable and copyable as Markdown) or browse the full <a href="practices.html">catalogue of {len(practices)} practices</a>.</p>

    <h2 id="data-versioning">Data engineering and artifact versioning</h2>
    <p>Model reliability depends on data validation, controlled labelling, and reproducible pipelines that version data, configurations, features, and training scripts alongside code. Our <a href="writing/2025-five-y-p2.html">analysis of recent ML engineering practices</a> highlights persistent gaps in data engineering and pipeline reproducibility.</p>
    {guide_links(['01-sanity_check', '01-input-data-complete', '01-reusable_data_clean', '01-data-label', '02-data_version', '02-test_feature_extractor', '02-doc_features', '02-archive_old_feature'])}

    <h2 id="mlops-cicd">MLOps automation, CI/CD, and production deployment</h2>
    <p>Shipping ML reliably extends standard software engineering automation—static analysis, regression tests, and continuous integration—into model packaging, shadow evaluation, automatic rollbacks, and closed-loop retraining pipelines. See our systematic review of 23 articles in <a href="writing/2025-mlops.html">Insights into Recent MLOps practices</a>.</p>
    {guide_links(['03-cont-int', '03-regr_test', '03-use_static_analysis', '04-auto_model_packaging', '04-shadow_models_prod', '04-rollback_models_prod', '04-data-pipeline-feedback'])}

    <h2 id="observability">ML observability, drift, and feedback loops</h2>
    <p>Because ML systems degrade without throwing conventional exceptions, production operations require continuous monitoring, skew checks, versioned prediction logging, audit trails, and explicit user-feedback loops.</p>
    {guide_links(['04-observability', '04-monitor_models_prod', '04-dist_skew', '04-log_production', '04-user-feedback', '04-audit_trails'])}

    <h2 id="llm-systems">LLM systems, guardrails, and inference cost</h2>
    <p>Foundation models and <a href="writing/2025-agentic.html">LLM-based agentic systems</a> shift engineering effort toward separating deterministic code from probabilistic outputs, applying layered guardrails, verifying outputs independently, designing resilient fallbacks, and governing inference efficiency and cost. For systems-level depth across hardware, parallelism, serving, and evaluation, explore the <a href="courses.html">frontier ML systems course</a>.</p>
    {guide_links(['03-deterministic', '04-guardrails', '04-verification-layer', '04-fallback-architecture', '02-efficient-models', '06-inference-cost'])}

    <h2 id="responsible-ai">Responsible AI, quality attributes, and governance</h2>
    <p>Across the <a href="writing/2025-quality.html">synthesis of 24 academic papers on quality attributes</a>, fairness, safety, and explainability sit alongside traditional accuracy metrics. Governance practices formalize Responsible AI requirements early, establish organizational oversight, manage subgroup bias, produce explainability artifacts, and prepare systems for audits. See also the <a href="eu.html">EU Guidelines for Trustworthy AI mapping</a>.</p>
    {guide_links(['06-rai-requirements', '06-rai-governance', '06-risk', '06-responsible_ml_ai', '01-social_bias', '02-subgroup_bias', '02-explainability-artifacts', '06-audits'])}

    <h2 id="agentic-coding">Supervised agentic coding</h2>
    <p>When AI agents take on discovery, specification, implementation, and verification work, repository discipline matters as much as model quality. The <a href="patterns.html">Agentic Coding Pattern Language</a> documents {len(patterns)} patterns—from discovery and specification to verification-first execution, rollback, and cleanup—introduced in <a href="writing/2026-agentic-patterns.html">Towards a Pattern Language for Agentic Coding</a>.</p>

    <h2 id="faq">Frequently asked questions</h2>
    <h3>How were the SE4ML practices validated?</h3>
    <p>The initial catalogue was validated via a global practitioner survey measuring adoption across team size, experience, data type, and organization type, and extended with 11 practices drawn from a follow-up analysis of 108 peer-reviewed and arXiv articles published from 2022 to 2025. Results are available in the <a href="adoption.html">adoption atlas</a> and <a href="publications.html">publications list</a>.</p>
    <h3>Where should a small ML team start?</h3>
    <p>Start with the 12 most widely adopted practices in the <a href="checklist.html#basic">Foundation (Basic) tier of the readiness checklist</a>, then progress to Medium and Advanced practices as you share pipelines across teams or deploy higher-risk models.</p>
    <h3>Does the catalogue cover LLMs and agentic AI systems?</h3>
    <p>Yes. The 11 practices added from the 2022–2025 synthesis address deterministic/probabilistic separation, layered guardrails, independent verification layers, hierarchical fallbacks, observability, and inference cost governance, complemented by the <a href="writing/2025-agentic.html">LLM agentic systems review</a> and the <a href="patterns.html">{len(patterns)} agentic coding patterns</a>.</p>
    <h3>How does SE4ML map to the EU guidelines for trustworthy AI?</h3>
    <p>Our <a href="eu.html">EU Guidelines page</a> maps individual practices directly to requirements from the EU High-Level Expert Group on AI, alongside dedicated practices for risk assessments, Responsible AI requirements, organizational governance, and external audits.</p>
  </div>
</article>
</div>
{crail(toc)}'''
    g_url = f'{SITE_URL}/mlops-ai-engineering.html'
    g_title = 'MLOps & AI Engineering Best Practices: 2020–2026 Guide · SE4ML'
    g_desc = f'How {len(practices)} empirical ML engineering practices, a 108-paper 2022–2025 synthesis, and {len(patterns)} agentic coding patterns map to MLOps, LLM systems, and AI governance.'
    g_ld = graph_head([
        ORG,
        {
            '@type': 'TechArticle',
            'headline': 'MLOps & AI Engineering Best Practices',
            'description': g_desc,
            'url': g_url,
            'mainEntityOfPage': g_url,
            'datePublished': '2026-12-22',
            'dateModified': today,
            'author': ORG,
            'publisher': ORG,
            'articleSection': 'MLOps and AI Engineering',
            'inLanguage': 'en',
        },
        breadcrumbs([
            ('Engineering practices', f'{SITE_URL}/practices.html'),
            ('MLOps & AI Engineering', g_url),
        ]),
    ])
    page('mlops-ai-engineering.html', g_title, g_desc, body, 'practices.html', 'entry-pg', head=g_ld)
    page('404.html', 'Page not found · SE4ML', 'This page does not exist.', f'''
<div class="reader-grid wrap"><article class="entry-page nf">
  <nav class="crumbs" aria-label="Breadcrumb"><a href="practices.html">Engineering practices</a> / Unknown</nav>
  <h1>Page not found</h1>
  <p class="facts">{len(practices) + 1} / {len(practices)} · not ranked</p>
  <div class="intent"><h2 class="lab">Intent</h2><p>Check the address before you follow it.</p></div>
  <div class="read"><h2>Motivation</h2><p>This address does not lead to a page on this site. It may have moved when the site was rebuilt.</p>
  <h2>Applicability</h2><p>Start from the <a href="practices.html">engineering practices</a>, the <a href="patterns.html">agentic coding patterns</a> or the <a href="writing.html">articles</a>.</p></div>
</article></div>''', cls='entry-pg')
    old = ROOT / 'about.html'
    if old.exists():
        old.unlink()


def site_files():
    """sitemap.xml, robots.txt, and a redirect page at every old se-ml.github.io address."""
    today = __import__('datetime').date.today().isoformat()
    urls = ''.join(f'<url><loc>{SITE_URL}/{"" if p == "index.html" else p}</loc><lastmod>{today}</lastmod></url>' for p in sorted(BUILT) if p != '404.html')
    (ROOT / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    (ROOT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n' if PUBLISH else 'User-agent: *\nDisallow: /\n')
    old = {'members': 'team.html', 'members.html': 'team.html', 'blog': 'writing.html', 'practices': 'practices.html', 'agentic_patterns': 'patterns.html'}
    old.update({f'best_practices/{p["slug"]}': f'practice/{p["slug"]}.html' for p in practices})
    old.update({f'agentic_patterns/{p["slug"]}': f'pattern/{p["slug"]}.html' for p in patterns})
    old.update({f'blog/{p["slug"][:4]}/{p["slug"][5:]}': f'writing/{p["slug"]}.html' for p in posts})
    for k in ('effects', 'eu', 'ranking', 'survey', 'report2020', 'automl-report2020', 'publications'):
        old[k] = f'{k}.html'
    n = 0
    robots_meta = '' if PUBLISH else '<meta name="robots" content="noindex">'
    for a, b in old.items():
        # /effects is served from effects.html; this also catches /effects/ with the slash
        if a.endswith('.html'):  # an old file address, e.g. members.html
            out, r = ROOT / a, '../' * a.count('/')
        else:
            (ROOT / a).mkdir(parents=True, exist_ok=True)
            out, r = ROOT / a / 'index.html', '../' * (a.count('/') + 1)
        out.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved</title>{robots_meta}<link rel="canonical" href="{SITE_URL}/{b}"><meta http-equiv="refresh" content="0; url={r}{b}"></head><body><p>This page moved to <a href="{r}{b}">{b}</a>.</p></body></html>')
        n += 1
    write_llms_txt()
    print('redirects', n)


def write_llms_txt():
    lines = [
        '# SE4ML — Software Engineering for Machine Learning',
        '',
        '> Open catalogue of 57 engineering best practices for machine learning, a 9-pattern language for supervised agentic coding, research articles, survey reports, and courses from LIACS, Leiden University.',
        '',
        '## Key Pages',
        f'- [Home]({SITE_URL}/): Overview of the SE4ML project at LIACS, Leiden University.',
        f'- [Engineering Best Practices]({SITE_URL}/practices.html): Catalogue of {len(practices)} ML engineering practices across six categories.',
        f'- [ML Engineering Readiness Checklist]({SITE_URL}/checklist.html): Interactive, printable checklist of all {len(practices)} practices grouped by adoption tier (Basic, Medium, Advanced, Recent AI/MLOps).',
        f'- [MLOps & AI Engineering Best Practices Guide]({SITE_URL}/mlops-ai-engineering.html): Synthesis bridging the {len(practices)} practices, 108 papers (2022–2025), and {len(patterns)} agentic coding patterns.',
        f'- [Agentic Coding Patterns]({SITE_URL}/patterns.html): Pattern language of {len(patterns)} patterns for human-AI software development.',
        f'- [Articles]({SITE_URL}/writing.html): Research articles, literature studies, and survey reports.',
        f'- [Courses]({SITE_URL}/courses.html): Open courses on frontier ML systems engineering.',
        f'- [Publications]({SITE_URL}/publications.html): Research papers and reports.',
        f'- [Team]({SITE_URL}/team.html): Researchers behind SE4ML.',
        '',
        f'## Engineering Best Practices ({len(practices)})',
    ]
    for c, items in by_cat.items():
        lines.append(f'### {c}')
        for p in items:
            lines.append(f'- [{p["title"]}]({SITE_URL}/practice/{p["slug"]}.html): {_clean_text(p["intent"])}')
        lines.append('')
    lines.append(f'## Agentic Coding Patterns ({len(patterns)})')
    for p in patterns:
        lines.append(f'- [{p["title"]}]({SITE_URL}/pattern/{p["slug"]}.html): {_clean_text(p["intent"])}')
    lines.append('')
    lines.append(f'## Research Articles ({len(posts)})')
    for p in posts:
        iso = iso_date(p['date']) or p['date']
        lines.append(f'- [{p["title"]}]({SITE_URL}/writing/{p["slug"]}.html) ({iso}): {_clean_text(p["summary"])}')
    lines.extend([
        '',
        '## Reports and Data',
        f'- [Adoption Atlas]({SITE_URL}/adoption.html): Empirical adoption rates across team size, experience, data type, and organisation type.',
        f'- [Ranking]({SITE_URL}/ranking.html): Practices grouped by adoption difficulty (basic, medium, advanced).',
        f'- [Effects]({SITE_URL}/effects.html): Empirical effects predicted by sets of practices.',
        f'- [EU Guidelines for Trustworthy AI]({SITE_URL}/eu.html): Practices mapped to EU trustworthy AI requirements.',
        f'- [2020 State of Engineering Practices Report]({SITE_URL}/report2020.html): Global ML engineering survey report.',
        f'- [2020 State of AutoML Adoption Report]({SITE_URL}/automl-report2020.html): Global AutoML adoption survey report.',
        f'- [2020 Survey (Closed)]({SITE_URL}/survey.html): Archive of the closed survey.',
        '',
    ])
    (ROOT / 'llms.txt').write_text('\n'.join(lines))


home(); practices_index(); practice_pages(); patterns_index(); pattern_pages(); writing_index(); article_pages(); adoption_page(); courses_page(); effects_page(); eu_page(); ranking_page(); report_page('report2020'); report_page('automl-report2020'); survey_page(); others(); checklist_page(); mlops_guide_page(); site_files()
print('built', len(BUILT) + 1, 'pages')
