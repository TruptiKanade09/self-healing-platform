from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import Incident
from app.schemas import IncidentCreate, IncidentResponse, StatsResponse

app = FastAPI(
    title="Self-Healing Platform API",
    description="Incident logging for Kubernetes self-healing SRE demo",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db)):
    total = db.scalar(select(func.count()).select_from(Incident)) or 0
    healed = db.scalar(select(func.count()).select_from(Incident).where(Incident.healed == "yes")) or 0
    critical = db.scalar(
        select(func.count()).select_from(Incident).where(Incident.severity == "critical")
    ) or 0
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    last_24h = (
        db.scalar(select(func.count()).select_from(Incident).where(Incident.created_at >= since)) or 0
    )
    return StatsResponse(
        total_incidents=total,
        healed_count=healed,
        critical_count=critical,
        last_24h=last_24h,
    )


@app.get("/api/incidents", response_model=list[IncidentResponse])
def list_incidents(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.scalars(select(Incident).order_by(Incident.created_at.desc()).limit(min(limit, 200)))
    return list(rows)


@app.get("/api/incidents/{incident_id}", response_model=IncidentResponse)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    row = db.get(Incident, incident_id)
    if not row:
        raise HTTPException(404, "Incident not found")
    return row


@app.post("/api/incidents", response_model=IncidentResponse, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    row = Incident(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@app.patch("/api/incidents/{incident_id}", response_model=IncidentResponse)
def update_incident(incident_id: int, healed: str, db: Session = Depends(get_db)):
    row = db.get(Incident, incident_id)
    if not row:
        raise HTTPException(404, "Incident not found")
    row.healed = healed
    db.commit()
    db.refresh(row)
    return row
