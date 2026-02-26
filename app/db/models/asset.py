from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from app.db.base import Base, TenantMixin


class OrgUnit(TenantMixin, Base):
    __tablename__ = "org_unit"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_org_unit_tenant_name"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False)
    cost_center = Column(String(100))
    parent_org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)


class Person(TenantMixin, Base):
    __tablename__ = "person"
    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_person_tenant_email"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    display_name = Column(String(200), nullable=False)
    email = Column(String(255), nullable=True)
    org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)


class Location(TenantMixin, Base):
    __tablename__ = "location"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "site", "building", "room", "country", name="uq_location_scope"
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    site = Column(String(120))
    building = Column(String(120))
    room = Column(String(120))
    country = Column(String(120))


class AssetType(TenantMixin, Base):
    __tablename__ = "asset_type"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_asset_type_tenant_name"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(120), nullable=False)
    category = Column(String(50), nullable=False)


class Asset(TenantMixin, Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_tag", name="uq_assets_tenant_asset_tag"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(300), nullable=False)

    # Extended ITAM fields (DDL-aligned)
    asset_tag = Column(String(120), nullable=True)
    asset_type_id = Column(Integer, ForeignKey("asset_type.id"), nullable=True)
    status = Column(String(50), nullable=True, default="in_stock")
    serial_number = Column(String(200))
    owner_org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)
    custodian_person_id = Column(Integer, ForeignKey("person.id"), nullable=True)
    supplier_name = Column(String(200))
    purchase_date = Column(Date)
    warranty_end = Column(Date)
    location_id = Column(Integer, ForeignKey("location.id"), nullable=True)

    # Legacy fields used by existing pages
    asset_type = Column(String(50), nullable=False)  # application, server, network, etc.
    beschreibung = Column(Text)
    eigentuemer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    schutzbedarf_v = Column(Integer, default=0)  # 0=nicht bewertet, 1=normal, 2=hoch, 3=sehr hoch
    schutzbedarf_i = Column(Integer, default=0)
    schutzbedarf_a = Column(Integer, default=0)
    standort = Column(String(200))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class AssetStatusHistory(TenantMixin, Base):
    __tablename__ = "asset_status_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False, index=True)
    status = Column(String(50), nullable=False)
    valid_from = Column(DateTime, nullable=False, server_default=func.now())
    valid_to = Column(DateTime)
    changed_by_person_id = Column(Integer, ForeignKey("person.id"), nullable=True)
    reason = Column(Text)


class AssetLocationHistory(TenantMixin, Base):
    __tablename__ = "asset_location_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("location.id"), nullable=False)
    valid_from = Column(DateTime, nullable=False, server_default=func.now())
    valid_to = Column(DateTime)


class AssetAssignment(TenantMixin, Base):
    __tablename__ = "asset_assignment"

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    person_id = Column(Integer, ForeignKey("person.id"), nullable=True)
    org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)
    assigned_from = Column(DateTime, nullable=False, server_default=func.now())
    assigned_to = Column(DateTime)
    usage_type = Column(String(40))  # primary/loaner/shared


class AssetAttr(TenantMixin, Base):
    __tablename__ = "asset_attr"
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_id", "key", name="uq_asset_attr_key"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    key = Column(String(120), nullable=False)
    value_text = Column(Text)
    value_num = Column(Numeric)
    value_bool = Column(Boolean)
    value_date = Column(Date)


class CiType(TenantMixin, Base):
    __tablename__ = "ci_type"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_ci_type_tenant_name"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(120), nullable=False)


class Ci(TenantMixin, Base):
    __tablename__ = "ci"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ci_type_id = Column(Integer, ForeignKey("ci_type.id"), nullable=False)
    name = Column(String(200), nullable=False)
    status = Column(String(50), nullable=False)
    environment = Column(String(30))
    criticality = Column(String(20))
    owner_org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)


