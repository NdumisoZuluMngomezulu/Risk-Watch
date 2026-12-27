import feedparser, httpx
from urllib.parse import quote
from .processing import score_persecution, locate

def collect_gdacs() -> list[dict]:
    feed = feedparser.parse("https://www.gdacs.org/xml/rss.xml")
    out = []
    for e in feed.entries:
        level = (getattr(e, "gdacs_alertlevel", "") or "").lower()
        score = {"red": 5, "orange": 3, "green": 1}.get(level, 1)
        if score < 3:                      # ignore low-level alerts
            continue
        out.append({
            "category": "disaster", "title": e.title, "summary": e.get("summary", ""),
            "source": "GDACS", "url": e.link, "uid": e.get("id", e.link),
            "country": getattr(e, "gdacs_country", None),
            "lat": float(getattr(e, "geo_lat", 0) or 0) or None,
            "lon": float(getattr(e, "geo_long", 0) or 0) or None,
            "auto_score": score,
        })
    return out

def collect_usgs() -> list[dict]:
    r = httpx.get("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson", timeout=20)
    out = []
    for f in r.json()["features"]:
        p, (lon, lat, _depth) = f["properties"], f["geometry"]["coordinates"]
        if p["mag"] is None or p["mag"] < 5.5:
            continue
        out.append({
            "category": "disaster", "title": p["title"], "source": "USGS",
            "url": p["url"], "uid": f["id"], "lat": lat, "lon": lon,
            "country": p["place"].split(",")[-1].strip(),
            "auto_score": min(5, int(p["mag"]) - 2),
        })
    return out

PERSECUTION_QUERY = '("church attack" OR "Christians killed" OR "pastor abducted" OR "church burned" OR "Christians displaced") when:1d'

def collect_persecution_news() -> list[dict]:
    url = f"https://news.google.com/rss/search?q={quote(PERSECUTION_QUERY)}&hl=en&gl=US&ceid=US:en"
    feed = feedparser.parse(url)
    out = []
    for e in feed.entries:
        text = f"{e.title} {e.get('summary', '')}"
        score = score_persecution(text)
        if score < 3:
            continue
        country, lat, lon = locate(text)
        out.append({
            "category": "persecution", "title": e.title, "summary": "",
            "source": getattr(getattr(e, "source", None), "title", "News"),
            "url": e.link, "country": country, "lat": lat, "lon": lon,
            "auto_score": score,
        })
    return out