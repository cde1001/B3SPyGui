"""ControlInstance -- B3S Anforderung scoped to a specific entity."""

from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, ForeignKey, UniqueConstraint,
)
from app.db.base import Base, TenantMixin, AuditMixin


class ControlInstance(TenantMixin, AuditMixin, Base):
    """A B3S control requirement instantiated for a specific scope."""

    __tablename__ = "control_instances"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "anforderung_id", "scope_type", "scope_ref_id",
            name="uq_control_scope",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), nullable=False)
    scope_type = Column(String(30), nullable=False)  # tenant/site/service_instance/ci
    scope_ref_id = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="not_started")
    # not_started / in_progress / implemented / evidence_complete / verified / exception
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    due_date = Column(Date)
    bemerkung = Column(Text)
    verified_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime)
