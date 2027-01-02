/* Anonymous counter (GoatCounter): no cookies, nothing stored on visitors' devices (only the owner's opt-out flag, see below).
   Purchase clicks are counted per beat and per traffic source (taken from the referrer of the current page). */
(() => {
  // Owner opt-out: visiting beekbeats.de/#nocount switches counting off (or on again) for this browser only.
  let off = false;
  const toggle = () => {
    try {
      off = localStorage.getItem('nocount') !== '1';
      if (off) localStorage.setItem('nocount', '1'); else localStorage.removeItem('nocount');
      history.replaceState(null, '', location.pathname + location.search);
      const show = () => { const d = document.createElement('div'); d.textContent = off ? 'Zählung für diesen Browser aus ✓' : 'Zählung für diesen Browser wieder an';
        d.style.cssText = 'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:9999;background:#111;color:#fff;border:1px solid #444;border-radius:10px;padding:10px 16px;font:600 14px/1.3 system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.5)';
        document.body.appendChild(d); setTimeout(() => d.remove(), 3500); };
      if (document.body) show(); else document.addEventListener('DOMContentLoaded', show);
    } catch (x) {}
  };
  if (location.hash === '#nocount') toggle(); else { try { off = localStorage.getItem('nocount') === '1' } catch (x) {} }
  addEventListener('hashchange', () => { if (location.hash === '#nocount') toggle() });
  const gc = (p, e) => { try { if (e && window.bkGA) window.bkGA(p); if (location.hostname !== 'beekbeats.de' || off) return; const q = new URLSearchParams({ p, rnd: Math.random().toString(36).slice(2) }); if (e) q.set('e', 'true'); else if (document.referrer) q.set('r', document.referrer); new Image().src = 'https://beekbeats.goatcounter.com/count?' + q } catch (x) {} };
  const SRC = (() => {
    const s = new URLSearchParams(location.search).get('s'); if (s && /^[a-z0-9]{1,12}$/.test(s)) return s;
    let h = ''; try { h = new URL(document.referrer).hostname.replace(/^www\.|^m\.|^l\./, '') } catch (e) { return 'direct' }
    if (!h) return 'direct'; if (h.endsWith('beekbeats.de')) return 'site';
    const map = [['instagram', 'ig'], ['tiktok', 'tt'], ['youtube', 'yt'], ['youtu.be', 'yt'], ['google', 'google'], ['bing', 'bing'], ['duckduckgo', 'ddg'],
      ['linktr.ee', 'linktree'], ['soundcloud', 'sc'], ['beatstars', 'bs'], ['airbit', 'airbit'], ['audiomack', 'am'], ['bandlab', 'bl'], ['facebook', 'fb'], ['reddit', 'reddit'], ['t.co', 'x'], ['x.com', 'x']];
    for (const [k, v] of map) if (h.includes(k)) return v; return 'other';
  })();
  const sl = n => n.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const beatOf = h => { const b = (window.BEATS || []).find(x => x.u && h.startsWith(x.u.split('?')[0])); if (b) return sl(b.n);
    return (h.split('?')[0].split('/').filter(Boolean).pop() || 'x').replace(/-\d+$/, '') };
  gc(location.pathname);
  document.addEventListener('click', ev => {
    const a = ev.target.closest('a[href],button'); if (!a) return;
    const h = a.getAttribute('href') || '', t = a.dataset.gc || '';
    if (t) gc(t + (/^(shop-load|free\/)/.test(t) ? '/' + SRC : ''), 1);
    else if (/beatstars\.com\/beat\//.test(h)) gc('buy/' + beatOf(h) + '/' + SRC, 1);
    else if (/airbit\.com/.test(h) && !/\/beekbeatsofficial\/?$/.test(h)) gc('buy-airbit/' + beatOf(h) + '/' + SRC, 1);
    else if (/beatstars\.com\/beekbeats/.test(h)) gc('store/' + SRC, 1);
    else if (/^https?:/.test(h) && !h.includes('beekbeats.de')) gc('out-' + new URL(h).hostname.replace(/^www\./, ''), 1);
  }, true);
  window.gcEvent = gc; window.gcSrc = SRC;
})();
