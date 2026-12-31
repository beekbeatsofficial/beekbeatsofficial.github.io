#!/usr/bin/env python3
"""Runs in GitHub Actions before build.py (needs secret FIREBASE_SA; does nothing without it).

1. Beat of the week: counts last week's votes in Firestore (collection "votes") and writes potw.json.
2. Drop alert: on the scheduled 18:05 run, sends a push notification for today's beat to every
   registered device (collection "push") via Firebase Cloud Messaging; removes dead tokens.
"""
import json, os, re, sys, unicodedata
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent
PROJECT = "beekbeats-7fce6"
DB = f"https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents"
SITE = "https://beekbeats.de"
TZ = ZoneInfo("Europe/Berlin")
PREFIX = {"en": "", "de": "/de", "fr": "/fr", "es": "/es", "it": "/it", "ru": "/ru"}
TXT = {"en": ("🔥 New drop: {n}", "{a} Type Beat – listen now"), "de": ("🔥 Neuer Drop: {n}", "{a} Type Beat – jetzt anhören"),
       "fr": ("🔥 Nouveau drop : {n}", "{a} Type Beat – écoute maintenant"), "es": ("🔥 Nuevo drop: {n}", "{a} Type Beat – escúchalo ya"),
       "it": ("🔥 Nuovo drop: {n}", "{a} Type Beat – ascoltalo ora"), "ru": ("🔥 Новый дроп: {n}", "{a} Type Beat – слушай сейчас")}


def slug(name):
    s = unicodedata.normalize("NFD", name.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def iso_week(d):
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def main():
    raw = os.environ.get("FIREBASE_SA", "").strip()
    if not raw:
        print("tasks: no FIREBASE_SA secret – skipped")
        return 0
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    creds = service_account.Credentials.from_service_account_info(
        json.loads(raw), scopes=["https://www.googleapis.com/auth/datastore", "https://www.googleapis.com/auth/firebase.messaging"])
    S = AuthorizedSession(creds)
    now = datetime.now(TZ)

    # ---- 1. beat of the week (last completed ISO week) ----
    wk = iso_week(now - timedelta(days=7))
    q = {"structuredQuery": {"from": [{"collectionId": "votes"}],
                             "where": {"fieldFilter": {"field": {"fieldPath": "w"}, "op": "EQUAL", "value": {"stringValue": wk}}}}}
    r = S.post(f"{DB}:runQuery", json=q, timeout=30)
    r.raise_for_status()
    votes = Counter(x["document"]["fields"]["s"]["stringValue"] for x in r.json() if "document" in x)
    if votes:
        top = max(votes.values())
        winner = sorted(s for s, n in votes.items() if n == top)[0]
        (ROOT / "potw.json").write_text(json.dumps({"week": wk, "slug": winner, "votes": top, "total": sum(votes.values())}))
        print(f"tasks: beat of the week {wk}: {winner} ({top}/{sum(votes.values())} votes)")
    else:
        print(f"tasks: no votes for {wk}")

    # ---- 2. drop alert (only scheduled runs, 18:00–19:59 Berlin, once per day) ----
    if os.environ.get("EVENT") != "schedule" or now.hour not in (18, 19):
        return 0
    today = now.date().isoformat()
    beats = [b for b in json.loads((ROOT / "beats.json").read_text()) if b["d"] == today]
    if not beats:
        print("tasks: no drop today")
        return 0
    meta = S.get(f"{DB}/meta/push", timeout=30)
    if meta.ok and meta.json().get("fields", {}).get("last", {}).get("stringValue") == today:
        print("tasks: drop alert already sent today")
        return 0
    b = beats[0]
    tokens, page = [], None
    while True:
        r = S.get(f"{DB}/push", params={"pageSize": 300, **({"pageToken": page} if page else {}), "mask.fieldPaths": "lang"}, timeout=30)
        r.raise_for_status()
        j = r.json()
        for d in j.get("documents", []):
            tokens.append((d["name"].rsplit("/", 1)[1], d.get("fields", {}).get("lang", {}).get("stringValue", "en")))
        page = j.get("nextPageToken")
        if not page:
            break
    sent = dead = 0
    for tok, lang in tokens:
        lang = lang if lang in TXT else "en"
        t, body = TXT[lang]
        msg = {"message": {"token": tok, "webpush": {"headers": {"Urgency": "high", "TTL": "21600"}}, "data": {
            "title": t.format(n=b["n"]), "body": body.format(a=b["a"]), "tag": "drop-" + today,
            "url": f'{PREFIX[lang]}/beats/{slug(b["n"])}/?s=push', "image": f'{SITE}/{b["c"]}', "icon": "/icons/icon-192.png"}}}
        r = S.post(f"https://fcm.googleapis.com/v1/projects/{PROJECT}/messages:send", json=msg, timeout=30)
        if r.ok:
            sent += 1
        elif r.status_code in (400, 404) or "UNREGISTERED" in r.text:
            S.delete(f"{DB}/push/{tok}", timeout=30)
            dead += 1
        else:
            print("tasks: fcm error", r.status_code, r.text[:200])
    S.patch(f"{DB}/meta/push", json={"fields": {"last": {"stringValue": today}, "sent": {"integerValue": str(sent)}}}, timeout=30)
    print(f"tasks: drop alert for {b['n']}: {sent} sent, {dead} dead tokens removed")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # never block the site build
        print("tasks: failed:", type(e).__name__, str(e)[:300])
        sys.exit(0)
