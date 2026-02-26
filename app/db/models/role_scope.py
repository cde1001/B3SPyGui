"""RoleScope -- scope-based RBAC extension."""

from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from app.db.base import Base, TenantMixin


class RoleScope(TenantMixin, Base):
    """Assigns a user a role scoped to a specific entity (site, service_instance, etc.)."""

    __tablename__ = "role_scopes"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "user_id", "role_name", "scope_type", "scope_ref_id",
            name="uq_role_scope",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role_name = Column(String(50), nullable=False)  # e.g. service_owner, site_admin, auditor
    scope_type = Column(String(30), nullable=False)  # tenant/site/service_instance
    scope_ref_id = Column(Integer, nullable=False)
