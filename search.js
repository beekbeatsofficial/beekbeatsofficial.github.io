/* BeeKBeats site search. Runs entirely in the browser on a small prebuilt index (/search-<lang>.json):
   no external service, nothing stored on the device. Matches names, artists, styles, moods, keys and BPM,
   tolerates small typos and understands keywords in all 6 site languages. */
(() => {
  const L = ['en', 'de', 'fr', 'es', 'it', 'ru'].includes(document.documentElement.lang) ? document.documentElement.lang : 'en';
  const SRC = '/search-' + L + '.json';
  const N = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ё/g, 'е').replace(/ß/g, 'ss')
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const STOP = new Set(('type beat beats typebeat typebeats bpm prod by the a an for of and with ein eine einen der die das den dem fur mit und von im ' +
    'le la les un une des pour de du et avec el los las una para con y il lo gli per di e от для и с бит биты тайп').split(' '));
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const lev1 = (a, b) => { // edit distance <= 1 (incl. swapped neighbours)
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0, j = 0, e = 0;
    while (i < a.length && j < b.length) {
      if (a[i] === b[j]) { i++; j++; continue }
      if (++e > 1) return false;
      if (a.length > b.length) i++; else if (b.length > a.length) j++;
      else if (a[i + 1] === b[j] && a[j + 1] === b[i] && a[i + 1] !== undefined) { i += 2; j += 2 } else { i++; j++ }
    }
    return e + (a.length - i) + (b.length - j) <= 1;
  };
  const PRI = { artist: 7, page: 5, beat: 4, style: 3, guide: 2 };

  let D = null, pending = null, dlg, inp, list, items = [], sel = 0;
  const load = () => pending || (pending = fetch(SRC).then(r => r.json()).then(j => {
    j.e.forEach(x => { x.T = N(x.t); x.W = [...new Set(N(x.t + ' ' + (x.w || '') + ' ' + (x.s || '')).split(' '))] });
    return (D = j);
  }).catch(() => { pending = null; return null }));

  function score(x, toks, nums, q) {
    let sc = 0, hit = false;
    for (const n of nums) {
      if (x.k === 'beat') { const d = Math.abs(x.b - n); if (d > 10) return 0; sc += 24 - d * 2; hit = true }
      else if (!x.W.includes(String(n))) return 0;
    }
    for (const t of toks) {
      let best = 0;
      for (const w of x.W) {
        if (w === t) { best = 10; break }
        if (w.startsWith(t)) best = Math.max(best, t.length > 1 ? 7 : 2);
        else if (t.length >= 3 && w.includes(t)) best = Math.max(best, 4);
        else if (t.length >= 4 && w.length >= 4 && lev1(t, w)) best = Math.max(best, 5);
      }
      if (!best) { if (STOP.has(t)) continue; return 0 }
      if (x.T.split(' ').some(w => w.startsWith(t))) best += 6;
      sc += best; hit = true;
    }
    if (!hit) return 0;
    if (x.T === q) sc += 40; else if (x.T.startsWith(q)) sc += 18;
    return sc + PRI[x.k];
  }

  function search(raw) {
    const q = N(raw);
    if (!q) return null;
    const parts = q.split(' '), nums = [], toks = [];
    for (const p of parts) { const n = +p; if (/^\d{2,3}$/.test(p) && n >= 50 && n <= 220) nums.push(n); else toks.push(p) }
    if (!nums.length && toks.every(t => STOP.has(t))) return null;
    return D.e.map(x => [score(x, toks, nums, q), x]).filter(r => r[0] > 0).sort((a, b) => b[0] - a[0]).slice(0, 10).map(r => r[1]);
  }

  function hl(text, q) {
    const toks = N(q).split(' ').filter(t => t.length > 1 && !STOP.has(t));
    let h = esc(text);
    for (const t of toks) {
      const re = new RegExp('(^|[^\\p{L}\\p{N}])(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'giu');
      h = h.replace(re, '$1<mark>$2</mark>');
    }
    return h;
  }

  function render() {
    const q = inp.value, res = search(q), lab = D.l;
    items = res || D.q.map(i => D.e[i]).filter(Boolean);
    sel = 0;
    if (res && !res.length) { list.innerHTML = `<div class="srn">${esc(lab.none)}</div>`; return }
    list.innerHTML = `<div class="srk">${esc(res ? lab.res : lab.quick)}</div>` + items.map((x, i) =>
      `<a class="sri${i ? '' : ' on'}" href="${esc(x.u)}" id="sr${i}" role="option" aria-selected="${!i}"${/^https?:/.test(x.u) ? ' target="_blank" rel="noopener"' : ''}>` +
      (x.i ? `<img width="640" height="640" src="${esc(x.i)}" alt="" loading="lazy">` : `<i aria-hidden="true">${x.ic || '•'}</i>`) +
      `<span><b>${res ? hl(x.t, q) : esc(x.t)}</b><small><em>${esc(lab['k_' + x.k])}</em>${esc(x.s || '')}</small></span></a>`).join('');
    inp.setAttribute('aria-activedescendant', 'sr0');
  }

  function move(d) {
    const els = list.querySelectorAll('.sri'); if (!els.length) return;
    els[sel].classList.remove('on'); els[sel].setAttribute('aria-selected', 'false');
    sel = (sel + d + els.length) % els.length;
    els[sel].classList.add('on'); els[sel].setAttribute('aria-selected', 'true');
    els[sel].scrollIntoView({ block: 'nearest' });
    inp.setAttribute('aria-activedescendant', els[sel].id);
  }

  function track() {
    const q = N(inp.value).replace(/ /g, '-').slice(0, 40);
    if (q && window.gcEvent) window.gcEvent('search/' + q, 1);
  }

  function go(a) {
    track();
    const u = a.getAttribute('href');
    dlg.close();
    if (u.endsWith('#account')) { const b = document.querySelector('header [data-acct]'); if (b) { setTimeout(() => b.click(), 30); return true } }
    return false;
  }

  function build() {
    dlg = document.createElement('dialog');
    dlg.className = 'srd';
    dlg.setAttribute('aria-label', D.l.btn);
    dlg.innerHTML = `<div class="srh"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4.2-4.2"/></svg>` +
      `<input type="search" id="srq" placeholder="${esc(D.l.ph)}" autocomplete="off" spellcheck="false" enterkeyhint="search" role="combobox" aria-expanded="true" aria-controls="srl" aria-autocomplete="list">` +
      `<button class="srx" type="button">Esc</button></div><div class="srl" id="srl" role="listbox"></div><div class="srf">${esc(D.l.hint)}</div>`;
    document.body.appendChild(dlg);
    inp = dlg.querySelector('input'); list = dlg.querySelector('.srl');
    inp.addEventListener('input', render);
    inp.addEventListener('keydown', ev => {
      if (ev.key === 'Escape') { ev.preventDefault(); dlg.close() }
      else if (ev.key === 'ArrowDown') { ev.preventDefault(); move(1) }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); move(-1) }
      else if (ev.key === 'Enter') {
        ev.preventDefault();
        const a = list.querySelectorAll('.sri')[sel]; if (!a) return;
        if (a.target === '_blank') { track(); window.open(a.href, '_blank', 'noopener'); dlg.close(); return }
        if (!go(a)) location.href = a.href;
      }
    });
    list.addEventListener('click', ev => { const a = ev.target.closest('.sri'); if (a && go(a)) ev.preventDefault() });
    list.addEventListener('mousemove', ev => { const a = ev.target.closest('.sri'); if (!a) return; const i = +a.id.slice(2); if (i !== sel) move(i - sel) });
    dlg.querySelector('.srx').addEventListener('click', () => dlg.close());
    dlg.addEventListener('click', ev => { if (ev.target === dlg) dlg.close() });
    dlg.addEventListener('close', () => document.body.classList.remove('sropen'));
  }

  async function open() {
    if (!(await load())) return;
    if (!dlg) build();
    if (dlg.open) return;
    dlg.showModal();
    document.body.classList.add('sropen');
    inp.value = ''; render(); inp.focus();
    if (window.gcEvent) window.gcEvent('search-open', 1);
  }

  document.addEventListener('click', ev => {
    const b = ev.target.closest('[data-search]'); if (!b) return;
    ev.preventDefault(); open();
  });
  document.addEventListener('pointerover', ev => { if (ev.target.closest && ev.target.closest('[data-search]')) load() }, { passive: true });
  document.addEventListener('keydown', ev => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if ((ev.key === 'k' && (ev.ctrlKey || ev.metaKey)) || (ev.key === '/' && !typing && !ev.ctrlKey && !ev.metaKey && !ev.altKey)) {
      if (dlg && dlg.open) return;
      ev.preventDefault(); open();
    }
  });
  if (location.hash === '#search') { history.replaceState(null, '', location.pathname + location.search); open() }

  // Share buttons (beat pages): native share sheet on phones, otherwise copy the link.
  document.addEventListener('click', async ev => {
    const b = ev.target.closest('[data-share]'); if (!b) return;
    const url = b.dataset.share + '?s=share', title = b.dataset.shareTitle || document.title;
    try { if (navigator.share) { await navigator.share({ title, url }); return } } catch (x) { if (x && x.name === 'AbortError') return }
    try { await navigator.clipboard.writeText(url) } catch (x) { const t = document.createElement('textarea'); t.value = url; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove() }
    const d = document.createElement('div'); d.textContent = '✓ ' + (b.dataset.copied || 'Link copied');
    d.style.cssText = 'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:9999;background:#111;color:#fff;border:1px solid #444;border-radius:10px;padding:10px 16px;font:600 14px/1.3 system-ui,sans-serif';
    document.body.appendChild(d); setTimeout(() => d.remove(), 2500);
  });
})();
