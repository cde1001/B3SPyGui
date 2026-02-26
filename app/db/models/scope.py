"""Site hierarchy, ServiceType catalog, and ServiceInstance models."""

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, ForeignKey, UniqueConstraint,
)
from app.db.base import Base, TenantMixin, AuditMixin


class Site(TenantMixin, AuditMixin, Base):
    """Organisational hierarchy: Holding -> Klinik -> Standort -> Funktionsbereich."""

    __tablename__ = "sites"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_site_tenant_code"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(50), nullable=False)
    name = Column(String(300), nullable=False)
    site_type = Column(String(50), nullable=False)  # holding/klinik/standort/funktionsbereich
    parent_site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    location_id = Column(Integer, ForeignKey("location.id"), nullable=True)
    is_b3s_scope = Column(Boolean, default=False)
    description = Column(Text)


class ServiceType(Base):
    """Global catalog of service types (KIS, LIS, RIS, PACS, etc.)."""

    __tablename__ = "service_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(30), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    category = Column(String(50))  # clinical/infrastructure/admin
    description = Column(Text)


class ServiceInstance(TenantMixin, AuditMixin, Base):
    """A concrete service deployment at a specific site (e.g. PACS@KlinikA)."""

    __tablename__ = "service_instances"
    __table_args__ = (
        UniqueConstraint("tenant_id", "code", name="uq_si_tenant_code"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    service_type_id = Column(Integer, ForeignKey("service_types.id"), nullable=False)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=False)
    code = Column(String(100), nullable=False)
    name = Column(String(300), nullable=False)
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    criticality = Column(String(20))  # critical/high/medium/low
    patient_safety_impact = Column(Boolean, default=False)
    systemklasse = Column(Integer)  # 1/2/3 per B3S
    status = Column(String(30), default="active")  # active/planned/decommissioned
    description = Column(Text)


class ServiceInstanceCiLink(TenantMixin, Base):
    """Maps Configuration Items to ServiceInstances."""

    __tablename__ = "service_instance_ci_link"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "service_instance_id", "ci_id",
            name="uq_si_ci_link",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    service_instance_id = Column(Integer, ForeignKey("service_instances.id"), nullable=False)
    ci_id = Column(Integer, ForeignKey("ci.id"), nullable=False)
    link_type = Column(String(50), nullable=False)  # runs_on/depends_on/interfaces_with
