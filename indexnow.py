"""Tell IndexNow search engines (Bing, Yandex, Seznam, Naver …) about new or changed pages right after a deploy.
Push/manual run: every URL in the sitemap. Scheduled run: only the pages of beats released within the last 2 days
plus the home pages (so unchanged pages are not re-submitted every day). Never fails the workflow."""
import json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

KEY = "1a052b191303d8e165ad68b44124e227"
HOST = "beekbeats.de"
LANGS = ["", "/de", "/fr", "/es", "/it", "/ru"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def main():
    if os.environ.get("EVENT") == "schedule":
        now = datetime.now(timezone.utc)
        beats = json.load(open("beats.json"))
        recent = [b for b in beats if now - timedelta(days=2) <= datetime.fromisoformat(b["d"] + "T17:00:00+00:00") <= now + timedelta(hours=3)]
        urls = [f"https://{HOST}{l}/" for l in LANGS]
        urls += [f"https://{HOST}{l}/beats/{slug(b['n'])}/" for b in recent for l in LANGS]
        urls += [f"https://{HOST}{l}/type-beats/{slug(b['a'])}/" for b in recent for l in LANGS]
    else:
        xml = open("_site/sitemap.xml", encoding="utf-8").read()
        urls = sorted(set(re.findall(r"<loc>([^<]+)</loc>", xml)))
    urls = list(dict.fromkeys(urls))[:10000]
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: {len(urls)} URLs submitted, HTTP {r.status}")
    except Exception as e:
        print(f"IndexNow: submission failed ({e}) – ignored")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"IndexNow: skipped ({e})")
    sys.exit(0)
