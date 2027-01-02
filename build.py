#!/usr/bin/env python3
"""Builds the multilingual BeeKBeats site into _site/.

Languages: EN at /, DE/FR/ES/IT/RU under /de/ /fr/ /es/ /it/ /ru/ (texts in i18n.py).
Per language:
  /                      home (from index.html)
  /beats/<slug>/         one page per RELEASED beat
  /type-beats/           artist overview
  /type-beats/<artist>/  one page per artist with released beats
  /<guide-slug>/         license guide
Plus beats.js, sitemap.xml (with hreflang alternates) and robots.txt.

Release time: 18:00 Europe/Berlin on the beat's date (field "d").
Runs on every push and daily via .github/workflows/pages.yml.
"""
import html, json, re, shutil, sys, unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import i18n as I
import articles as AR

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://beekbeats.de"
TZ = ZoneInfo("Europe/Berlin")
STATIC = ["impressum.html", "datenschutz.html", "legal.css", "hero.jpg", "og.jpg", "CNAME", "fonts", "covers", "account.js", "gc.js", "consent.js", "sw.js", "search.js", "icons", "dl", "kits", "pins", "1a052b191303d8e165ad68b44124e227.txt"]
RAW = {"a2", "a5", "nl_p", "deal_line"}  # UI keys that contain HTML on purpose
JSKEYS = ["leases_from", "b2g1", "mq_b4", "mq_codes", "mq_daily", "next_drop", "cover", "latest", "lease_from", "listen",
          "drops", "upcoming", "new", "soon", "play", "lease20", "none", "count", "l_store", "l_store2", "l_yt", "l_free",
          "l_all", "consent", "play_yt", "free_dl", "copied", "all_chip", "fav_add", "fav_chip", "fav_empty",
          "fav_copied", "fav_count", "fav_shared", "vote_btn", "vote_done", "vote_winner"]
IG = '<a href="https://www.instagram.com/beekbeats" target="_blank" rel="noopener" style="text-decoration:underline">@beekbeats</a>'

e = lambda s: html.escape(str(s), quote=True)


