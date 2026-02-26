from uuid import uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    JSON,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase


UUID_LEN = 36


class FoundationBase(DeclarativeBase):
    pass


class Tenant(FoundationBase):
    __tablename__ = "tenant"

    tenant_id = Column(String(UUID_LEN), primary_key=True, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)
    slug = Column(Text, nullable=False, unique=True)
    status = Column(Text, nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class TenantHierarchy(FoundationBase):
    __tablename__ = "tenant_hierarchy"
    __table_args__ = (
        PrimaryKeyConstraint("parent_tenant_id", "child_tenant_id"),
        CheckConstraint("parent_tenant_id <> child_tenant_id", name="chk_tenant_hierarchy_not_self"),
    )

    parent_tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    child_tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)


class TenantDomain(FoundationBase):
    __tablename__ = "tenant_domain"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "domain"),
        UniqueConstraint("domain", name="uq_tenant_domain_global"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    domain = Column(Text, nullable=False)
    verified = Column(Boolean, nullable=False, default=False)


class TenantSetting(FoundationBase):
    __tablename__ = "tenant_setting"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "key"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    key = Column(Text, nullable=False)
    value = Column(JSON, nullable=False)


class TenantFeature(FoundationBase):
    __tablename__ = "tenant_feature"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "feature_key"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    feature_key = Column(Text, nullable=False)
    is_enabled = Column(Boolean, nullable=False, default=False)
    config = Column(JSON)


class TenantQuota(FoundationBase):
    __tablename__ = "tenant_quota"

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), primary_key=True)
    max_assets = Column(BigInteger)
    max_cis = Column(BigInteger)
    max_cloud_cost_lines_per_month = Column(BigInteger)
    max_users = Column(Integer)


class UserAccount(FoundationBase):
    __tablename__ = "user_account"

    user_id = Column(String(UUID_LEN), primary_key=True, default=lambda: str(uuid4()))
    email = Column(Text, nullable=False, unique=True)
    password_hash = Column(String(255), nullable=True)
    display_name = Column(Text)
    status = Column(Text, nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TenantMembership(FoundationBase):
    __tablename__ = "tenant_membership"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "user_id"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    user_id = Column(String(UUID_LEN), ForeignKey("user_account.user_id"), nullable=False)
    member_status = Column(Text, nullable=False, default="active")
    is_default = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen_at = Column(DateTime(timezone=True))


class Role(FoundationBase):
    __tablename__ = "role"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "role_id"),
        UniqueConstraint("tenant_id", "name", name="uq_role_name_per_tenant"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    role_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)
    description = Column(Text)
    is_system = Column(Boolean, nullable=False, default=False)


class Permission(FoundationBase):
    __tablename__ = "permission"

    permission_key = Column(Text, primary_key=True)
    description = Column(Text)


class RolePermission(FoundationBase):
    __tablename__ = "role_permission"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "role_id", "permission_key"),
        ForeignKeyConstraint(["tenant_id", "role_id"], ["role.tenant_id", "role.role_id"]),
    )

    tenant_id = Column(String(UUID_LEN), nullable=False)
    role_id = Column(String(UUID_LEN), nullable=False)
    permission_key = Column(Text, ForeignKey("permission.permission_key"), nullable=False)


class MembershipRole(FoundationBase):
    __tablename__ = "membership_role"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "user_id", "role_id"),
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["tenant_membership.tenant_id", "tenant_membership.user_id"],
        ),
        ForeignKeyConstraint(["tenant_id", "role_id"], ["role.tenant_id", "role.role_id"]),
    )

    tenant_id = Column(String(UUID_LEN), nullable=False)
    user_id = Column(String(UUID_LEN), nullable=False)
    role_id = Column(String(UUID_LEN), nullable=False)


class ServiceAccount(FoundationBase):
    __tablename__ = "service_account"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "service_account_id"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    service_account_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)
    status = Column(Text, nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ApiKey(FoundationBase):
    __tablename__ = "api_key"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "api_key_id"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    api_key_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    subject_type = Column(Text, nullable=False)
    subject_id = Column(String(UUID_LEN), nullable=False)
    key_hash = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(DateTime(timezone=True))
    revoked_at = Column(DateTime(timezone=True))


class AuditLog(FoundationBase):
    __tablename__ = "audit_log"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "audit_id"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    audit_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    occurred_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    actor_type = Column(Text, nullable=False)
    actor_id = Column(String(UUID_LEN))
    action = Column(Text, nullable=False)
    target_type = Column(Text)
    target_id = Column(String(UUID_LEN))
    metadata_json = Column("metadata", JSON)
