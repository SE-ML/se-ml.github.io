"""Copy the six smaller pages of se-ml.github.io (effects, EU guidelines, ranking, the two 2020 reports, survey)
into content/pages.json: title, cleaned body, and for effects/EU the lists of practices per group.
Run: python3 tools/fetch_pages.py   (stdlib only; uses the helpers of fetch.py)
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch import get, clean, text, BASE

OUT = Path(__file__).resolve().parent.parent / 'content' / 'pages.json'
PAGES = ['effects', 'eu', 'ranking', 'report2020', 'automl-report2020', 'survey']


def area(page):
    """Title (h1.post-title), the figure caption above the article, and the article itself."""
    title = text(re.search(r'<h1 class="post-title">([\s\S]*?)</h1>', page).group(1))
    fig = re.search(r'<div class="image-container">([\s\S]*?)</div>', page)
    i = page.find('<article class="post-content">')
    j = page.find('</article>', i)
    frag = re.sub(r'<img[^>]*img\.shields\.io[^>]*>', '', page[i:j])  # effect / EU badges
    return title, fig.group(1) if fig else '', frag


out = {}
for slug in PAGES:
    raw = get('/' + slug)
    title, fig, frag = area(raw)
    iframe = re.search(r'<iframe[^>]*src="([^"]+)"', frag)
    body = clean(frag)
    figure = {'src': BASE + re.search(r'src="([^"]+)"', fig).group(1), 'caption': clean(fig)} if 'src=' in fig else None
    body = re.sub(r'(<li>\s*</li>\s*)+$', '', body).strip()
    groups = []
    for g in re.finditer(r'<h[2-4]>([\s\S]*?)</h[2-4]>\s*<ul>([\s\S]*?)</ul>', body):
        slugs = re.findall(r'href="' + re.escape(BASE) + r'/best_practices/([^/"]+)/?"', g.group(2))
        if slugs:
            groups.append({'name': text(g.group(1)), 'practices': slugs})
    imgs = re.findall(r'<img src="([^"]+)"', body) + re.findall(r'<img[^>]*src="([^"]+)"', raw[raw.find('post-header'):raw.find('<article')])
    out[slug] = {'url': BASE + '/' + slug, 'title': title, 'body': body, 'groups': groups,
                 'embed': iframe.group(1) if iframe else None, 'figure': figure, 'images': imgs}
    print(slug, '|', title, '|', len(groups), 'groups |', len(imgs), 'images |', 'embed' if iframe else '')
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
