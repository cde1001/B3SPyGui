from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, func
from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log_legacy"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(50), nullable=False)  # create, update, delete, login, logout
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(Integer)
    old_values = Column(Text)  # JSON
    new_values = Column(Text)  # JSON
    ip_address = Column(String(45))
    timestamp = Column(DateTime, server_default=func.now())
