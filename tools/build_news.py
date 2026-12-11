"""'Latest declassified news' for the home page: recent headlines about the government classifying, declassifying
or releasing secret records. Runs daily in GitHub Actions; reads Google News RSS search feeds (headline, outlet,
date and link only) and writes data/news.json with the 5 best recent, de-duplicated stories."""
import email.utils
import html
import json
import os
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "Mozilla/5.0 (ArchiveHunter news digest)"}
QUERIES = ['declassified documents', 'declassification', '"classified documents"', '"UFO files" OR "UAP files"',
           '"JFK files" OR "RFK files" OR "MLK files"', '"Epstein files" release', 'CIA declassified',
           '"National Archives" release records', 'reclassified OR "classified information" ruling']
KEEP = re.compile(r"(?i)declassif|classified|unseal|secret (?:file|document|record)|files? release|release[sd]? .{0,30}files"
                  r"|UFO|UAP|JFK files|RFK|MLK files|Epstein files|National Archives|FOIA|redact")
DROP = re.compile(r"(?i)classified ads?\b|classifieds|horoscope|recipe|stock|crypto|nfl|nba|draft pick|coupon|^watch:|^live:|podcast")
TOPICS = [("epstein", r"epstein"), ("ufo", r"\bUFO|\bUAP|alien|flying saucer"), ("jfk", r"\bJFK\b|Kennedy|Oswald"),
          ("rfk", r"\bRFK\b"), ("mlk", r"\bMLK\b|King Jr"), ("cia", r"\bCIA\b"), ("fbi", r"\bFBI\b")]


def topic(t):
    return next((k for k, rx in TOPICS if re.search(rx, t, re.I)), "other")
GOOD = {"Associated Press", "AP News", "Reuters", "The New York Times", "The Washington Post", "NPR", "CBS News", "NBC News",
        "ABC News", "CNN", "Fox News", "Politico", "Axios", "The Hill", "NewsNation", "Bloomberg", "The Wall Street Journal",
        "Los Angeles Times", "USA Today", "PBS", "BBC", "The Guardian", "Newsweek", "Time", "Military.com", "Defense News",
        "Breaking Defense", "The War Zone", "Lawfare", "Just Security", "Federal News Network", "Government Executive",
        "Scientific American", "Popular Mechanics", "Space.com", "Live Science", "The Atlantic", "Vanity Fair"}
now = time.time()
items = []
for q in QUERIES:
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": q + " when:7d", "hl": "en-US", "gl": "US",
                                                                         "ceid": "US:en"})
    try:
        root = ET.fromstring(requests.get(url, headers=UA, timeout=30).content)
    except Exception as e:
        print("feed failed", q, e, flush=True)
        continue
    for it in root.iter("item"):
        title = html.unescape(it.findtext("title") or "")
        src = it.find("source")
        outlet = (src.text if src is not None else "") or ""
        title = re.sub(r"\s+-\s+" + re.escape(outlet) + r"$", "", title).strip() if outlet else title
        try:
            ts = email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp()
        except Exception:
            continue
        if now - ts > 8 * 86400 or not KEEP.search(title) or DROP.search(title):
            continue
        items.append({"title": title, "outlet": outlet, "url": it.findtext("link") or "", "ts": ts,
                      "date": time.strftime("%b %-d", time.gmtime(ts))})
    time.sleep(1)


def key(t):
    return set(w for w in re.findall(r"[a-z]{4,}", t.lower()))


items.sort(key=lambda x: (x["outlet"] in GOOD, x["ts"]), reverse=True)
picked, per_topic = [], {}
for x in items:
    if any(len(key(x["title"]) & key(p["title"])) >= max(2, len(key(x["title"])) // 3) for p in picked):
        continue                                   # same story from another outlet
    tp = topic(x["title"])
    if per_topic.get(tp, 0) >= (1 if tp in ("epstein",) else 2):
        continue                                   # keep a mix of stories, not five takes on one
    per_topic[tp] = per_topic.get(tp, 0) + 1
    picked.append(x)
    if len(picked) == 5:
        break
picked.sort(key=lambda x: x["ts"], reverse=True)
if len(picked) < 3:
    raise SystemExit(f"only {len(picked)} usable headlines; keeping the previous file")
out = os.path.join(os.path.dirname(__file__), "..", "data", "news.json")
json.dump({"made": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "items": picked}, open(out, "w"), indent=1)
for p in picked:
    print(f"::notice::{p['date']} · {p['outlet']} · {p['title'][:110]}", flush=True)
