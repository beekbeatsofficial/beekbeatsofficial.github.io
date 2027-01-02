/* Google Analytics 4 + Microsoft Clarity - loaded ONLY after explicit consent (opt-in). Until then nothing is sent to Google/Microsoft and no cookie is set.
   Choice is stored in localStorage ('consent-v2', renamed when Clarity was added so earlier GA-only consents are asked again; = 'yes' | 'no'); "Cookies" links (data-consent-open) reopen the banner.
   Owner opt-out (#nocount, see gc.js) also disables GA and hides the banner. */
(() => {
  const ID = 'G-2MYT9VTF59', CLARITY = '102oyxd8kgu', KEY = 'consent-v2';
  if (location.hostname !== 'beekbeats.de') return;
  const get = () => { try { return localStorage.getItem(KEY) } catch (e) { return null } };
  const set = v => { try { localStorage.setItem(KEY, v) } catch (e) {} };
  const owner = () => { try { return localStorage.getItem('nocount') === '1' } catch (e) { return false } };
  const L = (document.documentElement.lang || 'en').slice(0, 2);
  const T = {
    de: ['Wir nutzen Google Analytics und Microsoft Clarity (Heatmaps, Sitzungsaufzeichnungen mit ausgeblendeten Eingaben; beide setzen Cookies), um die Seite zu verbessern – nur mit deiner Zustimmung. Die anonyme Besuchszählung ohne Cookies läuft unabhängig davon.', 'Akzeptieren', 'Ablehnen', 'Datenschutz'],
    en: ['We use Google Analytics and Microsoft Clarity (heatmaps, session recordings with inputs masked; both set cookies) to improve this site – only with your consent. Anonymous, cookie-free visit counting runs regardless.', 'Accept', 'Decline', 'Privacy'],
    fr: ['Nous utilisons Google Analytics et Microsoft Clarity (cartes de chaleur, enregistrements de session avec saisies masquées ; tous deux déposent des cookies) pour améliorer le site – uniquement avec ton accord. Le comptage anonyme des visites sans cookies fonctionne indépendamment.', 'Accepter', 'Refuser', 'Confidentialité'],
    es: ['Usamos Google Analytics y Microsoft Clarity (mapas de calor, grabaciones de sesión con entradas ocultas; ambos instalan cookies) para mejorar la web – solo con tu consentimiento. El recuento anónimo de visitas sin cookies funciona de todos modos.', 'Aceptar', 'Rechazar', 'Privacidad'],
    it: ['Usiamo Google Analytics e Microsoft Clarity (heatmap, registrazioni delle sessioni con input mascherati; entrambi impostano cookie) per migliorare il sito – solo con il tuo consenso. Il conteggio anonimo delle visite senza cookie funziona comunque.', 'Accetta', 'Rifiuta', 'Privacy'],
    ru: ['Мы используем Google Analytics и Microsoft Clarity (тепловые карты, записи сессий со скрытыми вводимыми данными; оба устанавливают cookie), чтобы улучшать сайт, — только с твоего согласия. Анонимный подсчёт посещений без cookie работает в любом случае.', 'Принять', 'Отклонить', 'Конфиденциальность'],
  }[L] || null;
  const t = T || ['We use Google Analytics and Microsoft Clarity (heatmaps, session recordings with inputs masked; both set cookies) to improve this site – only with your consent. Anonymous, cookie-free visit counting runs regardless.', 'Accept', 'Decline', 'Privacy'];

  let loaded = false;
  const load = () => {
    if (loaded || owner()) return; loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments) };
    gtag('js', new Date());
    gtag('config', ID, { cookie_expires: 15552000, allow_google_signals: false, allow_ad_personalization_signals: false });
    const s = document.createElement('script'); s.async = true; s.src = 'https://www.googletagmanager.com/gtag/js?id=' + ID; document.head.appendChild(s);
    // Microsoft Clarity (heatmaps/recordings; masking "balanced" = inputs hidden), consent signal required for EEA visitors
    if (typeof window.clarity !== 'function') { const q = function () { (q.q = q.q || []).push(arguments) }; window.clarity = q; }
    const c = document.createElement('script'); c.async = true; c.src = 'https://www.clarity.ms/tag/' + CLARITY; document.head.appendChild(c);
    window.clarity('consentv2', { ad_Storage: 'denied', analytics_Storage: 'granted' });
  };
  const clearCookies = () => {
    document.cookie.split(';').map(c => c.split('=')[0].trim()).filter(n => /^(_ga|_clck|_clsk)/.test(n)).forEach(n => {
      ['', '; domain=.beekbeats.de', '; domain=beekbeats.de'].forEach(d => { document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + d });
    });
  };

  // forward click events from gc.js (lease clicks etc.) to GA when it is active
  window.bkGA = p => {
    if (!loaded || !window.gtag) return;
    const a = String(p).split('/');
    try { if (typeof window.clarity === 'function' && /^(buy|free|store|search|out-)/.test(a[0])) window.clarity('event', a[0] === 'free' ? 'free_download_click' : a[0] === 'buy' || a[0] === 'buy-airbit' ? 'lease_click' : a[0].replace(/^out-.*/, 'outbound_click')); } catch (e) {}
    if (a[0] === 'free') gtag('event', 'free_download_click', { beat: a[1], source: a[2] });
    else if (a[0] === 'buy' || a[0] === 'buy-airbit') gtag('event', 'lease_click', { beat: a[1], source: a[2], store: a[0] === 'buy' ? 'beatstars' : 'airbit' });
    else if (a[0] === 'store') gtag('event', 'store_click', { source: a[1] });
    else if (a[0] === 'search') gtag('event', 'search', { search_term: a.slice(1).join('/') });
    else if (/^out-/.test(a[0])) gtag('event', 'outbound_click', { host: a[0].slice(4) });
    else gtag('event', 'ui_click', { id: String(p).slice(0, 100) });
  };

  let box = null;
  const close = () => { if (box) { box.remove(); box = null } };
  const show = () => {
    if (box || owner()) return;
    box = document.createElement('div');
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Cookies');
    box.style.cssText = 'position:fixed;left:16px;right:16px;bottom:16px;max-width:560px;margin:0 auto;z-index:10000;background:#121214;color:#eee;border:1px solid #2c2c30;border-radius:14px;padding:16px 18px;font:500 14px/1.45 Mont,MontFB,system-ui,sans-serif;box-shadow:0 18px 50px rgba(0,0,0,.6)';
    const btn = 'flex:1;min-width:120px;padding:10px 14px;border-radius:999px;font:700 14px Mont,MontFB,system-ui,sans-serif;cursor:pointer;';
    box.innerHTML = '<p style="margin:0 0 12px"></p><div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center">' +
      '<button type="button" data-a="no" style="' + btn + 'background:#1e1e22;color:#eee;border:1px solid #3a3a40"></button>' +
      '<button type="button" data-a="yes" style="' + btn + 'background:#1e1e22;color:#eee;border:1px solid #3a3a40"></button>' +
      '<a href="/datenschutz.html#analytics" style="color:#aaa;text-decoration:underline;font-size:13px;margin-left:4px"></a></div>';
    box.querySelector('p').textContent = t[0];
    box.querySelector('[data-a=yes]').textContent = t[1];
    box.querySelector('[data-a=no]').textContent = t[2];
    box.querySelector('a').textContent = t[3];
    box.addEventListener('click', e => {
      const a = e.target.closest('[data-a]'); if (!a) return;
      const was = get();
      if (a.dataset.a === 'yes') { set('yes'); close(); load(); }
      else { set('no'); close(); try { if (loaded && typeof window.clarity === 'function') window.clarity('consent', false) } catch (e) {} clearCookies(); if (was === 'yes' && loaded) setTimeout(() => location.reload(), 300); }
    });
    document.body.appendChild(box);
  };
  window.bkConsent = show;
  document.addEventListener('click', e => { const o = e.target.closest('[data-consent-open]'); if (o) { e.preventDefault(); close(); show(); } });

  const init = () => { const c = get(); if (c === 'yes') load(); else if (c !== 'no') show(); };
  if (document.body) init(); else document.addEventListener('DOMContentLoaded', init);
})();
