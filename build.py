#!/usr/bin/env python3
"""Builds the BeeKBeats site into _site/.

- copies the static files
- writes beats.js from beats.json
- creates one page per RELEASED beat: /beats/<slug>/index.html
- writes sitemap.xml and robots.txt

Release time: 18:00 Europe/Berlin on the beat's date (field "d").
Runs on every push and daily via .github/workflows/pages.yml.
"""
import html, json, re, shutil, sys, unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
SITE = "https://beekbeats.de"
TZ = ZoneInfo("Europe/Berlin")
STATIC = ["index.html", "impressum.html", "datenschutz.html", "legal.css", "hero.jpg",
          "og.jpg", "CNAME", "fonts", "covers"]

e = lambda s: html.escape(str(s), quote=True)


def slug(name):
    s = unicodedata.normalize("NFD", name.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def release(b):
    y, m, d = map(int, b["d"].split("-"))
    return datetime(y, m, d, 18, 0, tzinfo=TZ)


def main():
    now = datetime.now(TZ)
    beats = json.loads((ROOT / "beats.json").read_text())
    live = sorted([b for b in beats if release(b) <= now], key=release, reverse=True)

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
    (OUT / "beats.js").write_text("window.BEATS=" + json.dumps(beats, ensure_ascii=False) + ";\n")

    index = (ROOT / "index.html").read_text()
    soc = re.search(r'<div class="soc">.*?</div>', index, re.S).group(0)
    tpl = (ROOT / "beat_template.html").read_text()

    for b in live:
        others = [o for o in live if o is not b]
        same = [o for o in others if o["a"] == b["a"]]
        more = (same + [o for o in others if o not in same])[:4]
        more_html = "".join(
            f'<a class="mc" href="/beats/{slug(o["n"])}/"><img loading="lazy" src="/{e(o["c"])}" alt="{e(o["n"])} cover">'
            f'<b>{e(o["n"])}</b><span>{e(o["a"])} Type Beat</span></a>' for o in more)
        title = f'{b["n"]} – {b["a"]} Type Beat ({b["bpm"]} BPM, {b["k"]})'
        desc = (f'{b["n"]}: {b["t"]} {b["a"]} type beat, {b["bpm"]} BPM in {b["k"]}. '
                f'{b["s"]} Prod. BeeK. Leases from $20, instant download.')
        ld = {
            "@context": "https://schema.org", "@type": "MusicRecording",
            "name": f'{b["n"]} ({b["a"]} Type Beat)', "byArtist": {"@type": "MusicGroup", "name": "BeeKBeats"},
            "genre": b["t"], "datePublished": b["d"], "image": f'{SITE}/{b["c"]}',
            "url": f'{SITE}/beats/{slug(b["n"])}/',
            "offers": {"@type": "Offer", "price": "20.00", "priceCurrency": "USD", "url": b["u"],
                       "availability": "https://schema.org/InStock"},
        }
        page = (tpl.replace("{{TITLE}}", e(title)).replace("{{DESC}}", e(desc))
                .replace("{{URL}}", f'{SITE}/beats/{slug(b["n"])}/')
                .replace("{{IMG}}", f'{SITE}/{e(b["c"])}').replace("{{COVER}}", "/" + e(b["c"]))
                .replace("{{NAME}}", e(b["n"])).replace("{{ARTIST}}", e(b["a"]))
                .replace("{{BPM}}", e(b["bpm"])).replace("{{KEY}}", e(b["k"]))
                .replace("{{STYLE}}", e(b["t"])).replace("{{SOUND}}", e(b["s"]))
                .replace("{{DATE}}", release(b).strftime("%d %b %Y"))
                .replace("{{LEASE}}", e(b["u"])).replace("{{YT}}", e(b["yt"]))
                .replace("{{SOC}}", soc).replace("{{MORE}}", more_html)
                .replace("{{LD}}", json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")))
        d = OUT / "beats" / slug(b["n"])
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(page)

    urls = [(f"{SITE}/", now.date().isoformat(), "daily", "1.0")]
    urls += [(f'{SITE}/beats/{slug(b["n"])}/', b["d"], "monthly", "0.8") for b in live]
    urls += [(f"{SITE}/impressum.html", None, "yearly", "0.1"), (f"{SITE}/datenschutz.html", None, "yearly", "0.1")]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lm, cf, pr in urls:
        sm.append(f"<url><loc>{loc}</loc>" + (f"<lastmod>{lm}</lastmod>" if lm else "") +
                  f"<changefreq>{cf}</changefreq><priority>{pr}</priority></url>")
    sm.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sm) + "\n")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    print(f"built {len(live)} beat pages ({len(beats) - len(live)} upcoming) at {now:%Y-%m-%d %H:%M %Z}")


if __name__ == "__main__":
    sys.exit(main())
