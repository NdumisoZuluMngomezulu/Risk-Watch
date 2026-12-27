import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Literal
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ConfigDict
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Event, Responder
from .scheduler import scheduler, run_collection
from .alerts import dispatch_alerts
from .processing import fingerprint

ANALYST_KEY = os.getenv("ANALYST_KEY", "dev-key")

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    scheduler.start()
    yield
    scheduler.shutdown()

app = FastAPI(title="RiskWatch", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])

def require_analyst(x_api_key: str = Header(default="")):
    if x_api_key != ANALYST_KEY:
        raise HTTPException(401, "Analyst key required")

# ---------- schemas ----------
class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; category: str; title: str; summary: str; source: str; url: str
    country: str | None; lat: float | None; lon: float | None
    auto_score: int; severity: int | None; status: str
    analyst_summary: str; created_at: datetime

class PublishIn(BaseModel):
    severity: int = Field(ge=1, le=5)
    analyst_summary: str = Field(min_length=10)

class ManualEventIn(BaseModel):
    category: Literal["persecution", "disaster"]
    title: str; summary: str = ""
    country: str | None = None; lat: float | None = None; lon: float | None = None

class ResponderIn(BaseModel):
    name: str; email: str; org_type: str = "ngo"
    categories: str = "disaster"; countries: str = "*"
    lat: float | None = None; lon: float | None = None
    radius_km: float | None = None; min_severity: int = 3

# ---------- public ----------
@app.get("/events/public", response_model=list[EventOut])
def public_events(db: Session = Depends(get_db)):
    q = db.query(Event).filter_by(status="published").order_by(Event.published_at.desc())
    return q.limit(200).all()

# ---------- analyst workbench ----------
@app.get("/events", response_model=list[EventOut], dependencies=[Depends(require_analyst)])
def list_events(status: str = "pending", db: Session = Depends(get_db)):
    return (db.query(Event).filter_by(status=status)
            .order_by(Event.auto_score.desc(), Event.created_at.desc()).limit(100).all())

@app.post("/events/{event_id}/publish", dependencies=[Depends(require_analyst)])
def publish(event_id: int, body: PublishIn, db: Session = Depends(get_db)):
    ev = db.get(Event, event_id)
    if not ev:
        raise HTTPException(404)
    ev.severity, ev.analyst_summary = body.severity, body.analyst_summary
    ev.status, ev.published_at = "published", datetime.now(timezone.utc)
    db.commit()
    return {"published": True, "alerts_sent": dispatch_alerts(db, ev)}

@app.post("/events/{event_id}/reject", dependencies=[Depends(require_analyst)])
def reject(event_id: int, db: Session = Depends(get_db)):
    ev = db.get(Event, event_id)
    if not ev:
        raise HTTPException(404)
    ev.status = "rejected"
    db.commit()
    return {"rejected": True}

@app.post("/events/manual", response_model=EventOut, dependencies=[Depends(require_analyst)])
def manual_event(body: ManualEventIn, db: Session = Depends(get_db)):
    item = {"title": body.title, "uid": f"manual-{datetime.now().timestamp()}"}
    ev = Event(fingerprint=fingerprint(item), source="Field report", auto_score=3, **body.model_dump())
    db.add(ev); db.commit(); db.refresh(ev)
    return ev

@app.post("/responders", dependencies=[Depends(require_analyst)])
def add_responder(body: ResponderIn, db: Session = Depends(get_db)):
    r = Responder(**body.model_dump())
    db.add(r); db.commit()
    return {"id": r.id}

@app.get("/responders", dependencies=[Depends(require_analyst)])
def list_responders(db: Session = Depends(get_db)):
    return db.query(Responder).all()

@app.post("/collect/run", dependencies=[Depends(require_analyst)])
def collect_now():
    return {"new_events": run_collection()}