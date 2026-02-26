from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey, DateTime, func
from app.db.base import Base, TenantMixin


class Evidence(TenantMixin, Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    evidence_type = Column(String(10), nullable=False)  # 'file' or 'link'
    # For file uploads
    file_path = Column(String(500))
    file_name = Column(String(300))
    file_size = Column(Integer)
    mime_type = Column(String(100))
    # For link references
    url = Column(String(1000))
    # Metadata
    gueltig_ab = Column(Date)
    gueltig_bis = Column(Date)
    created_at = Column(DateTime, server_default=func.now())
    created_by = Column(Integer, ForeignKey("users.id"))
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    # Quality gate (Phase 3)
    quality_status = Column(String(30), default='pending')  # pending/in_review/accepted/rejected
    quality_reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    quality_reviewed_at = Column(DateTime, nullable=True)
    quality_notes = Column(Text, nullable=True)


class EvidenceAnforderung(Base):
    __tablename__ = "evidence_anforderung"

    evidence_id = Column(Integer, ForeignKey("evidence.id"), primary_key=True)
    anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), primary_key=True)


class EvidenceRisk(Base):
    __tablename__ = "evidence_risk"

    evidence_id = Column(Integer, ForeignKey("evidence.id"), primary_key=True)
    risk_id = Column(Integer, ForeignKey("risk_assessments.id"), primary_key=True)


class EvidenceControlInstance(Base):
    __tablename__ = "evidence_control_instance"

    evidence_id = Column(Integer, ForeignKey("evidence.id"), primary_key=True)
    control_instance_id = Column(Integer, ForeignKey("control_instances.id"), primary_key=True)
