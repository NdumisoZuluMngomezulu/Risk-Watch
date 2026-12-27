import math, os, smtplib
from email.message import EmailMessage
from sqlalchemy.orm import Session
from .models import Event, Responder, AlertLog

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))

def matches(ev: Event, r: Responder) -> bool:
    if not r.active or (ev.severity or 0) < r.min_severity:
        return False
    if ev.category not in [c.strip() for c in r.categories.split(",")]:
        return False
    countries = [c.strip().lower() for c in r.countries.split(",")]
    if "*" in countries:
        return True
    if ev.country and ev.country.lower() in countries:
        return True
    if None not in (ev.lat, ev.lon, r.lat, r.lon, r.radius_km):
        return haversine_km(ev.lat, ev.lon, r.lat, r.lon) <= r.radius_km
    return False

def send_email(to: str, subject: str, body: str) -> str:
    host = os.getenv("SMTP_HOST")
    if not host:                                # dev mode: just print
        print(f"\n[ALERT -> {to}] {subject}\n{body}\n")
        return "console"
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = os.getenv("SMTP_FROM", "alerts@riskwatch.local"), to, subject
    msg.set_content(body)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "587"))) as s:
        s.starttls()
        s.login(os.getenv("SMTP_USER", ""), os.getenv("SMTP_PASS", ""))
        s.send_message(msg)
    return "email"

def dispatch_alerts(db: Session, ev: Event) -> int:
    sent = 0
    for r in db.query(Responder).all():
        if not matches(ev, r):
            continue
        body = (f"Severity {ev.severity}/5 | {ev.category.upper()} | {ev.country or 'Unknown location'}\n\n"
                f"{ev.analyst_summary}\n\nSource: {ev.url}")
        channel = send_email(r.email, f"[RiskWatch] {ev.title}", body)
        db.add(AlertLog(event_id=ev.id, responder_id=r.id, channel=channel))
        sent += 1
    db.commit()
    
    return sent