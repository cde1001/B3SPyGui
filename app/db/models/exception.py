"""Exception (Ausnahme) model for control deviations."""

from sqlalchemy import (
    Column, Date, DateTime, ForeignKey, Integer, String, Text,
)
from app.db.base import Base, TenantMixin, AuditMixin


class Exception_(TenantMixin, AuditMixin, Base):
    __tablename__ = "exceptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    control_instance_id = Column(Integer, ForeignKey("control_instances.id"), nullable=True)
    titel = Column(String(300), nullable=False)
    grund = Column(Text, nullable=False)  # Reason for exception
    compensating_controls = Column(Text)  # Description of compensating controls
    risk_accepted_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    expiry_date = Column(Date, nullable=True)
    review_task_id = Column(Integer, ForeignKey("tasks.id"), nullable=True)
    status = Column(String(30), default='pending')  # pending/approved/expired/revoked
