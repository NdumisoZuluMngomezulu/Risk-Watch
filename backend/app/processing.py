import hashlib, re
from sqlalchemy.orm import Session
from .models import Event

# Approximate country centroids (lat, lon). Extend as needed.
GAZETTEER = {
    "nigeria": (9.08, 8.68), "pakistan": (30.4, 69.3), "india": (22.0, 79.0),
    "north korea": (40.3, 127.5), "sudan": (15.6, 32.5), "somalia": (5.2, 46.2),
    "eritrea": (15.2, 39.8), "iran": (32.4, 53.7), "afghanistan": (33.9, 67.7),
    "libya": (26.3, 17.2), "yemen": (15.6, 48.5), "mozambique": (-18.7, 35.5),
    "congo": (-2.9, 23.7), "burkina faso": (12.2, -1.6), "mali": (17.6, -4.0),
    "niger": (17.6, 8.1), "cameroon": (7.4, 12.4), "ethiopia": (9.1, 40.5),
    "myanmar": (21.9, 95.96), "china": (35.9, 104.2), "egypt": (26.8, 30.8),
    "syria": (34.8, 38.99), "iraq": (33.2, 43.7), "algeria": (28.0, 1.7),
    "south africa": (-30.6, 22.9), "zimbabwe": (-19.0, 29.2), "kenya": (-0.02, 37.9),
    "malawi": (-13.3, 34.3), "haiti": (18.97, -72.3), "uganda": (1.4, 32.3),
    "central african republic": (6.6, 20.9), "south sudan": (6.9, 31.3),
}

CONTEXT = ["christian", "church", "pastor", "priest", "believers"]
VIOLENCE = {
    "killed": 3, "massacre": 4, "attack": 2, "abduct": 3, "kidnap": 3, "burned": 3,
    "torched": 3, "bomb": 4, "arrested": 1, "detained": 1, "forced to flee": 2,
    "displaced": 2, "raid": 2, "shot": 3,
}

def score_persecution(text: str) -> int:
    t = text.lower()
    if not any(c in t for c in CONTEXT):
        return 0
    return min(5, sum(w for term, w in VIOLENCE.items() if term in t))
#return min(5, sum(w for term, w in VIOLENCE.items() if term in t))

def locate(text: str):
    t = text.lower()

    for name, (lat, lon) in GAZETTEER.items():
        if name in t:
            return name.title(), lat, lon
    return None, None, None

def fingerprint(item: dict) -> str:
    base = item.get("uid") or re.sub(r"\W+", " ", item["title"].lower()).strip()
    return hashlib.sha256(base.encode()).hexdigest()

def ingest(db: Session, items: list[dict]) -> int:
    """Dedupe + store. Returns number of new events."""
    new = 0
    for it in items:
        fp = fingerprint(it)
        if db.query(Event).filter_by(fingerprint=fp).first():
            continue
        db.add(Event(
            fingerprint=fp, category=it["category"], title=it["title"][:300],
            summary=it.get("summary", ""), source=it["source"], url=it.get("url", ""),
            country=it.get("country"), lat=it.get("lat"), lon=it.get("lon"),
            auto_score=it.get("auto_score", 0),
        ))
        new += 1
    db.commit()
    return new


