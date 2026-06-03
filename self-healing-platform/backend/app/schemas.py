from datetime import datetime

from pydantic import BaseModel, Field


class IncidentCreate(BaseModel):
    resource_type: str = Field(..., examples=["pod"])
    resource_name: str
    namespace: str = "default"
    severity: str = Field(..., examples=["critical"])
    reason: str
    message: str
    action_taken: str = "none"
    healed: str = "pending"
    cluster: str = "local"


class IncidentResponse(IncidentCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class StatsResponse(BaseModel):
    total_incidents: int
    healed_count: int
    critical_count: int
    last_24h: int