def slug(name):
    s = unicodedata.normalize("NFD", name.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def release(b):
    y, m, d = map(int, b["d"].split("-"))
    return datetime(y, m, d, 18, 0, tzinfo=TZ)


def fill(tpl, d):
    for k, v in d.items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    left = re.findall(r"\{\{[A-Za-z0-9_]+\}\}", tpl)
    assert not left, left[:5]
    return tpl


def ui(lang):
    u = I.UI[lang]
    out = {k: (v if k in RAW else e(v)) for k, v in u.items()}
    out["a5"] = u["a5"].replace("{ig}", IG)
    return out


def ld(obj):
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


# ---------- language plumbing ----------
LANGCSS = """
.srb{width:32px;height:32px;flex:none;display:grid;place-items:center;border-radius:50%;border:1px solid var(--line);background:none;color:var(--mu);cursor:pointer;margin-right:10px;transition:.2s;padding:0}
.srb:hover,.srb:focus-visible{color:#fff;border-color:var(--tx)}.srb svg{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round}
.srd{margin:9vh auto auto;width:min(640px,calc(100vw - 24px));max-height:78vh;padding:0;background:#121214;color:var(--tx);border:1px solid var(--line);border-radius:18px;box-shadow:0 30px 90px rgba(0,0,0,.7);overflow:hidden;flex-direction:column}
.srd[open]{display:flex}.srd::backdrop{background:rgba(0,0,0,.66);backdrop-filter:blur(4px)}
.srh{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid var(--line)}
.srh svg{width:19px;height:19px;stroke:var(--mu);fill:none;stroke-width:2.2;stroke-linecap:round;flex:none}
.srh input{flex:1;min-width:0;background:none;border:0;color:var(--tx);font:inherit;font-size:1.05rem;outline:none}
.srh input::-webkit-search-cancel-button{display:none}
.srx{background:none;border:1px solid var(--line);color:var(--mu);border-radius:8px;font:inherit;font-size:.72rem;font-weight:700;padding:4px 8px;cursor:pointer}.srx:hover{color:#fff;border-color:var(--tx)}
.srl{overflow-y:auto;padding:6px 8px 10px;overscroll-behavior:contain}
.srk{font-size:.66rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:var(--mu);padding:10px 10px 4px}
.sri{display:flex;align-items:center;gap:12px;padding:8px 10px;border-radius:12px;color:var(--tx);text-decoration:none}
.sri.on,.sri:hover{background:#1f1f23}.sri.on b{color:#fff}
.sri img,.sri i{width:44px;height:44px;border-radius:10px;object-fit:cover;flex:none;background:#1b1b1f;display:grid;place-items:center;font-size:1.25rem;font-style:normal}
.sri span{min-width:0;flex:1}.sri b{display:block;font-size:.95rem;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sri small{display:block;color:var(--mu);font-size:.78rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.sri em{font-style:normal;font-size:.62rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--ac);margin-right:6px}
.sri mark{background:none;color:var(--ac)}.sri::after{content:"→";color:var(--mu);font-weight:700;opacity:0;transition:.15s}.sri.on::after{opacity:1}
.srn{color:var(--mu);padding:20px 12px;font-size:.9rem}
.srf{border-top:1px solid var(--line);padding:9px 16px;font-size:.72rem;color:var(--mu)}
@media(max-width:640px){.srb{margin-left:auto;margin-right:8px}.srb~.lang{margin-left:0!important}.srd{margin-top:10px;max-height:calc(100dvh - 20px)}.srf{display:none}}
.acct{width:32px;height:32px;flex:none;display:grid;place-items:center;border-radius:50%;border:1px solid var(--line);background:none;color:var(--mu);cursor:pointer;margin-right:10px;position:relative;transition:.2s}
.acct:hover,.acct:focus-visible{color:#fff;border-color:var(--tx)}.acct svg{width:15px;height:15px;fill:none;stroke:currentColor;stroke-width:2}
.acct.on{color:#fff;border-color:var(--ac)}.acct.on::after{content:"";position:absolute;top:-1px;right:-1px;width:9px;height:9px;border-radius:50%;background:var(--ac);border:2px solid var(--bg,#0a0a0b)}
.acm{margin:auto;width:min(420px,calc(100vw - 28px));max-height:calc(100vh - 28px);overflow:auto;background:#121214;color:var(--tx);border:1px solid var(--line);border-radius:18px;padding:30px 26px 22px;box-shadow:0 30px 90px rgba(0,0,0,.7)}
.acm::backdrop{background:rgba(0,0,0,.66);backdrop-filter:blur(4px)}
.acm h3{font-family:Anton,'Oswald Cyr',Impact,sans-serif;font-weight:400;font-size:2rem;line-height:1.05;margin:.15em 0 .3em;letter-spacing:.01em;word-break:break-word}
.acm .acs{color:var(--mu);font-size:.92rem;margin:0 0 18px}.acm .acw{width:100%;justify-content:center;margin-top:10px;display:flex;align-items:center;gap:10px;box-sizing:border-box}
.acm .acg{background:#fff;color:#111;border-color:#fff}.acm .acg svg{width:18px;height:18px}
.acx{position:absolute;top:12px;right:14px;background:none;border:0;color:var(--mu);font-size:1.7rem;cursor:pointer;line-height:1}.acx:hover{color:#fff}
.acor{display:flex;align-items:center;gap:10px;color:var(--mu);font-size:.78rem;margin:16px 0 6px;text-transform:uppercase;letter-spacing:.1em}.acor::before,.acor::after{content:"";flex:1;height:1px;background:var(--line)}
.acl{display:block;margin-top:10px}.acl span{display:block;font-size:.78rem;font-weight:700;color:var(--mu);margin-bottom:5px}
.acl input{width:100%;box-sizing:border-box;background:#0b0b0c;border:1px solid var(--line);border-radius:10px;color:var(--tx);padding:.75em .9em;font:inherit}.acl input:focus{outline:none;border-color:var(--ac)}
.acc{display:flex;gap:10px;align-items:flex-start;margin:14px 0 4px;font-size:.85rem;color:var(--tx);cursor:pointer}.acc input{margin-top:3px;accent-color:var(--ac);width:16px;height:16px;flex:none}
.acrow{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-top:14px}.aclink{background:none;border:0;padding:0;color:var(--mu);font:inherit;font-size:.84rem;text-decoration:underline;cursor:pointer}.aclink:hover{color:#fff}.acdel:hover{color:#ff6b6b}
.acmsg{min-height:1.2em;font-size:.85rem;margin:12px 0 0;color:#8fe3a1}.acmsg.bad{color:#ff7b7b}.acp{font-size:.74rem;color:var(--mu);margin:10px 0 0}.acp a{text-decoration:underline}
@media(max-width:640px){.acct{margin-right:0}}@media(max-width:420px){.hd>.btn.red.sm{display:none}}
.lang{position:relative;margin-right:10px}
.lang summary{list-style:none;cursor:pointer;height:32px;padding:0 11px;border:1px solid var(--line);border-radius:999px;display:flex;align-items:center;gap:6px;font-size:.78rem;font-weight:700;color:var(--mu);user-select:none}
.lang summary::-webkit-details-marker{display:none}
.lang summary:hover,.lang[open] summary,.lang summary:focus-visible{color:#fff;border-color:var(--tx)}
.lang summary svg{width:14px;height:14px;fill:none;stroke:currentColor;stroke-width:2}
.lm{position:absolute;right:0;top:40px;background:#141416;border:1px solid var(--line);border-radius:14px;padding:6px;min-width:170px;display:grid;box-shadow:0 20px 50px rgba(0,0,0,.6);z-index:60}
.lm a{padding:9px 12px;border-radius:9px;font-size:.88rem;display:flex;justify-content:space-between;gap:14px;color:var(--tx)}
.lm a:hover,.lm a:focus-visible{background:#1f1f23}.lm a small{color:var(--mu);font-weight:700}.lm a[aria-current] {color:var(--ac)}
.sug{position:fixed;left:18px;bottom:18px;z-index:110;display:flex;align-items:center;gap:4px;background:#141416;border:1px solid var(--line);border-radius:999px;padding:4px 4px 4px 16px;box-shadow:0 14px 40px rgba(0,0,0,.55);font-size:.85rem;font-weight:700;max-width:calc(100vw - 36px)}
.sug[hidden]{display:none}
@media(max-width:640px){.lang{margin-left:auto;margin-right:8px}.hd .lang~.btn{margin-left:0}}
.burger{display:none;width:40px;height:40px;border:1px solid var(--line);border-radius:12px;background:transparent;flex-direction:column;justify-content:center;align-items:center;gap:5px;cursor:pointer;margin-left:10px;padding:0;flex-shrink:0}
.burger span{display:block;width:18px;height:2px;border-radius:2px;background:var(--tx);transition:transform .25s,opacity .25s}
.burger[aria-expanded=true] span:nth-child(1){transform:translateY(7px) rotate(45deg)}.burger[aria-expanded=true] span:nth-child(2){opacity:0}.burger[aria-expanded=true] span:nth-child(3){transform:translateY(-7px) rotate(-45deg)}
.burger:focus-visible{outline:2px solid #fff;outline-offset:2px}
.mnav{position:fixed;inset:0;z-index:45;background:rgba(10,10,11,.97);backdrop-filter:blur(10px);padding:130px 26px 40px;overflow-y:auto}
.mnav[hidden]{display:none}.mnav nav{display:block!important;margin:0 auto;max-width:560px}
.mnav a{display:flex;justify-content:space-between;align-items:center;font:400 2.1rem/1.1 Anton,Impact,sans-serif;text-transform:uppercase;padding:14px 0;border-bottom:1px solid var(--line);color:var(--tx)}
.mnav a::after{content:"→";font:700 1.1rem Mont,sans-serif;color:var(--ac)}.mnav a:hover,.mnav a:focus-visible{color:var(--ac)}
.mnav a.sub{font:700 1rem Mont,sans-serif;text-transform:none;color:var(--mu)}
body.mopen{overflow:hidden}
@media(min-width:641px){.mnav{padding-top:110px}}
@media(max-width:640px){.hd{column-gap:8px!important}.lang{margin-right:0!important}.burger{margin-left:2px}.logo{font-size:1.45rem!important}}
[id]{scroll-margin-top:84px}@media(max-width:640px){[id]{scroll-margin-top:118px}}
.acards{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:16px}
.acard{position:relative;display:block;border-radius:18px;overflow:hidden;border:1px solid var(--line);background:#121214;transition:transform .35s cubic-bezier(.2,.7,0,1),border-color .25s}
.acard:hover{transform:translateY(-4px);border-color:var(--c)}
.coll{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;aspect-ratio:1;gap:2px;background:#0a0a0b}
.coll img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .8s cubic-bezier(.2,.7,0,1)}
.acard:hover .coll img{transform:scale(1.06)}
.coll.n1 img{grid-area:1/1/3/3}.coll.n2 img{grid-row:1/3}.coll.n3 img:first-child{grid-row:1/3}
.acard::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,transparent 35%,rgba(10,10,11,.25) 55%,rgba(10,10,11,.95)),linear-gradient(135deg,var(--c) 0%,transparent 60%);mix-blend-mode:normal;opacity:.9;pointer-events:none}
.acard::before{content:"";position:absolute;inset:0;background:var(--c);mix-blend-mode:color;opacity:.35;z-index:1;pointer-events:none;transition:opacity .4s}
.acard:hover::before{opacity:.15}
.acard .al{position:absolute;left:16px;right:16px;bottom:14px;z-index:2}
.acard .al b{display:block;font:400 1.9rem/1 Anton,Impact,sans-serif;text-transform:uppercase;color:#fff;text-shadow:0 2px 20px rgba(0,0,0,.6)}
.acard .al span{font-size:.8rem;font-weight:700;color:var(--c);filter:brightness(1.35)}
.sug a{color:var(--tx)}.sug a:hover{color:var(--ac)}.sug button{background:none;border:0;color:var(--mu);font-size:1.3rem;width:34px;height:34px;cursor:pointer}
"""
GLOBE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>'


def hreflang(paths):
    out = [f'<link rel="alternate" hreflang="{l}" href="{SITE}{paths[l]}">' for l in I.LANGS]
    out.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{paths["en"]}">')
    return "\n".join(out)


def langsw(lang, paths):
    links = "".join(
        f'<a href="{paths[l]}" hreflang="{l}" lang="{l}" data-lang="{l}"{" aria-current=\"true\"" if l == lang else ""}>'
        f'{I.NAME[l]}<small>{l.upper()}</small></a>' for l in I.LANGS)
    return (f'<details class="lang"><summary aria-label="{e(I.UI[lang]["language"])}">{GLOBE}{lang.upper()}</summary>'
            f'<div class="lm">{links}</div></details>')


def suggest(lang, paths):
    data = {l: [I.UI[l]["suggest"], paths[l]] for l in I.LANGS if l != lang}
    return ('<div class="sug" id="sug" hidden><a id="suga" href="#"></a>'
            '<button type="button" id="sugx" aria-label="×">×</button></div>\n<script>\n{'
            f'const CUR="{lang}",ALT={json.dumps(data, ensure_ascii=False)};'
            "const st=k=>{try{return localStorage.getItem(k)}catch(e){return null}},sv=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};"
            "document.querySelectorAll('.lm a[data-lang]').forEach(a=>a.addEventListener('click',()=>sv('lang',a.dataset.lang)));"
            "document.addEventListener('click',ev=>{document.querySelectorAll('details.lang[open]').forEach(d=>{if(!d.contains(ev.target))d.open=false})});"
            "document.addEventListener('keydown',ev=>{if(ev.key==='Escape')document.querySelectorAll('details.lang[open]').forEach(d=>d.open=false)});"
            "if(!st('lang')&&!st('sugx')){const w=(navigator.languages||[navigator.language||'']).map(x=>String(x).slice(0,2).toLowerCase());"
            "const m=w.find(x=>x===CUR||ALT[x]);if(m&&m!==CUR){const s=document.getElementById('sug'),a=document.getElementById('suga');"
            "a.textContent='🌐 '+ALT[m][0];a.href=ALT[m][1];a.lang=m;a.onclick=()=>sv('lang',m);s.hidden=false;"
            "document.getElementById('sugx').onclick=()=>{s.hidden=true;sv('sugx','1')}}}"
            "}\n</script>")


SEARCH_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4.2-4.2"/></svg>'


def srch_btn(lang):
    t = I.SRCH[lang]["btn"]
    return (f'<button class="srb" type="button" data-search aria-label="{e(t)}" title="{e(t)} ( / )" aria-haspopup="dialog">{SEARCH_ICON}</button>')


KW = {  # language-independent keywords (all 6 languages mixed) for the info entries of the search
    "lic": "license licence lizenz lizenzen licencia licenza лицензия price prices preis preise kosten cost prix precio prezzo цена lease leasen "
           "mp3 wav stems unlimited basic premium exclusive exklusiv exclusif exclusivo esclusiva эксклюзив buy kaufen acheter comprar comprare купить rights rechte streams",
    "deal": "deal deals discount rabatt angebot sale coupon code codes gutschein promo reduction descuento sconto скидка промокод buy 2 get 1 free "
            "bundle bulk mengenrabatt welcome25 yt10 insta10 tiktok10 offer oferta offerta",
    "custom": "custom individuell eigener auftrag personalisiert exclusive made to order sur mesure personnalise personalizado medida misura personalizzato "
              "на заказ produce produzieren commission anfrage request",
    "shop": "shop store laden boutique tienda negozio магазин player cart warenkorb",
    "links": "links social socials youtube instagram tiktok soundcloud audiomack bandlab beatstars airbit follow folgen kanal channel",
    "kit": "free gratis kostenlos kostenloses drum kit drumkit sounds samples sample pack 808 kicks snares hihats newsletter email mail gratuit gratuito "
           "бесплатно семплы download 25 rabatt",
    "guide": "license guide lizenz erklart explained faq questions fragen rights rechte contract vertrag guia guida гайд вопросы",
    "hub": "guides ratgeber tips tipps how to anleitung blog artikel articles",
    "vote": "vote voting abstimmen beat der woche beat of the week voter votar votare голосование",
    "acct": "login log in anmelden konto account register registrieren favorites favoriten merkliste wishlist sign in connexion sesion accedi вход аккаунт",
    "artists": "artists artist type beats kunstler rapper artistes artistas artisti артисты",
    "contact": "contact kontakt impressum email mail info imprint mentions legales contacto contatto контакт datenschutz privacy",
}
TEMPO = {"slow": "slow langsam chill lent lento медленный", "mid": "mid medium mittel moderato",
         "fast": "fast schnell rapide rapido veloce быстрый uptempo hype"}


def search_index(lang, live, artists, guide_path):
    u, U, S, lp = ui(lang), I.UI[lang], I.SRCH[lang], I.PREFIX[lang]
    strip = lambda x: re.sub(r"<[^>]+>", "", x)
    out = []
    for b in live:  # newest first
        tempo = TEMPO["slow"] if b["bpm"] < 100 else TEMPO["mid"] if b["bpm"] < 140 else TEMPO["fast"]
        w = " ".join([b["a"], b["t"], b["s"], tempo] + [I.SOUND[b["n"]][l] for l in I.LANGS[1:]] + [I.key(l, b["k"]) for l in I.LANGS])
        out.append(dict(k="beat", t=b["n"], s=f'{b["a"]} Type Beat · {b["bpm"]} BPM · {I.key(lang, b["k"])}',
                        u=f'{lp}/beats/{slug(b["n"])}/', i="/" + b["c"], w=w, b=b["bpm"]))
    for a in artists:
        mine = [b for b in live if b["a"] == a]
        out.append(dict(k="artist", t=f"{a} Type Beats", s=nbeats(lang, len(mine)), u=f"{lp}/type-beats/{slug(a)}/",
                        i="/" + mine[0]["c"], w=" ".join({b["t"] for b in mine})))
    for t in sorted({b["t"] for b in live}):
        mine = [b for b in live if b["t"] == t]
        out.append(dict(k="style", t=t, s=nbeats(lang, len(mine)) + " · " + ", ".join(sorted({b["a"] for b in mine}))[:60],
                        u=f"{lp}/?t={quote(t)}#beats", ic="🎚️", w=""))
    h = lp + "/"
    info = [("kit", strip(u["nl_menu"]).replace("📩", "").strip(), "Drum Kit · Newsletter", "https://eepurl.com/jAlXQtTiEg", "🎁"),
            ("lic", strip(u["nav_licenses"]), "Basic $20 · Premium $40 · Unlimited $99", h + "#licenses", "📜"),
            ("deal", strip(u["nav_deals"]), strip(U["b2g1"]) + " · Codes", h + "#deals", "🏷️"),
            ("custom", strip(u["nav_custom"]), strip(U["custom_p"])[:70], h + "#custom", "🎛️"),
            ("shop", strip(u["nav_shop"]), "Beat Store", h + "#shop", "🛒"),
            ("vote", strip(U["vote_h"]), strip(U["vote_p"])[:70], h + "#vote", "🗳️"),
            ("acct", strip(U["acc_in"]) + " / " + strip(U["acc_up"]), "♥", h + "#account", "👤"),
            ("artists", strip(U["hub_h"]), ", ".join(artists[:4]), f"{lp}/type-beats/", "🎤"),
            ("links", strip(u["nav_links"]), "YouTube · Instagram · TikTok · SoundCloud", h + "#links", "🔗"),
            ("contact", S["contact"], "info@beekbeats.de", "/impressum.html", "✉️")]
    for key, t, sub, url, ic in info:
        out.append(dict(k="page", t=t, s=sub, u=url, ic=ic, w=KW[key]))
    out.append(dict(k="guide", t=strip(U["g_h"]), s=strip(U["g_desc"])[:80], u=guide_path, ic="📖", w=KW["guide"]))
    out.append(dict(k="guide", t=AR.HUB["h"][lang], s=AR.HUB["p"][lang][:80], u=f"{lp}/{AR.HUB['slug'][lang]}/", ic="📚", w=KW["hub"]))
    for a in AR.ARTICLES:
        out.append(dict(k="guide", t=a["h"][lang], s=a["desc"][lang][:80], u=f"{lp}/{AR.HUB['slug'][lang]}/{a['slug'][lang]}/", ic="📖",
                        w=" ".join(a["h"][l] + " " + a["desc"][l] for l in I.LANGS)))
    quick = [0, 1, 2] if len(live) >= 3 else list(range(len(live)))
    nb = len(live)
    quick += [nb + len(artists) + len({b["t"] for b in live}) + i for i in (0, 1, 2)]  # kit, licenses, deals
    quick += [nb + i for i in range(min(3, len(artists)))]
    labels = {k: S[k] for k in S if k.startswith("k_")}
    labels.update(ph=S["ph"], none=S["none"], quick=S["quick"], res=S["res"], hint=S["hint"], btn=S["btn"])
    return {"l": labels, "q": quick, "e": out}


def burger(lang):
    return (f'<button class="burger" id="burger" type="button" aria-label="{e(I.UI[lang]["menu"])}" aria-expanded="false" '
            'aria-controls="mnav"><span></span><span></span><span></span></button>')


def mnav(lang, home):
    u, lp = ui(lang), I.PREFIX[lang]
    h = "" if home else lp + "/"
    items = [("🔎 " + I.SRCH[lang]["btn"], "#search", "search"), (u["nav_beats"], h + "#beats", ""), (u["nav_shop"], h + "#shop", ""), (u["nav_artists"], lp + "/type-beats/", ""),
             (u["nav_licenses"], h + "#licenses", ""), (u["nav_deals"], h + "#deals", ""),
             (u["nav_custom"], h + "#custom", ""), (u["nav_links"], h + "#links", ""),
             (u["g_h"], f"{lp}/{I.GUIDE[lang]}/", "sub"), ("📖 " + AR.HUB["nav"][lang], f"{lp}/{AR.HUB['slug'][lang]}/", "sub"), (u["nl_menu"], "https://eepurl.com/jAlXQtTiEg", "sub"),
             ("👤 " + u["acc_in"] + " / " + u["acc_up"], h + "#account", "acct")]
    if home:
        items += [(u["app_install"], "#app", "install"), (u["push_btn"], "#push", "push")]
    links = "".join(f'<a href="{href}"{" class=\"sub\"" if c and c != "search" else ""}{" data-acct" if c == "acct" and home else ""}{" data-install" if c == "install" else ""}{" data-push" if c == "push" else ""}{" data-search" if c == "search" else ""}'
                    f'{" target=\"_blank\" rel=\"noopener\"" if href.startswith("http") else ""}>{t}</a>' for t, href, c in items)
    return (f'<div class="mnav" id="mnav" hidden><nav aria-label="{e(I.UI[lang]["menu"])}">{links}</nav></div>\n<script>\n{{'
            "const b=document.getElementById('burger'),m=document.getElementById('mnav');"
            "const set=o=>{m.hidden=!o;b.setAttribute('aria-expanded',o);document.body.classList.toggle('mopen',o)};"
            "b.addEventListener('click',()=>set(m.hidden));m.addEventListener('click',ev=>{if(ev.target.closest('a')||ev.target===m)set(false)});"
            "addEventListener('keydown',ev=>{if(ev.key==='Escape'&&!m.hidden){set(false);b.focus()}});"
            "}\n</script>")


def lic_cards(lang, href, buy=False):
    u = ui(lang)
    cards = [("Basic", "$20", "MP3", [u["rec"], u["c2000"], u["s500"], u["v1"], u["live_p"], u["radio2"]], [], False),
             ("Premium · WAV", "$40", "WAV + MP3", [u["rec"], u["c3000"], u["s500"], u["v1"], u["live_p"], u["radio2"]], [], True),
             ("Unlimited", "$99", "WAV + MP3", [u["rec"], u["c_unl"], u["s_unl"], u["v_unl"], u["live_np"]], [u["no_radio"]], False)]
    out = []
    for name, pr, fm, yes, no, hot in cards:
        label = f'{u["buy"]} {name.split(" ·")[0]}' if buy else u["choose"]
        lis = "".join(f"<li>{x}</li>" for x in yes) + "".join(f'<li class="no">{x}</li>' for x in no)
        out.append(f'<div class="lc{" hot" if hot else ""}"><div class="kicker">{name}</div><div class="pr">{pr}</div>'
                   f'<div class="fm">{fm}</div><ul>{lis}</ul><a class="btn{" red" if hot else ""}" href="{href}" '
                   f'target="_blank" rel="noopener">{label}</a></div>')
    return "\n    " + "\n    ".join(out)


def faq_html(lang):
    u = ui(lang)
    return '<div class="faq">' + "".join(
        f"<details><summary>{u[f'q{i}']}</summary><p>{u[f'a{i}']}</p></details>" for i in range(1, 7)) + "</div>"


def faq_ld(lang):
    u = I.UI[lang]
    strip = lambda s: re.sub(r"<[^>]+>", "", s.replace("{ig}", "@beekbeats"))
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": u[f"q{i}"], "acceptedAnswer": {"@type": "Answer", "text": strip(u[f"a{i}"])}}
        for i in range(1, 7)]}


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(items)]}


