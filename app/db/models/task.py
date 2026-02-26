"""Task model -- work packages linked to Controls or Findings."""

from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, ForeignKey,
)
from app.db.base import Base, TenantMixin, AuditMixin


class Task(TenantMixin, AuditMixin, Base):
    """A work item for implementing controls or remediating findings."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    task_type = Column(String(50))  # restore_test, iam_review, patch_review, segmentation_check, ...
    # Polymorphic link
    linked_type = Column(String(30), nullable=True)  # control_instance / finding / none
    linked_ref_id = Column(Integer, nullable=True)
    # Scope context
    scope_type = Column(String(30), nullable=True)  # tenant/site/service_instance/ci
    scope_ref_id = Column(Integer, nullable=True)
    # Assignment
    assignee_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    priority = Column(String(20), default="medium")  # critical/high/medium/low
    status = Column(String(30), nullable=False, default="open")
    # open / in_work / ready_for_review / done / blocked
    due_date = Column(Date)
    completed_at = Column(DateTime)
    blocked_reason = Column(Text)
