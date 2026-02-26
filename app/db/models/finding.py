"""Finding and Remediation models -- generalized issue tracking."""

from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime, ForeignKey,
)
from app.db.base import Base, TenantMixin, AuditMixin


class Finding(TenantMixin, AuditMixin, Base):
    """A finding from any source (audit, control gap, scanner, drift, etc.)."""

    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    finding_nr = Column(String(30))
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    source = Column(String(30), nullable=False)
    # audit / control_gap / cloud_guardrail / scanner / drift / tabletop / manual
    severity = Column(String(20), nullable=False)  # kritisch/hoch/mittel/gering/hinweis
    status = Column(String(30), nullable=False, default="open")
    # open / triaged / remediation_in_work / fixed_pending_verify / closed
    # Optional scope/entity references
    audit_id = Column(Integer, ForeignKey("audits.id"), nullable=True)
    anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), nullable=True)
    control_instance_id = Column(Integer, ForeignKey("control_instances.id"), nullable=True)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    service_instance_id = Column(Integer, ForeignKey("service_instances.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    # SLA & ownership
    sla_due_date = Column(Date)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)


class Remediation(TenantMixin, AuditMixin, Base):
    """A remediation action linked to a Finding."""

    __tablename__ = "remediations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    finding_id = Column(Integer, ForeignKey("findings.id"), nullable=False)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(30), nullable=False, default="planned")
    # planned / in_work / implemented / verified
    due_date = Column(Date)
    completed_at = Column(DateTime)