def crumbs_html(items):
    parts = [f'<a href="{p}">{e(n)}</a>' for n, p in items[:-1]] + [e(items[-1][0])]
    return '<nav class="crumb" aria-label="Breadcrumb">' + " / ".join(parts) + "</nav>"


ORG = {"@type": "MusicGroup", "@id": SITE + "/#beekbeats", "name": "BeeKBeats", "alternateName": "Prod. BeeK",
       "url": SITE + "/", "genre": ["Hip-Hop", "Trap"], "image": SITE + "/og.jpg",
       "sameAs": ["https://www.youtube.com/@beekbeats", "https://www.instagram.com/beekbeats",
                  "https://www.tiktok.com/@beekbeats", "https://soundcloud.com/beekbeatsofficial",
                  "https://www.beatstars.com/beekbeats", "https://airbit.com/beekbeatsofficial",
                  "https://audiomack.com/beekbeats", "https://www.bandlab.com/beekbeats", "https://linktr.ee/BeeKBeats"]}


ACOLOR = {"Juice WRLD": "#e14646", "The Weeknd": "#d11a3a", "Drake": "#3d6df2", "Playboi Carti": "#ff2a6d",
          "Don Toliver": "#ff9f1c", "21 Savage": "#8d96a3", "Post Malone": "#f2c14e", "Travis Scott": "#c07a3f",
          "Gunna": "#2ec4b6", "Future": "#8b3fd9", "Lil Peep": "#ff70a6"}


