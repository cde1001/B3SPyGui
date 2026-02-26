from sqlalchemy import Column, Integer, String, Text, Date, ForeignKey, UniqueConstraint
from app.db.base import Base, TenantMixin, AuditMixin


class ImplementationStatus(TenantMixin, AuditMixin, Base):
    __tablename__ = "implementation_status"
    __table_args__ = (UniqueConstraint('tenant_id', 'anforderung_id'),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    anforderung_id = Column(Integer, ForeignKey("anforderungen.id"), nullable=False)
    status = Column(String(30), nullable=False, default='nicht_begonnen')
    verantwortlicher_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    bemerkung = Column(Text)
    ziel_datum = Column(Date)
