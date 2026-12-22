"""Copy the outline of Folia courses into content/courses.json, by reference: titles, parts and links only.
The lectures stay on xserban.github.io/folia; SE-ML only lists them and links out.
Run: python3 tools/fetch_courses.py   (stdlib only)
"""
import html, json, re, urllib.request
from pathlib import Path

FOLIA = 'https://xserban.github.io/folia/'
COURSES = ['frontier-systems']  # add a Folia series slug here to list it on SE-ML
OUT = Path(__file__).resolve().parent.parent / 'content' / 'courses.json'


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'lab-fetch'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


out = []
for slug in COURSES:
    base = FOLIA + slug + '/'
    s = get(base)
    title = text(re.search(r'<h1[^>]*>([\s\S]*?)</h1>', s).group(1))
    lede = text((re.search(r'<p class="lede">([\s\S]*?)</p>', s) or re.search(r'<section class="intro">[\s\S]*?<p>([\s\S]*?)</p>', s)).group(1))
    parts = []
    for m in re.finditer(r'<div class="group"><h2>([\s\S]*?)</h2></div>\s*<ol class="toc">([\s\S]*?)</ol>', s):
        rows = [{'n': text(n), 'title': text(t), 'url': base + h, 'status': text(pg)}
                for h, n, t, pg in re.findall(r'<a class="row" href="([^"]+)"><span class="n">(.*?)</span><span class="t">(.*?)</span><span class="pg">(.*?)</span></a>', m.group(2))]
        parts.append({'name': text(m.group(1)), 'lectures': rows})
    out.append({'slug': slug, 'url': base, 'title': title, 'lede': lede, 'parts': parts})
    print(slug, title, len(parts), 'parts', sum(len(p['lectures']) for p in parts), 'lectures')

OUT.write_text(json.dumps({'source': FOLIA, 'courses': out}, ensure_ascii=False, indent=1))
