"""
#30DayMapChallenge 2026: likes (favourites), boosts and replies of your Mastodon posts.

Uses the public Mastodon API: no login or token needed.
Run with any Python 3 (also in the QGIS Python console):  python mastodon_30dmc_stats.py
Output: mastodon_30dmc_2026.csv with one row per day (the post with "Day N" in its text).
"""
import csv, json, re, urllib.request, urllib.parse
from html import unescape

INSTANCE = "https://fosstodon.org"
ACCOUNT = "hansakwast"
YEAR_MONTH = "2026-11"
OUT = "mastodon_30dmc_2026.csv"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "30dmc-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode()), r.headers.get("Link", "")


acct, _ = get(f"{INSTANCE}/api/v1/accounts/lookup?acct={urllib.parse.quote(ACCOUNT)}")
url = f"{INSTANCE}/api/v1/accounts/{acct['id']}/statuses?limit=40&exclude_reblogs=true&exclude_replies=true"
days = {}
while url:
    statuses, link = get(url)
    if not statuses:
        break
    for s in statuses:
        if not s["created_at"].startswith(YEAR_MONTH):
            continue
        text = unescape(re.sub(r"<[^>]+>", " ", s["content"]))
        if "30daymapchallenge" not in text.lower():
            continue
        m = re.search(r"\bDay\s*(\d{1,2})\b", text)
        if not m:
            continue
        day = int(m.group(1))
        # keep the post with most engagement if a day was posted more than once
        score = s["favourites_count"] + s["reblogs_count"]
        if day not in days or score > days[day]["favourites"] + days[day]["boosts"]:
            days[day] = {"day": day, "date": s["created_at"][:10], "favourites": s["favourites_count"],
                         "boosts": s["reblogs_count"], "replies": s["replies_count"], "url": s["url"]}
    if statuses[-1]["created_at"] < YEAR_MONTH:
        break
    nxt = re.search(r'<([^>]+)>;\s*rel="next"', link)
    url = nxt.group(1) if nxt else None

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["day", "date", "favourites", "boosts", "replies", "url"])
    w.writeheader()
    for d in sorted(days):
        w.writerow(days[d])
print(f"{len(days)} days written to {OUT}")
for d in sorted(days):
    print(f"Day {d:2d}: {days[d]['favourites']:4d} likes  {days[d]['boosts']:4d} boosts  {days[d]['replies']:3d} replies")