class AssetCiLink(TenantMixin, Base):
    __tablename__ = "asset_ci_link"
    __table_args__ = (
        UniqueConstraint("tenant_id", "asset_id", "ci_id", name="uq_asset_ci_link"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=False)
    ci_id = Column(Integer, ForeignKey("ci.id"), nullable=False)
    link_type = Column(String(50), nullable=False)  # represents/is_part_of/hosts...


class CiRelation(TenantMixin, Base):
    __tablename__ = "ci_relation"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "from_ci_id", "to_ci_id", "relation_type", name="uq_ci_relation"
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    from_ci_id = Column(Integer, ForeignKey("ci.id"), nullable=False)
    to_ci_id = Column(Integer, ForeignKey("ci.id"), nullable=False)
    relation_type = Column(String(50), nullable=False)


class CiIdentifier(TenantMixin, Base):
    __tablename__ = "ci_identifier"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "ci_id", "id_type", "id_value", name="uq_ci_identifier"
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    ci_id = Column(Integer, ForeignKey("ci.id"), nullable=False)
    id_type = Column(String(60), nullable=False)
    id_value = Column(String(300), nullable=False)


class SoftwareProduct(TenantMixin, Base):
    __tablename__ = "software_product"
    __table_args__ = (
        UniqueConstraint("tenant_id", "vendor", "name", "edition", name="uq_software_product"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    vendor = Column(String(150), nullable=False)
    name = Column(String(180), nullable=False)
    edition = Column(String(120))
    metric = Column(String(40), nullable=False)  # per_user/per_device/per_core/subscription/flat


class LicenseEntitlement(TenantMixin, Base):
    __tablename__ = "license_entitlement"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("software_product.id"), nullable=False)
    supplier_name = Column(String(200))
    contract_ref = Column(String(120))
    quantity = Column(Numeric, nullable=False)
    start_date = Column(Date)
    end_date = Column(Date)
    auto_renew = Column(Boolean, default=False)


class SoftwareInstallation(TenantMixin, Base):
    __tablename__ = "software_installation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("software_product.id"), nullable=False)
    ci_id = Column(Integer, ForeignKey("ci.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    version = Column(String(120))
    discovered_at = Column(DateTime)
    discovery_source = Column(String(80))


class LicenseAllocation(TenantMixin, Base):
    __tablename__ = "license_allocation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    entitlement_id = Column(Integer, ForeignKey("license_entitlement.id"), nullable=False)
    installation_id = Column(Integer, ForeignKey("software_installation.id"), nullable=True)
    person_id = Column(Integer, ForeignKey("person.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)
    quantity_consumed = Column(Numeric, nullable=False, default=1)
    allocated_from = Column(Date)
    allocated_to = Column(Date)


class SaasUsageSnapshot(TenantMixin, Base):
    __tablename__ = "saas_usage_snapshot"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "product_id",
            "person_id",
            "snapshot_date",
            name="uq_saas_usage_snapshot",
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("software_product.id"), nullable=False)
    person_id = Column(Integer, ForeignKey("person.id"), nullable=False)
    snapshot_date = Column(Date, nullable=False)
    last_login_at = Column(DateTime)
    activity_score = Column(Numeric)


class CloudAccount(TenantMixin, Base):
    __tablename__ = "cloud_account"
    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", "account_key", name="uq_cloud_account_key"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    provider = Column(String(20), nullable=False)  # aws/azure/gcp
    account_key = Column(String(180), nullable=False)
    name = Column(String(200))
    owner_org_unit_id = Column(Integer, ForeignKey("org_unit.id"), nullable=True)


class CloudResource(TenantMixin, Base):
    __tablename__ = "cloud_resource"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "cloud_account_id", "resource_key", name="uq_cloud_resource_key"
        ),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    cloud_account_id = Column(Integer, ForeignKey("cloud_account.id"), nullable=False)
    resource_type = Column(String(80), nullable=False)
    resource_key = Column(String(300), nullable=False)
    region = Column(String(80))
    status = Column(String(50))
    created_at = Column(DateTime)
    tags = Column(JSON)


class CloudResourceLink(TenantMixin, Base):
    __tablename__ = "cloud_resource_link"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cloud_resource_id = Column(Integer, ForeignKey("cloud_resource.id"), nullable=False)
    ci_id = Column(Integer, ForeignKey("ci.id"), nullable=True)
    asset_id = Column(Integer, ForeignKey("assets.id"), nullable=True)


class CloudCostLine(TenantMixin, Base):
    __tablename__ = "cloud_cost_line"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cloud_account_id = Column(Integer, ForeignKey("cloud_account.id"), nullable=False)
    cloud_resource_id = Column(Integer, ForeignKey("cloud_resource.id"), nullable=True)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    service = Column(String(100))
    cost_amount = Column(Numeric, nullable=False)
    currency = Column(String(10), nullable=False)
    cost_type = Column(String(50))


class AssetKdlMapping(Base):
    __tablename__ = "asset_kdl_mapping"

    asset_id = Column(Integer, ForeignKey("assets.id"), primary_key=True)
    kdl_prozess_id = Column(Integer, ForeignKey("kdl_prozesse.id"), primary_key=True)
