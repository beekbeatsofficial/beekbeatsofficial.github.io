/* BeeKBeats account: login + synced wishlist (Firebase Auth + Firestore, Frankfurt).
   The Firebase SDK is loaded only when the visitor opens the login, or was logged in before. */
(() => {
  const CFG = {
    apiKey: "AIzaSyA8kgvC7UHqR3ouNbxKk51jTE1dZOr7P80",
    authDomain: "beekbeats-7fce6.firebaseapp.com",
    projectId: "beekbeats-7fce6",
    storageBucket: "beekbeats-7fce6.firebasestorage.app",
    messagingSenderId: "717154442596",
    appId: "1:717154442596:web:a7143cf548d6783fdd6e71"
  };
  const V = "13.5.1", CDN = `https://www.gstatic.com/firebasejs/${V}/`;
  const NL = "https://eepurl.com/jAlXQtTiEg";
  const A = window.TA || {}, LANG = document.documentElement.lang || "en";
  const t = (k, o) => { let s = A[k] || k; for (const x in o || {}) s = s.replace("{" + x + "}", o[x]); return s };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const flag = { get: () => { try { return localStorage.acct === "1" } catch (e) { return false } },
                 set: v => { try { v ? localStorage.acct = "1" : localStorage.removeItem("acct") } catch (e) {} } };
  let FB = null, user = null, anon = null, mode = "in", wantNL = false, pushT = 0, busy = false;
  const VAPID = "BEwrnk_oYuCkyliR3ztJYX_D2LRwt74-9af4OEyLLdIckR586X2bESVRYZAzEa0I6dT8ue6R2tWcwXHKgkPjKlA";

  // ---------- modal ----------
  const dlg = document.createElement("dialog");
  dlg.className = "acm"; dlg.setAttribute("aria-labelledby", "acmh");
  document.body.appendChild(dlg);
  const G = '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>';

  function view() {
    if (user) {
      const n = (window.FAVAPI ? FAVAPI.get().length : 0);
      dlg.innerHTML = `<button class="acx" type="button" data-x aria-label="${esc(t("acc_close"))}">×</button>
        <div class="kicker">BeeKBeats</div><h3 id="acmh">${esc(t("acc_hi", { e: user.email || "" }))}</h3>
        <p class="acs">♥ ${esc(t("acc_sync", { n }))}</p>
        ${wantNL ? `<a class="btn red acw" href="${NL}" target="_blank" rel="noopener" data-nl>${esc(t("acc_nl_go"))}</a>` : ""}
        <button class="btn acw" type="button" data-show>${esc(t("acc_show"))}</button>
        ${wantNL ? "" : `<a class="btn acw" href="${NL}" target="_blank" rel="noopener">${esc(t("acc_nl_get"))}</a>`}
        <div class="acrow"><button class="aclink" type="button" data-out>${esc(t("acc_out"))}</button>
        <button class="aclink acdel" type="button" data-del>${esc(t("acc_del"))}</button></div>
        <p class="acmsg" role="status" aria-live="polite"></p>`;
      return;
    }
    const up = mode === "up";
    dlg.innerHTML = `<button class="acx" type="button" data-x aria-label="${esc(t("acc_close"))}">×</button>
      <div class="kicker">BeeKBeats</div><h3 id="acmh">${esc(t(up ? "acc_up" : "acc_in"))}</h3>
      <p class="acs">${esc(t("acc_sub"))}</p>
      <button class="btn acw acg" type="button" data-google>${G}<span>${esc(t("acc_google"))}</span></button>
      <div class="acor"><span>${esc(t("acc_or"))}</span></div>
      <form novalidate>
        <label class="acl"><span>${esc(t("acc_email"))}</span><input type="email" name="email" autocomplete="email" required></label>
        <label class="acl"><span>${esc(t("acc_pw"))}</span><input type="password" name="pw" minlength="6" autocomplete="${up ? "new-password" : "current-password"}" required></label>
        <label class="acc"><input type="checkbox" name="nl"${wantNL ? " checked" : ""}><span>${esc(t("acc_nl"))}</span></label>
        <button class="btn red acw" type="submit">${esc(t(up ? "acc_go_up" : "acc_go_in"))}</button>
      </form>
      <div class="acrow"><button class="aclink" type="button" data-mode>${esc(t(up ? "acc_to_in" : "acc_to_up"))}</button>
      ${up ? "" : `<button class="aclink" type="button" data-reset>${esc(t("acc_forgot"))}</button>`}</div>
      <p class="acmsg" role="status" aria-live="polite"></p>
      <p class="acp">${esc(t("acc_priv"))} <a href="/datenschutz.html#konto">Datenschutz</a></p>`;
  }
  const msg = (s, bad) => { const m = dlg.querySelector(".acmsg"); if (m) { m.textContent = s || ""; m.classList.toggle("bad", !!bad) } };
  const setBusy = b => { busy = b; dlg.querySelectorAll("button,input").forEach(x => { if (!x.hasAttribute("data-x")) x.disabled = b }); if (b) msg(t("acc_wait")) };
  function open() { view(); if (!dlg.open) dlg.showModal(); load().catch(() => msg(t("acc_load"), true)) }
  function close() { if (dlg.open) dlg.close() }
  dlg.addEventListener("click", e => { if (e.target === dlg) close() });

  // ---------- Firebase (lazy) ----------
  async function load() {
    if (FB) return FB;
    const [app, auth, fs] = await Promise.all([
      import(CDN + "firebase-app.js"), import(CDN + "firebase-auth.js"), import(CDN + "firebase-firestore.js")]);
    const a = app.initializeApp(CFG);
    FB = { app, auth, fs, A: auth.getAuth(a), D: fs.getFirestore(a) };
    FB.A.languageCode = LANG;
    auth.onAuthStateChanged(FB.A, u => { anon = u && u.isAnonymous ? u : null; user = u && !u.isAnonymous ? u : null; flag.set(!!user); badge(); if (user) pull(); if (dlg.open && !busy) view() });
    return FB;
  }
  const ref = () => FB.fs.doc(FB.D, "users", user.uid);
  async function pull() {
    if (!user || !window.FAVAPI) return;
    try {
      const s = await FB.fs.getDoc(ref());
      const remote = s.exists() && Array.isArray(s.data().favs) ? s.data().favs : [];
      const merged = [...new Set([...FAVAPI.get(), ...remote])].slice(0, 300);
      FAVAPI.set(merged);
      if (merged.length !== remote.length || !s.exists()) await push(true);
      if (dlg.open && !busy) view();
    } catch (e) { console.warn("sync", e) }
  }
  async function push(now) {
    if (!user || !FB || !window.FAVAPI) return;
    clearTimeout(pushT);
    const go = () => FB.fs.setDoc(ref(), { favs: FAVAPI.get().slice(0, 300), updated: FB.fs.serverTimestamp(), lang: LANG }).catch(e => console.warn("sync", e));
    if (now) return go();
    pushT = setTimeout(go, 800);
  }
  window.onFavChange = () => push(false);

  const ERR = c => ({ "auth/email-already-in-use": "acc_exists", "auth/weak-password": "acc_weak", "auth/requires-recent-login": "acc_relog" }[c] || "acc_err");
  async function act(fn) {
    if (busy) return; setBusy(true);
    try { try { await load() } catch (e) { setBusy(false); return msg(t("acc_load"), true) } await fn(); setBusy(false) }
    catch (e) { setBusy(false); if (e && e.code !== "auth/popup-closed-by-user" && e.code !== "auth/cancelled-popup-request") msg(t(ERR(e && e.code)), true); else msg("") }
  }

  dlg.addEventListener("click", e => {
    const b = e.target.closest("button,a"); if (!b) return;
    if (b.hasAttribute("data-x")) return close();
    if (b.hasAttribute("data-mode")) { mode = mode === "up" ? "in" : "up"; return view() }
    if (b.hasAttribute("data-google")) {
      wantNL = !!dlg.querySelector('[name="nl"]')?.checked;
      return act(async () => { const p = new FB.auth.GoogleAuthProvider(); p.setCustomParameters({ prompt: "select_account" }); await FB.auth.signInWithPopup(FB.A, p); view() });
    }
    if (b.hasAttribute("data-reset")) {
      const em = dlg.querySelector('[name="email"]').value.trim();
      if (!em) return msg(t("acc_mail_first"), true);
      return act(async () => { await FB.auth.sendPasswordResetEmail(FB.A, em); msg(t("acc_reset")) });
    }
    if (b.hasAttribute("data-show")) { close(); FAVAPI?.show(); return }
    if (b.hasAttribute("data-nl")) { wantNL = false; setTimeout(view, 300); return }
    if (b.hasAttribute("data-out")) return act(async () => { await FB.auth.signOut(FB.A); view() });
    if (b.hasAttribute("data-del")) {
      if (!confirm(t("acc_del_q"))) return;
      return act(async () => {
        await FB.fs.deleteDoc(ref());
        await FB.auth.deleteUser(user);
        view(); msg(t("acc_del_ok"));
      });
    }
  });
  dlg.addEventListener("submit", e => {
    e.preventDefault();
    const f = e.target, em = f.email.value.trim(), pw = f.pw.value;
    wantNL = f.nl.checked;
    if (mode === "up" && pw.length < 6) return msg(t("acc_weak"), true);
    act(async () => {
      if (mode === "up") {
        const c = await FB.auth.createUserWithEmailAndPassword(FB.A, em, pw);
        FB.auth.sendEmailVerification(c.user).catch(() => {});
        view(); msg(t("acc_verify"));
      } else { await FB.auth.signInWithEmailAndPassword(FB.A, em, pw); view() }
    });
  });

  // ---------- header button ----------
  function badge() { document.querySelectorAll("[data-acct]").forEach(b => { b.classList.toggle("on", !!user); b.setAttribute("aria-label", user ? (user.email || t("acc_btn")) : t("acc_btn")) }) }
  document.addEventListener("click", e => { const b = e.target.closest("[data-acct]"); if (b) { e.preventDefault(); document.getElementById("mnav")?.hidden === false && document.querySelector(".burger")?.click(); open() } });
  // ---------- shared helpers (vote, drop alert, install) ----------
  async function anyUser() {   // logged-in user, else an anonymous session (only for vote / drop alert)
    await load();
    if (FB.A.currentUser) return FB.A.currentUser;
    return (await FB.auth.signInAnonymously(FB.A)).user;
  }
  window.BKVOTE = async (w, s) => {
    try { const u = await anyUser(); await FB.fs.setDoc(FB.fs.doc(FB.D, "votes", w + "_" + u.uid), { w, s, t: FB.fs.serverTimestamp() }) }
    catch (e) { console.warn("vote", e) }
  };
  const toast = m => { const ts = document.getElementById("toast"); if (!ts) return alert(m); ts.textContent = m; ts.classList.add("on"); setTimeout(() => ts.classList.remove("on"), 3800) };
  const pushOn = () => { try { return localStorage.push === "1" } catch (e) { return false } };
  const pushUI = () => document.querySelectorAll("[data-push]").forEach(b => { const on = pushOn(); b.classList.toggle("on", on); b.textContent = t(on ? "push_on" : "push_btn"); b.setAttribute("aria-pressed", on) });
  const swReg = () => navigator.serviceWorker.register("/sw.js");
  async function pushToggle() {
    if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) return toast(t("push_unsup"));
    try {
      await load();
      const m = await import(CDN + "firebase-messaging.js");
      if (!(await m.isSupported())) return toast(t("push_unsup"));
      const msg = m.getMessaging(FB.app.getApp());
      if (pushOn()) {
        let tok = null; try { tok = localStorage.pushTok } catch (e) {}
        await m.deleteToken(msg).catch(() => {});
        if (tok) { await anyUser(); await FB.fs.deleteDoc(FB.fs.doc(FB.D, "push", tok)).catch(() => {}) }
        try { localStorage.removeItem("push"); localStorage.removeItem("pushTok") } catch (e) {}
        pushUI(); return toast(t("push_off"));
      }
      const perm = await Notification.requestPermission();
      if (perm !== "granted") return toast(t("push_denied"));
      const reg = await swReg(); await navigator.serviceWorker.ready;
      const tok = await m.getToken(msg, { vapidKey: VAPID, serviceWorkerRegistration: reg });
      if (!tok) return toast(t("push_err"));
      await anyUser();
      await FB.fs.setDoc(FB.fs.doc(FB.D, "push", tok), { lang: LANG, t: FB.fs.serverTimestamp() });
      try { localStorage.push = "1"; localStorage.pushTok = tok } catch (e) {}
      pushUI(); toast(t("push_ok")); window.gcEvent?.("push-on", 1);
    } catch (e) { console.warn("push", e); toast(t("push_err")) }
  }
  let installEv = null;
  addEventListener("beforeinstallprompt", e => { e.preventDefault(); installEv = e });
  addEventListener("appinstalled", () => { installEv = null; toast(t("app_done")); window.gcEvent?.("app-installed", 1) });
  async function install() {
    if (installEv) { installEv.prompt(); await installEv.userChoice.catch(() => {}); installEv = null; return }
    toast(/iPhone|iPad|iPod/.test(navigator.userAgent) ? t("app_ios") : t("app_other"));
  }
  document.addEventListener("click", e => {
    if (e.target.closest("[data-push]")) { e.preventDefault(); pushToggle() }
    else if (e.target.closest("[data-install]")) { e.preventDefault(); install() }
  });
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  if (standalone) document.querySelectorAll("[data-install]").forEach(x => x.hidden = true);
  if ("serviceWorker" in navigator && (standalone || pushOn())) swReg().catch(() => {});
  pushUI();

  if (location.hash === "#account") { history.replaceState(null, "", location.pathname + location.search); open() }
  else if (flag.get()) load().catch(() => {});
})();
