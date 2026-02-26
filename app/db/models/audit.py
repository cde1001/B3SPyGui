from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey, DateTime, func
from app.db.base import Base, TenantMixin


class Audit(TenantMixin, Base):
    __tablename__ = "audits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titel = Column(String(300), nullable=False)
    audit_type = Column(String(50), nullable=False)  # intern, extern, bsi_8a, rezertifizierung
    geplant_datum = Column(Date)
    durchfuehrungs_datum = Column(Date)
    status = Column(String(30), default='geplant')
    auditor = Column(String(200))
    bemerkung = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class AuditFinding(TenantMixin, Base):
    __tablename__ = "audit_findings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    audit_id = Column(Integer, ForeignKey("audits.id"), nullable=False)
    finding_nr = Column(String(20))
    schweregrad = Column(String(20), nullable=False)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    betroffene_anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), nullable=True)
    betroffene_kapitel_id = Column(Integer, ForeignKey("b3s_kapitel.id"), nullable=True)
    status = Column(String(30), default='offen')
    faellig_datum = Column(Date)
    verantwortlicher_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class CorrectiveAction(TenantMixin, Base):
    __tablename__ = "corrective_actions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    finding_id = Column(Integer, ForeignKey("audit_findings.id"), nullable=False)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    verantwortlicher_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(30), default='offen')
    faellig_datum = Column(Date)
    abschluss_datum = Column(Date)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
