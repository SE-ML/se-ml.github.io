// Adoption atlas (from lab element X01). Data: window.SEML_ADOPTION, written into adoption.html by tools/build.py.
// SE-ML v5 elements: shared helpers (data, tooltip, roving focus). No libraries.
window.EL = (() => {
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const text = html => { const d = document.createElement('div'); d.innerHTML = html; return d.textContent.replace(/\s+/g, ' ').trim(); };
  const f1 = v => v == null ? 'no data' : (Math.round(v * 10) / 10).toFixed(1);
  const load = async () => ({ practices: window.SEML_ADOPTION });
  const CATS = ['Data', 'Training', 'Coding', 'Deployment', 'Team', 'Governance'];
  const DIFF = ['basic', 'medium', 'advanced', 'not ranked'];
  const DIMS = [
    { key: 'Adoption by team size', label: 'Team size', ordinal: true },
    { key: 'Adoption by team experience', label: 'Team experience', ordinal: true },
    { key: 'Adoption by data type', label: 'Data type', ordinal: false },
    { key: 'Adoption by org. type', label: 'Organisation type', ordinal: false },
  ];
  const LEVELS = ['Not at all', 'Partially', 'Mostly', 'Completely'];
  const chart = (p, key) => (p.adoption || []).find(c => c.title === key);
  const val = (c, name, gi) => { const s = c.series.find(s => s.name === name); return s ? s.values[gi] : null; };
  // Mostly + Completely for one group; null when either part is missing
  const mc = (c, gi) => { const a = val(c, 'Mostly', gi), b = val(c, 'Completely', gi); return a == null || b == null ? null : a + b; };
  const practiceHref = p => `practice/${p.slug}.html`;

  // one floating tooltip for the page
  const tip = document.createElement('div');
  tip.className = 'tip'; tip.setAttribute('aria-hidden', 'true');
  document.addEventListener('DOMContentLoaded', () => document.body.appendChild(tip));
  const showTip = (html, x, y) => {
    tip.innerHTML = html; tip.classList.add('on');
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let left = x + 14, top = y + 14;
    if (left + w > innerWidth - 8) left = Math.max(8, x - w - 14);
    if (top + h > innerHeight - 8) top = Math.max(8, y - h - 14);
    tip.style.left = left + 'px'; tip.style.top = top + 'px';
  };
  const hideTip = () => tip.classList.remove('on');
  const tipAt = (el, html) => { const r = el.getBoundingClientRect(); showTip(html, r.left + r.width / 2, r.top + r.height / 2); };
  addEventListener('scroll', hideTip, { passive: true });
  addEventListener('keydown', e => { if (e.key === 'Escape') hideTip(); });

  // roving tabindex: one tab stop, arrow keys move between items
  const rove = (container, sel) => {
    const items = () => [...container.querySelectorAll(sel)];
    items().forEach((el, i) => el.setAttribute('tabindex', i === 0 ? '0' : '-1'));
    container.addEventListener('keydown', e => {
      const all = items(), i = all.indexOf(document.activeElement);
      if (i < 0) return;
      const step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
      let j = null;
      if (step) j = Math.min(all.length - 1, Math.max(0, i + step));
      if (e.key === 'Home') j = 0;
      if (e.key === 'End') j = all.length - 1;
      if (j == null) return;
      e.preventDefault();
      all[i].setAttribute('tabindex', '-1'); all[j].setAttribute('tabindex', '0'); all[j].focus();
    });
  };

  // segmented buttons: [{value,label}], calls onChange(value)
  const seg = (el, label, options, current, onChange) => {
    el.innerHTML = `<span>${esc(label)}</span>` + options.map(o => `<button type="button" data-v="${esc(o.value)}" aria-pressed="${o.value === current}">${esc(o.label)}</button>`).join('');
    el.setAttribute('role', 'group'); el.setAttribute('aria-label', label);
    el.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      el.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      onChange(b.dataset.v);
    });
  };


  return { esc, text, f1, load, CATS, DIFF, DIMS, LEVELS, chart, val, mc, practiceHref, showTip, hideTip, tipAt, rove, seg };
})();