def nbeats(lang, c):
    return I.UI[lang]["beats_1"] if c == 1 else I.UI[lang]["beats_n"].format(c=c)


def acard(lang, a, mine):
    imgs = "".join(f'<img width="640" height="640" loading="lazy" src="/{e(b["c"])}" alt="">' for b in mine[:4])
    n = min(len(mine), 4)
    return (f'<a class="acard" href="{I.PREFIX[lang]}/type-beats/{slug(a)}/" style="--c:{ACOLOR.get(a, "#e14646")}">'
            f'<div class="coll n{n}">{imgs}</div><div class="al"><b>{e(a)}</b>'
            f'<span>{e(nbeats(lang, len(mine)))} · Type Beats</span></div></a>')


def card(lang, b):
    lp = I.PREFIX[lang]
    return (f'<a class="mc" href="{lp}/beats/{slug(b["n"])}/"><img width="640" height="640" loading="lazy" src="/{e(b["c"])}" '
            f'alt="{e(b["n"])} – {e(b["a"])} type beat {e(I.UI[lang]["cover"])}"><b>{e(b["n"])}</b>'
            f'<span>{e(b["a"])} Type Beat</span><span class="lk">{b["bpm"]} BPM · {e(I.key(lang, b["k"]))}</span></a>')


def main():
    now = datetime.now(TZ)
    beats = json.loads((ROOT / "beats.json").read_text())
    # Pages for a beat are built up to 2 h before its 18:00 release: GitHub often starts the scheduled 18:05 build
    # 30-60 min late, so the 17:05 build already creates them (the home page still unlocks beats by the clock).
    cut = now + timedelta(hours=2)
    live = sorted([b for b in beats if release(b) <= cut], key=release, reverse=True)
    soon = [b for b in beats if release(b) > cut]
    artists = sorted({b["a"] for b in live}, key=lambda a: (-sum(b["a"] == a for b in live), a))
    for b in beats:
        assert b["n"] in I.SOUND, f'missing translation for {b["n"]}'
        assert b["a"] in I.ARTIST, f'missing artist text for {b["a"]}'

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for f in STATIC:
        p = ROOT / f
        if p.is_dir():
            shutil.copytree(p, OUT / f)
        elif p.exists():
            shutil.copy2(p, OUT / f)
    (OUT / ".nojekyll").write_text("")
    potw = json.loads((ROOT / "potw.json").read_text()) if (ROOT / "potw.json").exists() else None
    (OUT / "beats.js").write_text("window.BEATS=" + json.dumps(beats, ensure_ascii=False) + ";\nwindow.POTW=" + json.dumps(potw, ensure_ascii=False) + ";\n")

    index_tpl = (ROOT / "index.html").read_text()
    base = (ROOT / "base.html").read_text()
    sitemap = []  # (paths dict, lastmod, changefreq, priority)

    def P(path):  # same path in every language
        return {l: I.PREFIX[l] + path for l in I.LANGS}

    def write(path, text):
        d = OUT / path.lstrip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(text)

    for lang in I.LANGS:
        lp, u, U = I.PREFIX[lang], ui(lang), I.UI[lang]
        guide_paths = {l: f"{I.PREFIX[l]}/{I.GUIDE[l]}/" for l in I.LANGS}

        # ---- home ----
        paths = P("/")
        chips = "".join(f'<a href="{lp}/type-beats/{slug(a)}/">{e(a)}<small>{e(U["beats_n"].format(c=sum(b["a"] == a for b in live)))}</small></a>' for a in artists)
        artist_section = (f'<section id="artists" style="padding-top:40px"><div class="wrap">\n  <div class="sh rv"><div><div class="kicker">{u["artists_kicker"]}</div>'
                          f'<h2 class="display">{u["artists_h"]}</h2></div><a class="btn sm" href="{lp}/type-beats/">{u["artists_all"]}</a></div>\n'
                          f'  <div class="acards">{"".join(acard(lang, a, [b for b in live if b["a"] == a]) for a in artists)}</div>\n</div></section>')
        home_ld = {"@context": "https://schema.org", "@graph": [
            ORG, {"@type": "WebSite", "@id": SITE + "/#site", "name": "BeeKBeats", "url": SITE + "/",
                  "inLanguage": lang, "publisher": {"@id": ORG["@id"]}},
            {"@type": "ItemList", "name": U["all_beats"], "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": f'{SITE}{lp}/beats/{slug(b["n"])}/', "name": b["n"]}
                for i, b in enumerate(live[:20])]}]}
        d = dict(u)
        d.update(LOCALE=I.LOCALE[lang], CANON=SITE + paths[lang], HREFLANG=hreflang(paths), LD=ld(home_ld),
                 LANGSW=langsw(lang, paths), SUGGEST=suggest(lang, paths), LANGCSS=LANGCSS,
                 TJS=json.dumps(dict({k: U[k] for k in JSKEYS}, keys={x["k"]: I.key(lang, x["k"]) for x in beats}, sound={} if lang == "en" else {x["n"]: I.SOUND[x["n"]][lang] for x in beats}), ensure_ascii=False).replace("</", "<\\/"),
                 TAJS=json.dumps({k: U[k] for k in I.ACC["en"]}, ensure_ascii=False).replace("</", "<\\/"),
                 LP=lp, JSLOC=I.JSLOCALE[lang], GUIDE_URL=guide_paths[lang],
                 GUIDES_URL=f"{lp}/{AR.HUB['slug'][lang]}/", GUIDES_NAV=AR.HUB["nav"][lang],
                 LIC_CARDS=lic_cards(lang, "https://www.beatstars.com/beekbeats/tracks"), ARTIST_SECTION=artist_section,
                 BURGER=burger(lang), MNAV=mnav(lang, True), SRCH=srch_btn(lang))
        home = fill(index_tpl, d)
        write(paths[lang], home)
        if lang == "en":
            sitemap.append((paths, now.date().isoformat(), "daily", "1.0"))
        (OUT / f"search-{lang}.json").write_text(json.dumps(search_index(lang, live, artists, guide_paths[lang]), ensure_ascii=False, separators=(",", ":")))
        soc = re.search(r'<div class="soc">.*?</div>', home, re.S).group(0)

        def page(paths, title, desc, ld_graph, body, img=SITE + "/og.jpg", ogtype="website", scripts=""):
            return fill(base, dict(
                LANG=lang, TITLE=e(title), DESC=e(desc), CANON=SITE + paths[lang], HREFLANG=hreflang(paths), IMG=img,
                OGTYPE=ogtype, LOCALE=I.LOCALE[lang], LD=ld({"@context": "https://schema.org", "@graph": ld_graph}),
                LANGCSS=LANGCSS, HOME=lp + "/", SOC=soc, LANGSW=langsw(lang, paths), SUGGEST=suggest(lang, paths),
                BODY=body, SCRIPTS=scripts, BURGER=burger(lang), MNAV=mnav(lang, False), SRCH=srch_btn(lang)))

        hub = (U["hub_h"], f"{lp}/type-beats/")

        # ---- beat pages ----
        for b in live:
            s = slug(b["n"])
            paths = P(f"/beats/{s}/")
            k = I.key(lang, b["k"])
            sound = b["s"] if lang == "en" else I.SOUND[b["n"]][lang]
            f = dict(n=b["n"], a=b["a"], t=b["t"], bpm=b["bpm"], k=k, s=sound)
            title = U["bt_title"].format(**f)
            desc = U["bt_desc"].format(**f)
            use = U["bt_use_slow"] if b["bpm"] < 100 else U["bt_use_mid"] if b["bpm"] < 140 else U["bt_use_fast"]
            others = [o for o in live if o is not b]
            same = [o for o in others if o["a"] == b["a"]]
            more = (same + [o for o in others if o not in same])[:4]
            crumbs = [(U["home"], lp + "/"), (f'{b["a"]} Type Beats', f"{lp}/type-beats/{slug(b['a'])}/"), (b["n"], paths[lang])]
            dt = I.date(lang, release(b))
            body = f'''  {crumbs_html(crumbs)}
  <div class="top">
    <div class="art"><img width="640" height="640" src="/{e(b["c"])}" alt="{e(b["n"])} – {e(b["a"])} type beat {e(U["cover"])}"></div>
    <div>
      <div class="kicker">{e(b["a"])} Type Beat · {u["released"]} {e(dt)}</div>
      <h1 class="display">{e(b["n"])}</h1>
      <div class="meta"><span class="pill r">{e(b["t"])}</span><span class="pill">{b["bpm"]} BPM</span><span class="pill">{e(k)}</span><span class="pill">Prod. BeeK</span></div>
      <p>{e(sound)}</p>
      <div class="row"><a class="btn red" href="{e(b["u"])}" target="_blank" rel="noopener">{u["lease_from"]}</a><a class="btn" href="{e(b["u"])}" target="_blank" rel="noopener" data-gc="free/{slug(b["n"])}">{u["free_tagged"]}</a><button class="btn" type="button" data-share="{SITE}{paths[lang]}" data-share-title="{e(b["n"])} – {e(b["a"])} Type Beat (Prod. BeeK)" data-copied="{e(I.SRCH[lang]["copied"])}" data-gc="share-{s}">↗ {e(I.SRCH[lang]["share"])}</button></div>
      <div class="player" id="pl"><div class="ph"><div class="kicker">{u["listen_k"]}</div><p>{u["consent"]} <a href="/datenschutz.html" style="text-decoration:underline">Datenschutz</a></p><button class="btn" id="play" type="button" data-gc="play-page-{s}">{u["play_yt"]}</button></div></div>
    </div>
  </div>

  <section>
    <div class="kicker">{u["about_beat"]}</div><h2 class="display">{e(b["n"])}</h2>
    <div class="prose"><p>{e(U["bt_p1"].format(**f))} {e(sound)}</p><p>{e(I.ARTIST[b["a"]][lang])} {e(use)}</p><p>{e(U["bt_lic"].format(**f))}</p>
    <p><a href="{lp}/type-beats/{slug(b["a"])}/" style="text-decoration:underline;color:var(--tx)">{e(b["a"])} Type Beats →</a> · <a href="{guide_paths[lang]}" style="text-decoration:underline;color:var(--tx)">{u["guide_link"]}</a></p></div>
  </section>

  <section>
    <div class="kicker">{u["licenses"]}</div><h2 class="display">{e(U["lease_x"].format(n=b["n"]))}</h2>
    <div class="lic">{lic_cards(lang, e(b["u"]), buy=True)}
    </div>
    <p class="deal">{u["deal_line"]}</p>
  </section>

  <section>
    <div class="kicker">{u["keep_listening"]}</div><h2 class="display">{u["more_beats"]}</h2>
    <div class="more">{"".join(card(lang, o) for o in more)}</div>
    <div class="row"><a class="btn" href="{lp}/#beats">{u["all_beats_btn"]}</a><a class="btn" href="https://eepurl.com/jAlXQtTiEg" target="_blank" rel="noopener">{u["nl_short"]}</a></div>
  </section>'''
            script = ('<script>\n{\n  const yt = ' + json.dumps(b["yt"]) + ''';
  document.getElementById('play').addEventListener('click', () => {
    try { sessionStorage.yt = '1'; } catch (e) {}
    document.getElementById('pl').innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + encodeURIComponent(yt) + '?autoplay=1&rel=0" allow="autoplay;encrypted-media;picture-in-picture" allowfullscreen title="Player"></iframe>';
  });
}
</script>''')
            graph = [
                {"@type": "MusicRecording", "name": f'{b["n"]} ({b["a"]} Type Beat)', "byArtist": {"@id": ORG["@id"]},
                 "genre": b["t"], "datePublished": b["d"], "image": f'{SITE}/{b["c"]}', "url": SITE + paths[lang],
                 "description": desc, "inLanguage": lang,
                 "offers": {"@type": "Offer", "price": "20.00", "priceCurrency": "USD", "url": b["u"],
                            "availability": "https://schema.org/InStock"}},
                {"@type": "VideoObject", "name": f'{b["n"]} – {b["a"]} Type Beat (Prod. BeeK)', "description": desc,
                 "thumbnailUrl": f'https://i.ytimg.com/vi/{b["yt"]}/hqdefault.jpg',
                 "uploadDate": release(b).isoformat(), "embedUrl": f'https://www.youtube.com/embed/{b["yt"]}',
                 "url": f'https://www.youtube.com/watch?v={b["yt"]}'},
                crumbs_ld(crumbs), ORG]
            write(paths[lang], page(paths, title + " | BeeKBeats", desc, graph, body, img=f'{SITE}/{b["c"]}',
                                    ogtype="music.song", scripts=script))
            if lang == "en":
                sitemap.append((paths, b["d"], "monthly", "0.8"))

        # ---- artist pages ----
        for a in artists:
            mine = [b for b in live if b["a"] == a]
            up = sum(b["a"] == a for b in soon)
            paths = P(f"/type-beats/{slug(a)}/")
            crumbs = [(U["home"], lp + "/"), hub, (f"{a} Type Beats", paths[lang])]
            chips2 = "".join(f'<a href="{lp}/type-beats/{slug(x)}/">{e(x)}</a>' for x in artists if x != a)
            body = f'''  {crumbs_html(crumbs)}
  <section style="padding-top:26px">
    <div class="kicker">Type Beats · Prod. BeeK</div><h1 class="display">{e(U["ar_h"].format(a=a))}</h1>
    <div class="intro prose"><p>{e(I.ARTIST[a][lang])}</p><p>{e(U["ar_more"].format(a=a))}</p></div>
    <div class="more">{"".join(card(lang, b) for b in mine)}</div>
    {f'<p class="deal">{e(U["ar_upcoming"].format(c=up, a=a))}</p>' if up else ""}
  </section>
  <section>
    <div class="kicker">{u["artists_kicker"]}</div><h2 class="display">{u["artists_h"]}</h2>
    <div class="acards">{"".join(acard(lang, x, [b for b in live if b["a"] == x]) for x in artists if x != a)}</div>
    <div class="row"><a class="btn" href="{lp}/#beats">{u["all_beats_btn"]}</a><a class="btn" href="{guide_paths[lang]}">{u["guide_link"]}</a></div>
  </section>'''
            graph = [{"@type": "CollectionPage", "name": U["ar_h"].format(a=a), "url": SITE + paths[lang], "inLanguage": lang,
                      "mainEntity": {"@type": "ItemList", "itemListElement": [
                          {"@type": "ListItem", "position": i + 1, "url": f'{SITE}{lp}/beats/{slug(b["n"])}/', "name": b["n"]}
                          for i, b in enumerate(mine)]}}, crumbs_ld(crumbs), ORG]
            write(paths[lang], page(paths, U["ar_title"].format(a=a), U["ar_desc"].format(a=a, c=len(mine)), graph, body,
                                    img=f'{SITE}/{mine[0]["c"]}'))
            if lang == "en":
                sitemap.append((paths, mine[0]["d"], "weekly", "0.7"))

        # ---- artist hub ----
        paths = P("/type-beats/")
        crumbs = [(U["home"], lp + "/"), hub]
        cards = "".join(acard(lang, a, [b for b in live if b["a"] == a]) for a in artists)
        body = f'''  {crumbs_html(crumbs)}
  <section style="padding-top:26px">
    <div class="kicker">Type Beats · Prod. BeeK</div><h1 class="display">{u["hub_h"]}</h1>
    <p class="intro">{u["hub_p"]}</p>
    <div class="acards">{cards}</div>
    <div class="row"><a class="btn red" href="{lp}/#beats">{u["all_beats_btn"]}</a><a class="btn" href="{guide_paths[lang]}">{u["guide_link"]}</a></div>
  </section>'''
        graph = [{"@type": "CollectionPage", "name": U["hub_h"], "url": SITE + paths[lang], "inLanguage": lang},
                 crumbs_ld(crumbs), ORG]
        write(paths[lang], page(paths, U["hub_title"], U["hub_desc"], graph, body))
        if lang == "en":
            sitemap.append((paths, now.date().isoformat(), "weekly", "0.7"))

        # ---- license guide ----
        paths = guide_paths
        crumbs = [(U["home"], lp + "/"), (U["g_h"], paths[lang])]
        body = f'''  {crumbs_html(crumbs)}
  <section style="padding-top:26px">
    <div class="kicker">{u["what_you_get"]}</div><h1 class="display">{u["g_h"]}</h1>
    <div class="intro prose"><p>{u["g_p1"]}</p><p>{u["g_p2"]}</p></div>
    <div class="lic">{lic_cards(lang, "https://www.beatstars.com/beekbeats/tracks")}
    </div>
    <p class="deal">{u["lic_note"]}</p>
    {faq_html(lang)}
    <div class="row"><a class="btn red" href="{lp}/#beats">{u["g_cta"]}</a><a class="btn" href="{lp}/type-beats/">{u["artists_h"]}</a></div>
  </section>'''
        graph = [{"@type": "Article", "headline": U["g_h"], "inLanguage": lang, "author": {"@id": ORG["@id"]},
                  "url": SITE + paths[lang], "dateModified": now.date().isoformat()},
                 faq_ld(lang), crumbs_ld(crumbs), ORG]
        write(paths[lang], page(paths, U["g_title"], U["g_desc"], graph, body, ogtype="article"))
        if lang == "en":
            sitemap.append((paths, now.date().isoformat(), "monthly", "0.6"))

        # ---- guide articles + hub ----
        hub_paths = {l: f"{I.PREFIX[l]}/{AR.HUB['slug'][l]}/" for l in I.LANGS}
        glink = f'<a href="{guide_paths[lang]}" style="text-decoration:underline;color:var(--tx)">{e(AR.GUIDE_LINK[lang])}</a>'
        cards = []
        for art in AR.ARTICLES:
            paths = {l: f"{hub_paths[l]}{art['slug'][l]}/" for l in I.LANGS}
            crumbs = [(U["home"], lp + "/"), (AR.HUB["h"][lang], hub_paths[lang]), (art["h"][lang], paths[lang])]
            secs = "".join(f'<h2 style="font-size:1.35rem;margin:18px 0 0;color:var(--tx)">{e(h)}</h2>'
                           f'<p>{e(t).replace("{guide}", glink)}</p>' for h, t in art["sec"][lang])
            faqs = art["faq"][lang]
            faq = ('<h2 class="display" style="font-size:2.2rem;margin:44px 0 14px">' + e(AR.FAQ_H[lang]) + '</h2><div class="faq">'
                   + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faqs) + "</div>")
            lic = (f'<div class="lic" style="margin-top:30px">{lic_cards(lang, "https://www.beatstars.com/beekbeats/tracks")}\n    </div>'
                   f'<p class="deal">{u["lic_note"]}</p>') if art.get("lic") else ""
            others = [o for o in AR.ARTICLES if o is not art]
            more = "".join(f'<a class="btn" href="{hub_paths[lang]}{o["slug"][lang]}/">{e(o["h"][lang])} →</a>' for o in others)
            body = f'''  {crumbs_html(crumbs)}
  <article style="padding-top:26px">
    <div class="kicker">{e(art["kicker"][lang])}</div><h1 class="display">{e(art["h"][lang])}</h1>
    <div class="prose" style="margin-top:18px">{secs}</div>
    {lic}
    {faq}
    <div class="row" style="margin-top:34px"><a class="btn red" href="{lp}/#beats">{u["g_cta"]}</a>{more}<a class="btn" href="{guide_paths[lang]}">{u["guide_link"]}</a></div>
  </article>'''
            graph = [{"@type": "Article", "headline": art["h"][lang], "description": art["desc"][lang], "inLanguage": lang,
                      "author": {"@id": ORG["@id"]}, "publisher": {"@id": ORG["@id"]}, "url": SITE + paths[lang],
                      "image": SITE + "/og.jpg", "datePublished": "2027-01-01", "dateModified": now.date().isoformat()},
                     {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
                     crumbs_ld(crumbs), ORG]
            write(paths[lang], page(paths, art["title"][lang], art["desc"][lang], graph, body, ogtype="article"))
            if lang == "en":
                sitemap.append((paths, now.date().isoformat(), "monthly", "0.6"))
            cards.append(f'<a class="acard" style="--ac2:#d64541;padding:26px" href="{paths[lang]}"><div class="kicker">{e(art["kicker"][lang])}</div>'
                         f'<h2 style="font-size:1.5rem;margin:.3em 0">{e(art["h"][lang])}</h2><p style="color:var(--mu);margin:0 0 12px">{e(art["desc"][lang])}</p>'
                         f'<span style="font-weight:700">{e(AR.HUB["read"][lang])}</span></a>')
        cards.append(f'<a class="acard" style="padding:26px" href="{guide_paths[lang]}"><div class="kicker">{u["what_you_get"]}</div>'
                     f'<h2 style="font-size:1.5rem;margin:.3em 0">{u["g_h"]}</h2><p style="color:var(--mu);margin:0 0 12px">{u["g_desc"]}</p>'
                     f'<span style="font-weight:700">{e(AR.HUB["read"][lang])}</span></a>')
        paths = hub_paths
        crumbs = [(U["home"], lp + "/"), (AR.HUB["h"][lang], paths[lang])]
        body = f'''  {crumbs_html(crumbs)}
  <section style="padding-top:26px">
    <h1 class="display">{e(AR.HUB["h"][lang])}</h1><p class="intro">{e(AR.HUB["p"][lang])}</p>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:18px">{"".join(cards)}</div>
  </section>'''
        graph = [{"@type": "CollectionPage", "name": AR.HUB["h"][lang], "inLanguage": lang, "url": SITE + paths[lang]}, crumbs_ld(crumbs), ORG]
        write(paths[lang], page(paths, AR.HUB["title"][lang], AR.HUB["p"][lang], graph, body))
        if lang == "en":
            sitemap.append((paths, now.date().isoformat(), "monthly", "0.5"))

    # ---- web app manifests (one per language) ----
    for lang in I.LANGS:
        U, lp = I.UI[lang], I.PREFIX[lang]
        man = {"id": "/", "name": "BeeKBeats – Type Beats", "short_name": "BeeKBeats", "description": U["app_desc"],
               "lang": lang, "start_url": f"{lp}/?s=app", "scope": "/", "display": "standalone",
               "background_color": "#0a0a0b", "theme_color": "#0a0a0b", "categories": ["music", "entertainment"],
               "icons": [{"src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                         {"src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
                         {"src": "/icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
               "shortcuts": [{"name": U["sc_shop"], "url": f"{lp}/?s=app#shop"},
                             {"name": U["sc_wish"], "url": f"{lp}/?s=app#beats"}]}
        d = OUT / lp.strip("/") if lp else OUT
        d.mkdir(parents=True, exist_ok=True)
        (d / "manifest.webmanifest").write_text(json.dumps(man, ensure_ascii=False, indent=1))

    # ---- sitemap / robots ----
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for paths, lm, cf, pr in sitemap:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{paths[l]}"/>' for l in I.LANGS)
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{paths["en"]}"/>'
        for l in I.LANGS:
            sm.append(f"<url><loc>{SITE}{paths[l]}</loc><lastmod>{lm}</lastmod><changefreq>{cf}</changefreq>"
                      f"<priority>{pr}</priority>{alts}</url>")
    sm.append(f"<url><loc>{SITE}/kits/dark-essentials-vol-2/</loc><changefreq>monthly</changefreq><priority>0.7</priority></url>")
    for p in ("/impressum.html", "/datenschutz.html"):
        sm.append(f"<url><loc>{SITE}{p}</loc><changefreq>yearly</changefreq><priority>0.1</priority></url>")
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /dl/\nSitemap: {SITE}/sitemap.xml\n")
    n = sum(1 for _ in OUT.rglob("index.html"))
    print(f"built {n} pages in {len(I.LANGS)} languages: {len(live)} beats live, {len(soon)} upcoming, "
          f"{len(artists)} artist pages at {now:%Y-%m-%d %H:%M %Z}")


if __name__ == "__main__":
    sys.exit(main())
