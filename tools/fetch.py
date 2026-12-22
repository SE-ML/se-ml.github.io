"""Copy the live se-ml.github.io content into content/site.json (text and structure only).

Run: python3 tools/fetch.py   (from lab/se-ml/v5-clean). Stdlib only.
Keeps a small whitelist of tags; drops scripts, styles, plots, comments and the old page chrome.
"""
import html, json, re, sys, urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE = 'https://se-ml.github.io'
OUT = Path(__file__).resolve().parent.parent / 'content' / 'site.json'
KEEP = {'p', 'h2', 'h3', 'h4', 'ul', 'ol', 'li', 'table', 'thead', 'tbody', 'tr', 'th', 'td',
        'em', 'strong', 'b', 'i', 'code', 'pre', 'a', 'blockquote', 'br', 'sup', 'sub', 'img', 'figure', 'figcaption'}
DROP = {'script', 'style', 'svg', 'button', 'form', 'noscript', 'iframe'}


def get(path):
    req = urllib.request.Request(BASE + path, headers={'User-Agent': 'lab-fetch'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


class Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in DROP:
            self.skip += 1
            return
        if self.skip or tag not in KEEP:
            return
        a = dict(attrs)
        keep = ''
        if tag == 'a' and a.get('href'):
            h = a['href']
            if h.startswith('/'):
                h = BASE + h
            keep = f' href="{html.escape(h)}"'
        if tag == 'img':
            src = a.get('src', '')
            if src.startswith('/'):
                src = BASE + src
            keep = f' src="{html.escape(src)}" alt="{html.escape(a.get("alt", ""))}"'
        self.out.append(f'<{tag}{keep}>')

    def handle_endtag(self, tag):
        if tag in DROP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in KEEP or tag in ('br', 'img'):
            return
        self.out.append(f'</{tag}>')

    def handle_data(self, d):
        if not self.skip:
            self.out.append(html.escape(d, quote=False))


def clean(fragment):
    c = Clean()
    c.feed(fragment)
    s = ''.join(c.out)
    s = re.sub(r'[ \t\r\f\v]+', ' ', s)
    s = re.sub(r'\s*\n\s*', '\n', s)
    s = re.sub(r'<(p|li|h[2-4]|td|th)>\s*</\1>', '', s)
    return s.strip()


def body_of(page):
    """Content between the post header and the comments block, minus the centred prev/next bar."""
    start = page.find('</header>', page.find('class="post-header"'))
    end = page.find('id="disqus_thread"')
    frag = page[start + 9: end if end > 0 else None]
    frag = re.sub(r'<div style="text-align:center;">[\s\S]*?</div>', '', frag)
    frag = re.sub(r'<div class="plots-container">[\s\S]*?(?=<h3)', '', frag)
    return clean(frag)


def sections(body):
    """The card fields are the h3 blocks before the first h2; everything from the first h2 on is 'Long form'."""
    cut = body.find('<h2>')
    head, rest = (body[:cut], body[cut:]) if cut >= 0 else (body, '')
    parts = re.split(r'<h3>(.*?)</h3>', head)
    out = {}
    for i in range(1, len(parts), 2):
        out[re.sub('<[^>]+>', '', parts[i]).strip()] = parts[i + 1].strip()
    if rest.strip():
        out['Long form'] = rest.strip()
    return out


def post_meta(page):
    m = re.search(r'class="post-meta">([\s\S]*?)</p>', page)
    return re.sub(r'\s+', ' ', text(m.group(1))) if m else ''


def plots(page):
    """The survey adoption charts (plotly stacked bars): title, groups, and % per answer."""
    out = []
    for m in re.finditer(r'Plotly\.newPlot\(\s*"[^"]+",\s*(\[.*?\]),\s*(\{.*?\})\s*(?:,\s*\{.*?\})?\s*\)', page, re.S):
        try:
            tr, lay = json.loads(m.group(1)), json.loads(m.group(2))
        except ValueError:
            continue
        title = lay.get('title')
        title = title.get('text') if isinstance(title, dict) else title
        groups = [re.sub(r'\s+', ' ', re.sub(r'<br>', ' ', g)).strip() for g in tr[0]['x']]
        out.append({'title': title or '', 'groups': groups,
                    'series': [{'name': t['name'], 'values': [None if v is None else round(v, 2) for v in t['y']]} for t in tr]})
    return out


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def main():
    site = {'fetched': __import__('datetime').date.today().isoformat(), 'source': BASE}

    # Practices: catalogue table gives index, title, category, difficulty
    cat = get('/practices/')
    rows = re.findall(r'<tr>\s*<td[^>]*>(\d+)</td>\s*<td[^>]*><a href="([^"]+)">(.*?)</a></td>\s*<td[^>]*>\s*(.*?)</td>\s*<td[^>]*>([\s\S]*?)</td>', cat)
    practices = []
    for idx, href, title, category, diff in rows:
        m = re.search(r'ranked as ([a-z ]+?)\.', diff)
        practices.append({'n': int(idx), 'slug': href.strip('/').split('/')[-1], 'url': BASE + href,
                          'title': text(title), 'cat': text(category),
                          'difficulty': m.group(1) if m else 'not ranked'})
    print(len(practices), 'practices', file=sys.stderr)
    for p in practices:
        page = get(p['url'][len(BASE):])
        s = sections(body_of(page))
        p['sections'] = {k: v for k, v in s.items() if k != 'Adoption'}
        p['intent'] = text(s.get('Intent', ''))
        p['has_adoption_chart'] = 'plotly-graph-div' in page
        p['meta'] = post_meta(page)
        p['adoption'] = plots(page)
    site['practices'] = practices

    # Practices page: verbatim intro, diagram, one quote per category
    i0 = cat.find('</h1>', cat.find('Engineering best practices for Machine Learning')) + 5
    intro = cat[i0: cat.find('<ul class="nav nav-tabs"')]
    img = re.search(r'<img src="([^"]+)"', intro)
    site['practices_diagram'] = BASE + img.group(1) if img else ''
    site['practices_intro'] = clean(re.sub(r'<div class="large-image">[\s\S]*?</div>', '', intro))
    site['cat_quotes'] = {}
    for m in re.finditer(r'<h3 class="black bold" id="([a-z]+)">\s*(\w+)\s*</h3>([\s\S]*?)<ul>', cat):
        q = re.match(r'\s*["\u201c](.*?)["\u201d]\s*--\s*(?:<a href="([^"]+)">)?\s*([^<]*)', m.group(3), re.S)
        if q:
            site['cat_quotes'][m.group(2)] = {'quote': text(q.group(1)), 'by': text(q.group(3)), 'url': q.group(2) or ''}

    # Agentic patterns
    idx = get('/agentic_patterns/')
    hrefs = list(dict.fromkeys(re.findall(r'href="(/agentic_patterns/\d\d-[^"]+)"', idx)))
    focus = dict(re.findall(r'<td[^>]*>\s*\d+\s*</td>\s*<td[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', idx) and [])
    table = re.findall(r'<tr>\s*<td[^>]*>\s*(\d+)\s*</td>\s*<td[^>]*>([\s\S]*?)</td>\s*<td[^>]*>([\s\S]*?)</td>', idx)
    focus = {int(n): text(f) for n, _, f in table}
    patterns = []
    for i, h in enumerate(hrefs, 1):
        page = get(h)
        title = text(re.search(r'<h1[^>]*>([\s\S]*?)</h1>', page).group(1))
        s = sections(body_of(page))
        patterns.append({'n': i, 'slug': h.strip('/').split('/')[-1], 'url': BASE + h, 'title': title, 'meta': post_meta(page),
                         'focus': focus.get(i, ''), 'intent': text(s.get('Intent', '')), 'sections': s})
    intro = re.search(r'<h1[^>]*>[\s\S]*?</h1>([\s\S]*?)(?:List View|<h2)', idx)
    site['patterns_intro'] = clean(intro.group(1)) if intro else ''
    site['patterns'] = patterns
    print(len(patterns), 'patterns', file=sys.stderr)

    # Posts
    blog = get('/blog/')
    posts = []
    for href in dict.fromkeys(re.findall(r'href="(/blog/\d{4}/[^"]+)"', blog)):
        page = get(href)
        title = text(re.search(r'<h1[^>]*>([\s\S]*?)</h1>', page).group(1))
        meta = text((re.search(r'class="post-meta">([\s\S]*?)</p>', page) or [None, ''])[1] if re.search(r'class="post-meta">([\s\S]*?)</p>', page) else '')
        art = re.search(r'<article class="post-content">([\s\S]*?)</article>', page)
        posts.append({'slug': href.strip('/').replace('blog/', '').replace('/', '-'), 'url': BASE + href,
                      'title': title, 'meta': meta, 'body': clean(art.group(1)) if art else ''})
    # dates and summaries from the blog index, in its order
    items = re.findall(r'href="(/blog/\d{4}/[^"]+)"[\s\S]*?</a>([\s\S]*?)(?=href="/blog/\d{4}/|$)', blog)
    for p in posts:
        chunk = blog[blog.find(p['url'][len(BASE):]):]
        nxt = re.search(r'href="/blog/\d{4}/', chunk[10:])
        chunk = text(chunk[: (nxt.start() + 10) if nxt else 4000])
        d = re.search(r'([A-Z][a-z]+ \d{1,2}, \d{4})', chunk)
        p['date'] = d.group(1) if d else ''
        after = chunk[d.end():].strip() if d else ''
        p['summary'] = after.split('\n')[0].strip()
    site['posts'] = posts
    print(len(posts), 'posts', file=sys.stderr)

    # Publications and team (titles and names only)
    pubs = get('/publications')
    site['publications'] = [{'title': text(t), 'url': (u if u.startswith('http') else BASE + u)}
                            for u, t in re.findall(r'<a href="([^"]+)"[^>]*>\s*<[^>]*class="[^"]*title[^"]*"[^>]*>([\s\S]*?)<', pubs)]
    site['publications_raw'] = clean(pubs[pubs.find('Our publications'): pubs.find('<footer')])
    mem = get('/members')
    site['team_raw'] = clean(mem[mem.find('More information'): mem.find('<footer')])
    home = get('/')
    site['home_raw'] = clean(home[home.find('<div class="page-content">'): home.find('<footer')])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(site, ensure_ascii=False, indent=1))
    print('wrote', OUT, file=sys.stderr)


if __name__ == '__main__':
    main()
