/* Anonymous counter (GoatCounter): no cookies, nothing stored on the device.
   Purchase clicks are counted per beat and per traffic source (taken from the referrer of the current page). */
(() => {
  const ok = location.hostname === 'beekbeats.de';
  const gc = (p, e) => { try { if (!ok) return; const q = new URLSearchParams({ p, rnd: Math.random().toString(36).slice(2) }); if (e) q.set('e', 'true'); else if (document.referrer) q.set('r', document.referrer); new Image().src = 'https://beekbeats.goatcounter.com/count?' + q } catch (x) {} };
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
    if (t) gc(t + (/^shop-load/.test(t) ? '/' + SRC : ''), 1);
    else if (/beatstars\.com\/beat\//.test(h)) gc('buy/' + beatOf(h) + '/' + SRC, 1);
    else if (/airbit\.com/.test(h) && !/\/beekbeatsofficial\/?$/.test(h)) gc('buy-airbit/' + beatOf(h) + '/' + SRC, 1);
    else if (/beatstars\.com\/beekbeats/.test(h)) gc('store/' + SRC, 1);
    else if (/^https?:/.test(h) && !h.includes('beekbeats.de')) gc('out-' + new URL(h).hostname.replace(/^www\./, ''), 1);
  }, true);
  window.gcEvent = gc; window.gcSrc = SRC;
})();
