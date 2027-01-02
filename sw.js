/* BeeKBeats service worker: offline cache for the installed app + drop notifications.
   Only registered when the site runs as an installed app or the visitor turned on the drop alert. */
const V = 'bk-v2';
const CORE = ['/', '/de/', '/beats.js', '/gc.js', '/account.js', '/fonts/anton-latin.woff2', '/fonts/mont-latin.woff2', '/icons/icon-192.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE)).catch(() => {}).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || u.pathname === '/sw.js') return;
  if (r.mode === 'navigate' || u.pathname.endsWith('.html') || u.pathname === '/beats.js') {
    // network first, cache as fallback (fresh beats every day)
    e.respondWith(fetch(r).then(res => { if (res.ok) { const c = res.clone(); caches.open(V).then(x => x.put(r, c)) } return res })
      .catch(() => caches.match(r).then(m => m || caches.match(u.pathname.startsWith('/de/') ? '/de/' : '/'))));
    return;
  }
  if (/\.(?:woff2|png|jpe?g|webp|svg|js|css)$/.test(u.pathname)) {
    // stale-while-revalidate for static files
    e.respondWith(caches.open(V).then(c => c.match(r).then(m => {
      const net = fetch(r).then(res => { if (res.ok) c.put(r, res.clone()); return res }).catch(() => m);
      return m || net;
    })));
  }
});

// ---- drop notifications (data messages sent via Firebase Cloud Messaging) ----
self.addEventListener('push', e => {
  let d = {};
  try { const j = e.data.json(); d = j.data || j.notification || j } catch (x) {}
  const title = d.title || 'BeeKBeats – new drop';
  e.waitUntil(self.registration.showNotification(title, {
    body: d.body || '', icon: d.icon || '/icons/icon-192.png', badge: '/icons/favicon-48.png',
    image: d.image || undefined, tag: d.tag || 'drop', data: { url: d.url || '/' }
  }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || '/', location.origin).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(ws => {
    for (const w of ws) if (w.url.startsWith(location.origin) && 'focus' in w) { w.navigate(url); return w.focus() }
    return self.clients.openWindow(url);
  }));
});
