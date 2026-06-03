from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resource_type: Mapped[str] = mapped_column(String(32))  # pod, service
    resource_name: Mapped[str] = mapped_column(String(255))
    namespace: Mapped[str] = mapped_column(String(128), default="default")
    severity: Mapped[str] = mapped_column(String(16))  # critical, warning, info
    reason: Mapped[str] = mapped_column(String(128))
    message: Mapped[str] = mapped_column(Text)
    action_taken: Mapped[str] = mapped_column(String(64))  # restart_pod, rollout_restart, none
    healed: Mapped[str] = mapped_column(String(8), default="pending")  # yes, no, pending
    cluster: Mapped[str] = mapped_column(String(64), default="local")
