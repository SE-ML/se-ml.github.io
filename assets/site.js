// SE-ML v5: day/night, catalogue filters (names/intents, category, difficulty, search), contents highlight.
(() => {
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const swap = fn => (!reduce && document.startViewTransition) ? document.startViewTransition(fn) : fn();

  // day / night
  const modeBtn = document.querySelector('.mode');
  const isNight = () => root.dataset.mode === 'night';
  const label = () => modeBtn && modeBtn.setAttribute('aria-label', isNight() ? 'Switch to day' : 'Switch to night');
  label();
  modeBtn?.addEventListener('click', () => {
    swap(() => { root.dataset.mode = isNight() ? 'day' : 'night'; });
    try { localStorage.setItem('seml-mode', root.dataset.mode); } catch (_) {}
    label();
  });

  // catalogue: search, a lens (what the right column shows) and one value filter, all in the URL
  const cat = document.getElementById('cat');
  if (cat) {
    const q = document.getElementById('q'), count = document.getElementById('count'), reset = document.getElementById('reset'), chip = document.getElementById('chip');
    const items = [...cat.querySelectorAll('li[data-q]')], groups = [...cat.querySelectorAll('.pc-g')];
    const none = cat.querySelector('.none'), total = items.length;
    const LENS = { d: 'Difficulty', a: 'Adoption', e: 'Effects', u: 'EU requirement' };
    const FIELD = { d: 'Difficulty', eff: 'Effect', eu: 'EU requirement' };
    const LENS_OF = { d: 'd', eff: 'e', eu: 'u' };
    const params = new URLSearchParams(location.search);
    const st = { q: params.get('q') || '', lens: LENS[params.get('lens')] ? params.get('lens') : 'd', f: '', v: '' };
    for (const k in FIELD) if (params.get(k)) { st.f = k; st.v = params.get(k); if (!params.get('lens')) st.lens = LENS_OF[k]; }
    const has = (list, x) => list.split('|').includes(x);
    const render = () => {
      cat.dataset.lens = st.lens;
      document.querySelectorAll('.lens button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.lens === st.lens)));
      document.querySelectorAll('.lens-about, .lens-note').forEach(x => { x.hidden = x.dataset.for !== st.lens; });
      cat.querySelectorAll('.tg').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.f === st.f && b.dataset.v === st.v)));
      const words = st.q.toLowerCase().split(/\s+/).filter(Boolean);
      let shown = 0;
      items.forEach(li => {
        const ok = (!st.f || has(li.dataset[st.f], st.v)) && words.every(w => li.dataset.q.includes(w));
        li.hidden = !ok; if (ok) shown++;
      });
      groups.forEach(g => { g.hidden = !g.querySelector('li:not([hidden])'); });
      none.hidden = shown > 0;
      count.textContent = shown === total ? `${total} practices` : `${shown} of ${total}`;
      chip.textContent = st.f ? `${FIELD[st.f]}: ${st.v}` : '';
      reset.hidden = !(st.f || st.q);
      const p = new URLSearchParams();
      if (st.q) p.set('q', st.q);
      if (st.lens !== 'd') p.set('lens', st.lens);
      if (st.f) p.set(st.f, st.v);
      history.replaceState(null, '', (p.toString() ? '?' + p : location.pathname) + location.hash);
    };
    const swap = fn => (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) ? document.startViewTransition(fn) : fn();
    document.querySelectorAll('.lens button').forEach(b => b.addEventListener('click', () => swap(() => {
      st.lens = b.dataset.lens;  // a filter stays on across lenses: filter by Agility, then read its adoption
      render();
    })));
    cat.addEventListener('click', ev => {
      const b = ev.target.closest('.tg'); if (!b) return;
      swap(() => {
        const same = st.f === b.dataset.f && st.v === b.dataset.v;
        st.f = same ? '' : b.dataset.f; st.v = same ? '' : b.dataset.v;
        render();
      });
      // the list above the clicked row may shrink: bring the top of the list back under the bar
      const bar = document.querySelector('.pc-bar'), top = cat.getBoundingClientRect().top + scrollY - bar.offsetHeight - 8;
      if (scrollY > top) scrollTo({ top, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    });
    q.value = st.q;
    q.addEventListener('input', () => { st.q = q.value; render(); });
    reset.addEventListener('click', () => { st.q = ''; st.f = ''; st.v = ''; q.value = ''; render(); q.focus(); });
    document.addEventListener('keydown', ev => { if (ev.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { ev.preventDefault(); q.focus(); } });
    render();
  }


  // contents: mark the section being read
  // articles: one timeline by year; the area chips filter it (a series shows when any of its parts is in the area)
  const ri = document.getElementById('ri');
  if (ri) {
    const st = { area: new URLSearchParams(location.search).get('area') || '' };
    const render = () => {
      document.querySelectorAll('button[data-area]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.area === st.area)));
      ri.querySelectorAll('.tl > li[data-area]').forEach(li => { li.hidden = !!st.area && !li.dataset.area.split('|').includes(st.area); });
      history.replaceState(null, '', (st.area ? '?area=' + encodeURIComponent(st.area) : location.pathname) + location.hash);
    };
    const swap = fn => (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) ? document.startViewTransition(fn) : fn();
    document.querySelectorAll('button[data-area]').forEach(b => b.addEventListener('click', () => swap(() => { st.area = b.dataset.area; render(); })));
    render();
  }

  // survey page: copy the survey link
  document.querySelectorAll('button.copy').forEach(b => b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); b.textContent = 'Link copied'; } catch (_) { b.textContent = b.dataset.copy; }
  }));

  // Aa panel: text size and body font, kept between visits
  const aab = document.querySelector('.aab'), aap = document.getElementById('aap');
  if (aab && aap) {
    let pref = {}; try { pref = JSON.parse(localStorage.getItem('seml-read') || '{}'); } catch (_) {}
    const save = () => { try { localStorage.setItem('seml-read', JSON.stringify(pref)); } catch (_) {} };
    const sync = () => aap.querySelectorAll('[data-font]').forEach(b => b.setAttribute('aria-pressed', String((pref.font || 'serif') === b.dataset.font)));
    const open = v => { aap.hidden = !v; aab.setAttribute('aria-expanded', String(v)); };
    aab.addEventListener('click', () => open(aap.hidden));
    document.addEventListener('click', ev => { if (!aap.hidden && !ev.target.closest('.aa')) open(false); });
    document.addEventListener('keydown', ev => { if (ev.key === 'Escape' && !aap.hidden) { open(false); aab.focus(); } });
    aap.querySelectorAll('[data-size]').forEach(b => b.addEventListener('click', () => {
      const v = Math.min(1.4, Math.max(.85, Math.round(((pref.size || 1) + .075 * +b.dataset.size) * 1000) / 1000));
      pref.size = v; root.style.setProperty('--rs', v); save();
    }));
    aap.querySelectorAll('[data-font]').forEach(b => b.addEventListener('click', () => { pref.font = b.dataset.font; root.dataset.font = pref.font; sync(); save(); }));
    sync();
  }

  // the rail starts level with where the reading starts (the intent box, or the first heading), then stays at its fixed top
  const rail = document.querySelector('.crail');
  if (rail) {
    const first = document.querySelector('.entry-page .intent') || document.querySelector('.reader.article .read.prose') || document.getElementById(rail.querySelector('a')?.getAttribute('href').slice(1));
    const rest = () => parseFloat(getComputedStyle(document.documentElement).fontSize) * 7;
    let queued = false;
    const place = () => { queued = false; if (first) rail.style.top = Math.max(rest(), first.getBoundingClientRect().top) + 'px'; };
    place(); rail.classList.add('placed');
    addEventListener('scroll', () => { if (!queued) { queued = true; requestAnimationFrame(place); } }, { passive: true });
    addEventListener('resize', place);
  }

  const toc = document.querySelector('.crail ol');
  if (toc && 'IntersectionObserver' in window) {
    const links = new Map([...toc.querySelectorAll('a')].map(a => [a.getAttribute('href').slice(1), a]));
    const heads = [...links.keys()].map(id => document.getElementById(id)).filter(Boolean);
    const io = new IntersectionObserver(es => {
      es.forEach(en => { if (en.isIntersecting) { links.forEach(a => a.removeAttribute('aria-current')); links.get(en.target.id)?.setAttribute('aria-current', 'true'); } });
    }, { rootMargin: '0px 0px -70% 0px' });
    heads.forEach(h => io.observe(h));
  }

  // readiness checklist: localStorage state, copy as Markdown, print, reset
  const chkRoot = document.getElementById('checklist');
  if (chkRoot) {
    const KEY = 'seml-checklist';
    const boxes = [...chkRoot.querySelectorAll('input[type="checkbox"][data-slug]')];
    const countEl = document.getElementById('chk-count');
    const clearBtn = document.getElementById('chk-clear');
    const copyBtn = document.getElementById('chk-copy');
    const printBtn = document.getElementById('chk-print');
    let saved = new Set();
    try { saved = new Set(JSON.parse(localStorage.getItem(KEY) || '[]')); } catch (_) {}
    const persist = () => { try { localStorage.setItem(KEY, JSON.stringify([...saved])); } catch (_) {} };
    const sync = () => {
      let n = 0;
      boxes.forEach(cb => {
        const on = saved.has(cb.dataset.slug);
        cb.checked = on;
        cb.closest('.chk-row')?.classList.toggle('done', on);
        if (on) n++;
      });
      if (countEl) countEl.textContent = `${n} / ${boxes.length} checked`;
      if (clearBtn) clearBtn.hidden = n === 0;
    };
    chkRoot.addEventListener('change', ev => {
      const cb = ev.target.closest('input[type="checkbox"][data-slug]');
      if (!cb) return;
      if (cb.checked) saved.add(cb.dataset.slug); else saved.delete(cb.dataset.slug);
      persist();
      sync();
    });
    clearBtn?.addEventListener('click', () => { saved.clear(); persist(); sync(); });
    printBtn?.addEventListener('click', () => window.print());
    copyBtn?.addEventListener('click', async () => {
      const lines = ['# SE4ML — ML Engineering Readiness Checklist', '', 'Source: https://se-ml.github.io/checklist.html', ''];
      chkRoot.querySelectorAll('.chk-tier').forEach(sec => {
        const h = sec.querySelector('h2');
        const label = h ? h.childNodes[0].textContent.trim() : '';
        lines.push(`## ${label}`, '');
        sec.querySelectorAll('.chk-row').forEach(row => {
          const cb = row.querySelector('input[type="checkbox"]');
          const a = row.querySelector('.chk-t');
          const intent = row.querySelector('.chk-i')?.textContent.trim() || '';
          const cat = row.querySelector('.chk-c')?.textContent.trim() || '';
          const href = a ? `https://se-ml.github.io/${a.getAttribute('href')}` : '';
          const mark = cb?.checked ? 'x' : ' ';
          lines.push(`- [${mark}] [${a?.textContent.trim()}](${href}) (${cat}) — ${intent}`);
        });
        lines.push('');
      });
      const md = lines.join('\n');
      const prev = copyBtn.textContent;
      try {
        await navigator.clipboard.writeText(md);
        copyBtn.textContent = 'Copied Markdown';
        setTimeout(() => { copyBtn.textContent = prev; }, 2000);
      } catch (_) {
        copyBtn.textContent = 'Copy failed';
        setTimeout(() => { copyBtn.textContent = prev; }, 2000);
      }
    });
    sync();
  }
})();
