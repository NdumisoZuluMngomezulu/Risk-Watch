from apscheduler.schedulers.background import BackgroundScheduler
from .db import SessionLocal
from .collectors import collect_gdacs, collect_usgs, collect_persecution_news
from .processing import ingest

def run_collection() -> int:
    items = []
    for fn in (collect_gdacs, collect_usgs, collect_persecution_news):
        try:
            items += fn()
        except Exception as ex:                # one broken source must not stop the rest
            print(f"[collector failed] {fn.__name__}: {ex}")
    db = SessionLocal()
    try:
        n = ingest(db, items)
        print(f"[collect] {len(items)} fetched, {n} new")
        return n
    finally:
        db.close()

scheduler = BackgroundScheduler()
scheduler.add_job(run_collection, "interval", minutes=15, id="collect")