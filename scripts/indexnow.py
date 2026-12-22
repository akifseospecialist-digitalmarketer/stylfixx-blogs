#!/usr/bin/env python3
"""
IndexNow: Bing, Yandex, Seznam, Naver aur doosre search engines ko turant batata hai ki URL naya/badla hai.
(Google IndexNow use nahi karta; uske liye sitemap + Search Console.)

  python3 scripts/indexnow.py --changed content/posts/a.json content/posts/b.json
  python3 scripts/indexnow.py --all      # dono sitemaps ke saare URLs

Key file site ke root par hai: https://stylfixx.com/b097bb4cafc9bd039b714f6f2fd551bf.txt
"""
import json, sys, re, urllib.request, os
from datetime import datetime, timezone, timedelta

HOST = "stylfixx.com"
SITE = "https://stylfixx.com"
KEY = "b097bb4cafc9bd039b714f6f2fd551bf"
KEY_LOCATION = f"{SITE}/{KEY}.txt"
ENDPOINT = "https://api.indexnow.org/indexnow"
IST = timezone(timedelta(hours=5, minutes=30))


def is_live(d):
    st = d.get("status")
    if not st:
        return not d.get("draft")
    if st == "published":
        return True
    if st == "scheduled":
        try:
            dt = datetime.fromisoformat(str(d.get("date")).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=IST)
            return dt <= datetime.now(IST)
        except Exception:
            return False
    return False


def urls_from_changed(paths):
    urls = []
    for p in paths:
        if not re.match(r"^content/posts/[^/]+\.json$", p):
            continue
        slug = os.path.basename(p)[:-5]
        if os.path.exists(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
            except Exception:
                continue
            slug = d.get("slug") or slug
            if not is_live(d):
                continue          # draft / future scheduled: abhi submit nahi
        # file delete hui ho to bhi URL bhejo, taaki search engine 404 dekh le
        urls.append(f"{SITE}/blog/{slug}")
    if urls:
        urls.append(f"{SITE}/blog/")
    return urls


def urls_from_sitemaps():
    urls = []
    for sm in (f"{SITE}/sitemap.xml", f"{SITE}/blog/sitemap.xml"):
        req = urllib.request.Request(sm, headers={"User-Agent": "stylfixx-indexnow/1.0"})
        xml = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
        urls += re.findall(r"<loc>\s*(.*?)\s*</loc>", xml)
    return urls


def submit(urls):
    urls = [u for u in dict.fromkeys(urls) if u.startswith(SITE)]
    if not urls:
        print("IndexNow: koi URL nahi, kuch submit nahi kiya.")
        return 0
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": KEY_LOCATION, "urlList": urls[:10000]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    print(f"IndexNow: {len(urls)} URL(s) submitted, response {code}")
    for u in urls:
        print("  ", u)
    # 200 = OK, 202 = accepted (key check pending). Baaki codes par fail.
    return 0 if code in (200, 202) else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        print(__doc__); sys.exit(2)
    if args[0] == "--all":
        sys.exit(submit(urls_from_sitemaps()))
    if args[0] == "--changed":
        sys.exit(submit(urls_from_changed(args[1:])))
    print(__doc__); sys.exit(2)
