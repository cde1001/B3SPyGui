from sqlalchemy import Column, Integer, String, Text, ForeignKey
from app.db.base import Base, TenantMixin, AuditMixin
from app.utils.constants import RISK_MATRIX


class RiskAssessment(TenantMixin, AuditMixin, Base):
    __tablename__ = "risk_assessments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    titel = Column(String(300), nullable=False)
    beschreibung = Column(Text)
    gefaehrdung_id = Column(Integer, ForeignKey("gefaehrdungen.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    kdl_prozess_id = Column(Integer, ForeignKey("kdl_prozesse.id"), nullable=True)
    auswirkung = Column(Integer, nullable=False)  # 1-4
    eintrittswahrscheinlichkeit = Column(Integer, nullable=False)  # 1-4
    relevanzklasse = Column(String(1))  # A/B/C/D - computed
    risiko_behandlung = Column(String(50), default='offen')
    behandlung_beschreibung = Column(Text)
    status = Column(String(30), default='offen')
    risiko_eigentuemer_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    def compute_relevanzklasse(self):
        self.relevanzklasse = RISK_MATRIX.get(
            (self.auswirkung, self.eintrittswahrscheinlichkeit), 'D'
        )


class RiskAnforderung(Base):
    __tablename__ = "risk_anforderungen"

    risk_id = Column(Integer, ForeignKey("risk_assessments.id"), primary_key=True)
    anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), primary_key=True)