(async () => {
  const { esc, f1, load, CATS, DIFF, DIMS, LEVELS, chart, val, mc, practiceHref, showTip, hideTip, tipAt, rove, seg } = EL;
  const data = await load();
  const P = data.practices;
  const st = { dim: DIMS[0].key, sort: 'catalogue' };
  // a practice page links here as adoption.html#p-N: mark that row and open its detail
  const here = +(location.hash.match(/^#p-(\d+)$/) || [])[1] || 0;
  const atlas = document.getElementById('atlas');
  const shade = (i, n) => `color-mix(in oklab, var(--accent) ${Math.round(12 + 88 * i / Math.max(1, n - 1))}%, var(--ground))`;
  const pct = v => (v).toFixed(2) + '%';

  // axis
  document.getElementById('axis').innerHTML = [0, 20, 40, 60, 80, 100].map(v =>
    `<line x1="${v}%" x2="${v}%" y1="18" y2="26" stroke="currentColor" stroke-width="1" style="color:var(--ink)"/><text x="${v}%" y="12" text-anchor="${v === 0 ? 'start' : v === 100 ? 'end' : 'middle'}">${v}${v === 100 ? '%' : ''}</text>`).join('');

  const rowsFor = p => {
    const c = chart(p, st.dim); if (!c) return null;
    const pts = c.groups.map((g, i) => ({ g, i, v: mc(c, i) })).filter(d => d.v != null);
    const vs = pts.map(d => d.v);
    return { c, pts, min: Math.min(...vs), max: Math.max(...vs) };
  };

  const stripSVG = (p, r) => {
    const n = r.c.groups.length, ord = DIMS.find(d => d.key === st.dim).ordinal;
    const grid = [20, 40, 60, 80].map(v => `<line class="grid-l" x1="${v}%" x2="${v}%" y1="0" y2="22"/>`).join('');
    const line = `<line class="rng" x1="${pct(r.min)}" x2="${pct(r.max)}" y1="11" y2="11"/>`;
    const dots = r.pts.map(d => `<circle class="gdot" cx="${pct(d.v)}" cy="11" r="4.5" fill="${ord ? shade(d.i, n) : 'var(--ground)'}" data-g="${esc(d.g)}" data-v="${d.v}" data-m="${val(r.c, 'Mostly', d.i)}" data-c="${val(r.c, 'Completely', d.i)}"/>`).join('');
    return `<svg aria-hidden="true">${grid}${line}${dots}</svg>`;
  };

  const ariaFor = (p, r) => `${p.title}. Mostly or Completely: ` + r.pts.map(d => `${d.g} ${f1(d.v)}%`).join(', ') + `. Range ${f1(r.min)} to ${f1(r.max)}%.`;

  const detailHTML = p => `<div class="detail"><ul class="legend">${LEVELS.map((L, k) => `<li><span class="sw" style="background:var(--lv${k})"></span>${L}</li>`).join('')}<li><span class="sw" style="background:var(--surface)"></span>Missing value</li></ul>` + DIMS.map(D => {
    const c = chart(p, D.key);
    return `<div class="sm"><h3>${esc(D.label)}</h3>` + c.groups.map((g, i) => {
      const segs = LEVELS.map((L, k) => { const v = val(c, L, i); return v == null ? '' : `<i style="width:${v}%;background:var(--lv${k})" data-tip="${esc(g)} · ${L}: ${f1(v)}%"></i>`; }).join('');
      const missing = LEVELS.filter(L => val(c, L, i) == null);
      const lbl = `${g}: ` + LEVELS.map(L => `${L} ${f1(val(c, L, i))}${val(c, L, i) == null ? '' : '%'}`).join(', ');
      return `<div class="sm-row"><span>${esc(g)}</span><div class="sbar" role="img" aria-label="${esc(lbl)}">${segs}</div></div>` + (missing.length ? `<div class="sm-row"><span></span><span>Missing: ${missing.join(', ')}</span></div>` : '');
    }).join('') + `</div>`;
  }).join('') + `</div>`;

  const rowHTML = p => {
    const r = rowsFor(p);
    const strip = r
      ? `<button type="button" class="strip" aria-expanded="false" aria-label="${esc(ariaFor(p, r))}" data-n="${p.n}">${stripSVG(p, r)}</button>`
      : `<span class="strip"><span class="nodata">No survey data on the live site</span></span>`;
    return `<li class="ar${p.n === here ? ' is-here' : ''}" id="p-${p.n}" data-n="${p.n}"><span class="n">${String(p.n).padStart(2, '0')}</span><a class="t" href="${practiceHref(p)}">${esc(p.title)}</a>${strip}</li>`;
  };

  const groupsFor = () => {
    const withR = P.map(p => ({ p, r: rowsFor(p) }));
    if (st.sort === 'category') return CATS.map(c => ({ h: c, items: withR.filter(x => x.p.cat === c) }));
    if (st.sort === 'difficulty') return DIFF.map(d => ({ h: d[0].toUpperCase() + d.slice(1), items: withR.filter(x => x.p.difficulty === d) }));
    if (st.sort === 'range') return [{ items: [...withR].sort((a, b) => (b.r ? b.r.max - b.r.min : -1) - (a.r ? a.r.max - a.r.min : -1) || a.p.n - b.p.n) }];
    return [{ items: withR }];
  };

  const render = () => {
    const D = DIMS.find(d => d.key === st.dim);
    const c0 = chart(P[0], st.dim);
    document.getElementById('legend').innerHTML =
      (D.ordinal ? c0.groups.map((g, i) => `<li><span class="sw dot" style="background:${shade(i, c0.groups.length)}"></span>${esc(g)}</li>`).join('')
                 : `<li><span class="sw dot" style="background:var(--ground);border-color:var(--ink)"></span>One dot per group (${c0.groups.map(esc).join(', ')}); hover or focus for the group</li>`) +
      `<li><svg width="22" height="12" aria-hidden="true"><line x1="1" x2="21" y1="6" y2="6" stroke="var(--accent)" stroke-width="2"/></svg>Lowest to highest group</li>`;
    atlas.innerHTML = groupsFor().map(G => {
      const withData = G.items.filter(x => x.r).length;
      return (G.h ? `<h2 class="grp-h2">${esc(G.h)}<span>${G.items.length} practices, ${withData} with survey data</span></h2>` : '') +
        `<ul class="atlas">${G.items.map(x => rowHTML(x.p)).join('')}</ul>`;
    }).join('');
    rove(atlas, 'button.strip');
    document.getElementById('cap1').innerHTML = `<b>Figure 1.</b> Share of respondents answering Mostly or Completely (% of answers within each group), by ${D.label.toLowerCase()}, for the 45 practices with survey data. Each dot is one group; the line spans the lowest to the highest group. Groups with a missing value are left out. Sample sizes are not published, so no overall rate is shown. Source: se-ml.github.io practice pages.`;
    // table
    document.getElementById('tbl').innerHTML = `<table><caption>Mostly + Completely, % of answers, by ${esc(D.label.toLowerCase())}</caption><thead><tr><th scope="col">Practice</th>${c0.groups.map(g => `<th scope="col">${esc(g)}</th>`).join('')}<th scope="col">Range (points)</th></tr></thead><tbody>` +
      P.filter(p => chart(p, st.dim)).map(p => { const r = rowsFor(p), c = r.c; return `<tr><th scope="row">${p.n}. ${esc(p.title)}</th>${c.groups.map((g, i) => `<td>${f1(mc(c, i))}</td>`).join('')}<td>${f1(r.max - r.min)}</td></tr>`; }).join('') + `</tbody></table>`;
  };

  seg(document.getElementById('dimSeg'), 'Groups', DIMS.map(d => ({ value: d.key, label: d.label })), st.dim, v => { st.dim = v; render(); });
  seg(document.getElementById('sortSeg'), 'Order', [{ value: 'catalogue', label: 'Catalogue' }, { value: 'category', label: 'Category' }, { value: 'difficulty', label: 'Difficulty' }, { value: 'range', label: 'Widest range' }], st.sort, v => { st.sort = v; render(); });

  // interactions
  atlas.addEventListener('mousemove', e => {
    const dot = e.target.closest('circle.gdot'), seg = e.target.closest('.sbar i');
    if (dot) return showTip(`<b>${esc(dot.dataset.g)}</b><br>Mostly + Completely: ${f1(+dot.dataset.v)}%<br><span style="opacity:.75">Mostly ${f1(+dot.dataset.m)} + Completely ${f1(+dot.dataset.c)}</span>`, e.clientX, e.clientY);
    if (seg) return showTip(esc(seg.dataset.tip), e.clientX, e.clientY);
    hideTip();
  });
  atlas.addEventListener('mouseleave', hideTip);
  atlas.addEventListener('focusin', e => {
    const b = e.target.closest('button.strip'); if (!b) return hideTip();
    const p = P.find(x => x.n === +b.dataset.n), r = rowsFor(p);
    tipAt(b, `<b>${esc(p.title)}</b><br>` + r.pts.map(d => `${esc(d.g)}: ${f1(d.v)}%`).join('<br>'));
  });
  atlas.addEventListener('focusout', hideTip);
  atlas.addEventListener('click', e => {
    const b = e.target.closest('button.strip'); if (!b) return;
    const li = b.closest('li'), open = b.getAttribute('aria-expanded') === 'true';
    li.querySelector('.detail')?.remove();
    b.setAttribute('aria-expanded', String(!open));
    if (!open) li.insertAdjacentHTML('beforeend', detailHTML(P.find(x => x.n === +b.dataset.n)));
  });

  render();
  if (here) {
    const li = document.getElementById('p-' + here), b = li?.querySelector('button.strip');
    if (b) b.click();
    li?.scrollIntoView({ block: 'center' });
  }
})();
