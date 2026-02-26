from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    JSON,
    Numeric,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    func,
)

from app.db.models.foundation_uuid import FoundationBase


UUID_LEN = 36


class OrgUnit(FoundationBase):
    __tablename__ = "org_unit"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "org_unit_id"),
        ForeignKeyConstraint(
            ["tenant_id", "parent_org_unit_id"],
            ["org_unit.tenant_id", "org_unit.org_unit_id"],
        ),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    org_unit_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)
    cost_center = Column(Text)
    parent_org_unit_id = Column(String(UUID_LEN))


class Person(FoundationBase):
    __tablename__ = "person"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "person_id"),
        ForeignKeyConstraint(["tenant_id", "org_unit_id"], ["org_unit.tenant_id", "org_unit.org_unit_id"]),
        UniqueConstraint("tenant_id", "email", name="uq_person_tenant_email"),
        UniqueConstraint("tenant_id", "user_id", name="uq_person_tenant_user"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    person_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    display_name = Column(Text, nullable=False)
    email = Column(Text)
    org_unit_id = Column(String(UUID_LEN))
    user_id = Column(String(UUID_LEN), ForeignKey("user_account.user_id"), nullable=True)


class Location(FoundationBase):
    __tablename__ = "location"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "location_id"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    location_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    site = Column(Text)
    building = Column(Text)
    room = Column(Text)
    country = Column(Text)


class AssetType(FoundationBase):
    __tablename__ = "asset_type"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_type_id"),
        UniqueConstraint("tenant_id", "name", name="uq_asset_type_tenant_name"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_type_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)
    category = Column(Text, nullable=False)


class Asset(FoundationBase):
    __tablename__ = "asset"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_id"),
        ForeignKeyConstraint(["tenant_id", "asset_type_id"], ["asset_type.tenant_id", "asset_type.asset_type_id"]),
        ForeignKeyConstraint(["tenant_id", "owner_org_unit_id"], ["org_unit.tenant_id", "org_unit.org_unit_id"]),
        ForeignKeyConstraint(["tenant_id", "custodian_person_id"], ["person.tenant_id", "person.person_id"]),
        ForeignKeyConstraint(["tenant_id", "location_id"], ["location.tenant_id", "location.location_id"]),
        UniqueConstraint("tenant_id", "asset_tag", name="uq_asset_tenant_asset_tag"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    asset_tag = Column(Text, nullable=False)
    asset_type_id = Column(String(UUID_LEN), nullable=False)
    status = Column(Text, nullable=False)
    serial_number = Column(Text)
    owner_org_unit_id = Column(String(UUID_LEN), nullable=False)
    custodian_person_id = Column(String(UUID_LEN))
    supplier_name = Column(Text)
    purchase_date = Column(Date)
    warranty_end = Column(Date)
    location_id = Column(String(UUID_LEN))
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class AssetStatusHistory(FoundationBase):
    __tablename__ = "asset_status_history"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_id", "valid_from"),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
        ForeignKeyConstraint(
            ["tenant_id", "changed_by_person_id"],
            ["person.tenant_id", "person.person_id"],
        ),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_id = Column(String(UUID_LEN), nullable=False)
    status = Column(Text, nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=False)
    valid_to = Column(DateTime(timezone=True))
    changed_by_person_id = Column(String(UUID_LEN))
    reason = Column(Text)


class AssetLocationHistory(FoundationBase):
    __tablename__ = "asset_location_history"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_id", "valid_from"),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
        ForeignKeyConstraint(["tenant_id", "location_id"], ["location.tenant_id", "location.location_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_id = Column(String(UUID_LEN), nullable=False)
    location_id = Column(String(UUID_LEN), nullable=False)
    valid_from = Column(DateTime(timezone=True), nullable=False)
    valid_to = Column(DateTime(timezone=True))


class AssetAssignment(FoundationBase):
    __tablename__ = "asset_assignment"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "assignment_id"),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
        ForeignKeyConstraint(["tenant_id", "person_id"], ["person.tenant_id", "person.person_id"]),
        ForeignKeyConstraint(["tenant_id", "org_unit_id"], ["org_unit.tenant_id", "org_unit.org_unit_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    assignment_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    asset_id = Column(String(UUID_LEN), nullable=False)
    person_id = Column(String(UUID_LEN))
    org_unit_id = Column(String(UUID_LEN))
    assigned_from = Column(DateTime(timezone=True), nullable=False)
    assigned_to = Column(DateTime(timezone=True))
    usage_type = Column(Text)


class AssetAttr(FoundationBase):
    __tablename__ = "asset_attr"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_id", "key"),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_id = Column(String(UUID_LEN), nullable=False)
    key = Column(Text, nullable=False)
    value_text = Column(Text)
    value_num = Column(Numeric)
    value_bool = Column(Boolean)
    value_date = Column(Date)


class CiType(FoundationBase):
    __tablename__ = "ci_type"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "ci_type_id"),
        UniqueConstraint("tenant_id", "name", name="uq_ci_type_tenant_name"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    ci_type_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    name = Column(Text, nullable=False)


class Ci(FoundationBase):
    __tablename__ = "ci"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "ci_id"),
        ForeignKeyConstraint(["tenant_id", "ci_type_id"], ["ci_type.tenant_id", "ci_type.ci_type_id"]),
        ForeignKeyConstraint(["tenant_id", "owner_org_unit_id"], ["org_unit.tenant_id", "org_unit.org_unit_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    ci_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    ci_type_id = Column(String(UUID_LEN), nullable=False)
    name = Column(Text, nullable=False)
    status = Column(Text, nullable=False)
    environment = Column(Text)
    criticality = Column(Text)
    owner_org_unit_id = Column(String(UUID_LEN))


class AssetCiLink(FoundationBase):
    __tablename__ = "asset_ci_link"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "asset_id", "ci_id"),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
        ForeignKeyConstraint(["tenant_id", "ci_id"], ["ci.tenant_id", "ci.ci_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    asset_id = Column(String(UUID_LEN), nullable=False)
    ci_id = Column(String(UUID_LEN), nullable=False)
    link_type = Column(Text, nullable=False)


class CiRelation(FoundationBase):
    __tablename__ = "ci_relation"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "from_ci_id", "to_ci_id", "relation_type"),
        ForeignKeyConstraint(["tenant_id", "from_ci_id"], ["ci.tenant_id", "ci.ci_id"]),
        ForeignKeyConstraint(["tenant_id", "to_ci_id"], ["ci.tenant_id", "ci.ci_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    from_ci_id = Column(String(UUID_LEN), nullable=False)
    to_ci_id = Column(String(UUID_LEN), nullable=False)
    relation_type = Column(Text, nullable=False)


class CiIdentifier(FoundationBase):
    __tablename__ = "ci_identifier"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "ci_id", "id_type", "id_value"),
        ForeignKeyConstraint(["tenant_id", "ci_id"], ["ci.tenant_id", "ci.ci_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    ci_id = Column(String(UUID_LEN), nullable=False)
    id_type = Column(Text, nullable=False)
    id_value = Column(Text, nullable=False)


class SoftwareProduct(FoundationBase):
    __tablename__ = "software_product"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "product_id"),
        UniqueConstraint("tenant_id", "vendor", "name", "edition", name="uq_software_product_scope"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    product_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    vendor = Column(Text, nullable=False)
    name = Column(Text, nullable=False)
    edition = Column(Text)
    metric = Column(Text, nullable=False)


class LicenseEntitlement(FoundationBase):
    __tablename__ = "license_entitlement"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "entitlement_id"),
        ForeignKeyConstraint(["tenant_id", "product_id"], ["software_product.tenant_id", "software_product.product_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    entitlement_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    product_id = Column(String(UUID_LEN), nullable=False)
    supplier_name = Column(Text)
    contract_ref = Column(Text)
    quantity = Column(Numeric, nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    auto_renew = Column(Boolean, default=False)


class SoftwareInstallation(FoundationBase):
    __tablename__ = "software_installation"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "installation_id"),
        ForeignKeyConstraint(["tenant_id", "product_id"], ["software_product.tenant_id", "software_product.product_id"]),
        ForeignKeyConstraint(["tenant_id", "ci_id"], ["ci.tenant_id", "ci.ci_id"]),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    installation_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    product_id = Column(String(UUID_LEN), nullable=False)
    ci_id = Column(String(UUID_LEN))
    asset_id = Column(String(UUID_LEN))
    version = Column(Text)
    discovered_at = Column(DateTime(timezone=True))
    discovery_source = Column(Text)


class LicenseAllocation(FoundationBase):
    __tablename__ = "license_allocation"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "allocation_id"),
        ForeignKeyConstraint(
            ["tenant_id", "entitlement_id"],
            ["license_entitlement.tenant_id", "license_entitlement.entitlement_id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "installation_id"],
            ["software_installation.tenant_id", "software_installation.installation_id"],
        ),
        ForeignKeyConstraint(["tenant_id", "person_id"], ["person.tenant_id", "person.person_id"]),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    allocation_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    entitlement_id = Column(String(UUID_LEN), nullable=False)
    installation_id = Column(String(UUID_LEN))
    person_id = Column(String(UUID_LEN))
    asset_id = Column(String(UUID_LEN))
    quantity_consumed = Column(Numeric, nullable=False, default=1)
    allocated_from = Column(Date)
    allocated_to = Column(Date)


class SaasUsageSnapshot(FoundationBase):
    __tablename__ = "saas_usage_snapshot"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "product_id", "person_id", "snapshot_date"),
        ForeignKeyConstraint(["tenant_id", "product_id"], ["software_product.tenant_id", "software_product.product_id"]),
        ForeignKeyConstraint(["tenant_id", "person_id"], ["person.tenant_id", "person.person_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    product_id = Column(String(UUID_LEN), nullable=False)
    person_id = Column(String(UUID_LEN), nullable=False)
    snapshot_date = Column(Date, nullable=False)
    last_login_at = Column(DateTime(timezone=True))
    activity_score = Column(Numeric)


class CloudAccount(FoundationBase):
    __tablename__ = "cloud_account"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "cloud_account_id"),
        ForeignKeyConstraint(["tenant_id", "owner_org_unit_id"], ["org_unit.tenant_id", "org_unit.org_unit_id"]),
        UniqueConstraint("tenant_id", "provider", "account_key", name="uq_cloud_account_scope"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    cloud_account_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    provider = Column(Text, nullable=False)
    account_key = Column(Text, nullable=False)
    name = Column(Text)
    owner_org_unit_id = Column(String(UUID_LEN))


class CloudResource(FoundationBase):
    __tablename__ = "cloud_resource"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "cloud_resource_id"),
        ForeignKeyConstraint(
            ["tenant_id", "cloud_account_id"],
            ["cloud_account.tenant_id", "cloud_account.cloud_account_id"],
        ),
        UniqueConstraint("tenant_id", "cloud_account_id", "resource_key", name="uq_cloud_resource_scope"),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    cloud_resource_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    cloud_account_id = Column(String(UUID_LEN), nullable=False)
    resource_type = Column(Text, nullable=False)
    resource_key = Column(Text, nullable=False)
    region = Column(Text)
    status = Column(Text)
    created_at = Column(DateTime(timezone=True))
    tags = Column(JSON)


class CloudResourceLink(FoundationBase):
    __tablename__ = "cloud_resource_link"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "cloud_resource_id"),
        ForeignKeyConstraint(
            ["tenant_id", "cloud_resource_id"],
            ["cloud_resource.tenant_id", "cloud_resource.cloud_resource_id"],
        ),
        ForeignKeyConstraint(["tenant_id", "ci_id"], ["ci.tenant_id", "ci.ci_id"]),
        ForeignKeyConstraint(["tenant_id", "asset_id"], ["asset.tenant_id", "asset.asset_id"]),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    cloud_resource_id = Column(String(UUID_LEN), nullable=False)
    ci_id = Column(String(UUID_LEN))
    asset_id = Column(String(UUID_LEN))


class CloudCostLine(FoundationBase):
    __tablename__ = "cloud_cost_line"
    __table_args__ = (
        PrimaryKeyConstraint("tenant_id", "cost_line_id"),
        ForeignKeyConstraint(
            ["tenant_id", "cloud_account_id"],
            ["cloud_account.tenant_id", "cloud_account.cloud_account_id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "cloud_resource_id"],
            ["cloud_resource.tenant_id", "cloud_resource.cloud_resource_id"],
        ),
    )

    tenant_id = Column(String(UUID_LEN), ForeignKey("tenant.tenant_id"), nullable=False)
    cost_line_id = Column(String(UUID_LEN), nullable=False, default=lambda: str(uuid4()))
    cloud_account_id = Column(String(UUID_LEN), nullable=False)
    cloud_resource_id = Column(String(UUID_LEN))
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    service = Column(Text)
    cost_amount = Column(Numeric, nullable=False)
    currency = Column(Text, nullable=False)
    cost_type = Column(Text)
