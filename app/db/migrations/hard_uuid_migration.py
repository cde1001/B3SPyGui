from __future__ import annotations

from uuid import uuid4

from sqlalchemy import inspect, text

from app.db.models.foundation_uuid import FoundationBase
import app.db.models.itam_uuid  # noqa: F401


SYSTEM_ROLES = {
    "TenantAdmin": ["*"],
    "AssetAdmin": [
        "asset.read",
        "asset.write",
        "assignment.read",
        "assignment.write",
        "location.read",
        "location.write",
        "status.read",
        "status.write",
    ],
    "CMDBAdmin": ["ci.read", "ci.write", "ci.relation.read", "ci.relation.write"],
    "SAMAdmin": ["sam.read", "sam.write"],
    "CloudFinOps": ["cloud.read", "cloud.write"],
    "ReadOnly": ["*.read"],
}

SYSTEM_PERMISSIONS = [
    ("asset.read", "Read assets"),
    ("asset.write", "Create/update assets"),
    ("assignment.read", "Read assignments"),
    ("assignment.write", "Create/update assignments"),
    ("location.read", "Read locations"),
    ("location.write", "Create/update locations"),
    ("status.read", "Read status history"),
    ("status.write", "Write status history"),
    ("ci.read", "Read CIs"),
    ("ci.write", "Write CIs"),
    ("ci.relation.read", "Read CI relations"),
    ("ci.relation.write", "Write CI relations"),
    ("sam.read", "Read SAM data"),
    ("sam.write", "Write SAM data"),
    ("cloud.read", "Read cloud data"),
    ("cloud.write", "Write cloud data"),
    ("tenant.read", "Read tenant data"),
    ("tenant.write", "Write tenant data"),
    ("*.read", "Wildcard read"),
    ("*", "Wildcard full access"),
]


def _scalar(sync_conn, sql: str, params: dict | None = None):
    row = sync_conn.execute(text(sql), params or {}).fetchone()
    return row[0] if row else None


def _table_exists(sync_conn, table: str) -> bool:
    return table in inspect(sync_conn).get_table_names()


def _table_columns(sync_conn, table: str) -> set[str]:
    return {r[1] for r in sync_conn.execute(text(f"PRAGMA table_info({table})")).fetchall()}


def _table_has_rows(sync_conn, table: str) -> bool:
    if not _table_exists(sync_conn, table):
        return False
    return _scalar(sync_conn, f"SELECT 1 FROM {table} LIMIT 1") is not None


def _normalize_slug(value: str | None, fallback: str) -> str:
    source = (value or "").strip().lower()
    out = []
    for ch in source:
        if ch.isalnum():
            out.append(ch)
        elif ch in {" ", "-", "_", "."}:
            out.append("-")
    slug = "".join(out).strip("-")
    return slug or fallback


def _asset_category(asset_type: str | None) -> str:
    key = (asset_type or "").strip().lower()
    if key in {"application", "database", "software"}:
        return "Software"
    if key in {"saassubscription", "saas"}:
        return "SaaS"
    if key in {"cloudresource", "cloud"}:
        return "Cloud"
    return "Hardware"


def _ensure_uuid_schema(sync_conn):
    # legacy model used audit_log with non-DDL layout; rename once.
    if _table_exists(sync_conn, "audit_log"):
        cols = _table_columns(sync_conn, "audit_log")
        if "audit_id" not in cols and not _table_exists(sync_conn, "audit_log_legacy"):
            sync_conn.execute(text("ALTER TABLE audit_log RENAME TO audit_log_legacy"))

    # Previous iterative schemas used the same table names with integer `id`.
    ddl_tables = [
        "org_unit",
        "person",
        "location",
        "asset_type",
        "asset_status_history",
        "asset_location_history",
        "asset_assignment",
        "asset_attr",
        "ci_type",
        "ci",
        "asset_ci_link",
        "ci_relation",
        "ci_identifier",
        "software_product",
        "license_entitlement",
        "software_installation",
        "license_allocation",
        "saas_usage_snapshot",
        "cloud_account",
        "cloud_resource",
        "cloud_resource_link",
        "cloud_cost_line",
    ]
    for table in ddl_tables:
        if not _table_exists(sync_conn, table):
            continue
        cols = _table_columns(sync_conn, table)
        if "id" not in cols:
            continue
        target = f"{table}_legacy"
        if _table_exists(sync_conn, target):
            idx = 2
            while _table_exists(sync_conn, f"{target}_{idx}"):
                idx += 1
            target = f"{target}_{idx}"
        sync_conn.execute(text(f"ALTER TABLE {table} RENAME TO {target}"))

    FoundationBase.metadata.create_all(sync_conn)


def _ensure_permissions_and_roles(sync_conn, tenant_id: str) -> dict[str, str]:
    for key, description in SYSTEM_PERMISSIONS:
        if not _scalar(sync_conn, "SELECT 1 FROM permission WHERE permission_key = :k", {"k": key}):
            sync_conn.execute(
                text("INSERT INTO permission(permission_key, description) VALUES (:k, :d)"),
                {"k": key, "d": description},
            )

    role_ids: dict[str, str] = {}
    for role_name, permissions in SYSTEM_ROLES.items():
        role_id = _scalar(
            sync_conn,
            "SELECT role_id FROM role WHERE tenant_id = :t AND name = :n",
            {"t": tenant_id, "n": role_name},
        )
        if role_id is None:
            role_id = str(uuid4())
            sync_conn.execute(
                text(
                    """
                    INSERT INTO role(tenant_id, role_id, name, description, is_system)
                    VALUES (:tenant_id, :role_id, :name, :description, 1)
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "role_id": role_id,
                    "name": role_name,
                    "description": f"System role {role_name}",
                },
            )
        role_ids[role_name] = role_id
        for permission_key in permissions:
            exists = _scalar(
                sync_conn,
                """
                SELECT 1 FROM role_permission
                WHERE tenant_id = :t AND role_id = :r AND permission_key = :p
                """,
                {"t": tenant_id, "r": role_id, "p": permission_key},
            )
            if not exists:
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO role_permission(tenant_id, role_id, permission_key)
                        VALUES (:t, :r, :p)
                        """
                    ),
                    {"t": tenant_id, "r": role_id, "p": permission_key},
                )
    return role_ids


def migrate_legacy_to_uuid(sync_conn):
    _ensure_uuid_schema(sync_conn)
    if not _table_exists(sync_conn, "tenants"):
        return
    if _table_has_rows(sync_conn, "tenant"):
        return

    legacy_tenants = sync_conn.execute(
        text("SELECT id, name, slug, is_active, created_at, updated_at FROM tenants ORDER BY id")
    ).mappings().all()
    if not legacy_tenants:
        return

    tenant_map: dict[int, str] = {}
    used_slugs: set[str] = set()

    for row in legacy_tenants:
        base_slug = _normalize_slug(row.get("slug") or row.get("name"), f"tenant-{row['id']}")
        slug = base_slug
        idx = 1
        while slug in used_slugs:
            idx += 1
            slug = f"{base_slug}-{idx}"
        used_slugs.add(slug)

        tenant_id = str(uuid4())
        tenant_map[row["id"]] = tenant_id
        sync_conn.execute(
            text(
                """
                INSERT INTO tenant(tenant_id, name, slug, status, created_at, updated_at)
                VALUES (:tenant_id, :name, :slug, :status, :created_at, :updated_at)
                """
            ),
            {
                "tenant_id": tenant_id,
                "name": row["name"],
                "slug": slug,
                "status": "active" if row.get("is_active", 1) else "suspended",
                "created_at": row.get("created_at") or None,
                "updated_at": row.get("updated_at") or None,
            },
        )

    role_map: dict[tuple[str, int], str] = {}
    legacy_permission_map: dict[int, str] = {}

    if _table_exists(sync_conn, "permissions"):
        perms = sync_conn.execute(text("SELECT id, codename, description FROM permissions")).mappings().all()
        for p in perms:
            legacy_permission_map[p["id"]] = p["codename"]
            if not _scalar(sync_conn, "SELECT 1 FROM permission WHERE permission_key = :k", {"k": p["codename"]}):
                sync_conn.execute(
                    text("INSERT INTO permission(permission_key, description) VALUES (:k, :d)"),
                    {"k": p["codename"], "d": p.get("description")},
                )

    legacy_roles = []
    if _table_exists(sync_conn, "roles"):
        legacy_roles = sync_conn.execute(
            text("SELECT id, name, display_name, description FROM roles ORDER BY id")
        ).mappings().all()

    for tenant_id in tenant_map.values():
        _ensure_permissions_and_roles(sync_conn, tenant_id)
        for lr in legacy_roles:
            existing = _scalar(
                sync_conn,
                "SELECT role_id FROM role WHERE tenant_id = :t AND name = :n",
                {"t": tenant_id, "n": lr["name"]},
            )
            role_id = existing or str(uuid4())
            if not existing:
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO role(tenant_id, role_id, name, description, is_system)
                        VALUES (:tenant_id, :role_id, :name, :description, 0)
                        """
                    ),
                    {
                        "tenant_id": tenant_id,
                        "role_id": role_id,
                        "name": lr["name"],
                        "description": lr.get("description") or lr.get("display_name"),
                    },
                )
            role_map[(tenant_id, lr["id"])] = role_id

    if _table_exists(sync_conn, "role_permissions") and legacy_permission_map:
        role_permissions = sync_conn.execute(
            text("SELECT role_id, permission_id FROM role_permissions")
        ).mappings().all()
        for tenant_id in tenant_map.values():
            for rp in role_permissions:
                role_id = role_map.get((tenant_id, rp["role_id"]))
                permission_key = legacy_permission_map.get(rp["permission_id"])
                if not role_id or not permission_key:
                    continue
                if not _scalar(
                    sync_conn,
                    """
                    SELECT 1 FROM role_permission
                    WHERE tenant_id = :t AND role_id = :r AND permission_key = :p
                    """,
                    {"t": tenant_id, "r": role_id, "p": permission_key},
                ):
                    sync_conn.execute(
                        text(
                            """
                            INSERT INTO role_permission(tenant_id, role_id, permission_key)
                            VALUES (:t, :r, :p)
                            """
                        ),
                        {"t": tenant_id, "r": role_id, "p": permission_key},
                    )

    user_map: dict[int, str] = {}
    user_tenant_map: dict[int, str] = {}

    if _table_exists(sync_conn, "users"):
        users = sync_conn.execute(
            text(
                """
                SELECT id, tenant_id, email, password_hash, display_name, is_active, last_login, created_at
                FROM users ORDER BY id
                """
            )
        ).mappings().all()
        seen_default: set[str] = set()
        for u in users:
            tenant_id = tenant_map.get(u["tenant_id"])
            if tenant_id is None:
                continue
            email = (u.get("email") or "").strip().lower() or f"legacy-user-{u['id']}@invalid.local"
            user_id = _scalar(sync_conn, "SELECT user_id FROM user_account WHERE email = :e", {"e": email})
            if user_id is None:
                user_id = str(uuid4())
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO user_account(user_id, email, password_hash, display_name, status, created_at)
                        VALUES (:user_id, :email, :password_hash, :display_name, :status, :created_at)
                        """
                    ),
                    {
                        "user_id": user_id,
                        "email": email,
                        "password_hash": u.get("password_hash"),
                        "display_name": u.get("display_name"),
                        "status": "active" if u.get("is_active", 1) else "disabled",
                        "created_at": u.get("created_at") or None,
                    },
                )

            if not _scalar(
                sync_conn,
                "SELECT 1 FROM tenant_membership WHERE tenant_id = :t AND user_id = :u",
                {"t": tenant_id, "u": user_id},
            ):
                is_default = 0 if user_id in seen_default else 1
                seen_default.add(user_id)
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO tenant_membership(
                          tenant_id, user_id, member_status, is_default, created_at, last_seen_at
                        ) VALUES (:tenant_id, :user_id, :member_status, :is_default, :created_at, :last_seen_at)
                        """
                    ),
                    {
                        "tenant_id": tenant_id,
                        "user_id": user_id,
                        "member_status": "active" if u.get("is_active", 1) else "suspended",
                        "is_default": is_default,
                        "created_at": u.get("created_at") or None,
                        "last_seen_at": u.get("last_login") or None,
                    },
                )

            user_map[u["id"]] = user_id
            user_tenant_map[u["id"]] = tenant_id

    if _table_exists(sync_conn, "user_roles"):
        user_roles = sync_conn.execute(text("SELECT user_id, role_id FROM user_roles")).mappings().all()
        for ur in user_roles:
            user_id = user_map.get(ur["user_id"])
            tenant_id = user_tenant_map.get(ur["user_id"])
            role_id = role_map.get((tenant_id, ur["role_id"])) if tenant_id else None
            if not user_id or not tenant_id or not role_id:
                continue
            if not _scalar(
                sync_conn,
                """
                SELECT 1 FROM membership_role
                WHERE tenant_id = :t AND user_id = :u AND role_id = :r
                """,
                {"t": tenant_id, "u": user_id, "r": role_id},
            ):
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO membership_role(tenant_id, user_id, role_id)
                        VALUES (:t, :u, :r)
                        """
                    ),
                    {"t": tenant_id, "u": user_id, "r": role_id},
                )

    org_map: dict[str, str] = {}
    for tenant_id in tenant_map.values():
        org_id = str(uuid4())
        org_map[tenant_id] = org_id
        sync_conn.execute(
            text(
                """
                INSERT INTO org_unit(tenant_id, org_unit_id, name, cost_center, parent_org_unit_id)
                VALUES (:tenant_id, :org_unit_id, :name, :cost_center, NULL)
                """
            ),
            {
                "tenant_id": tenant_id,
                "org_unit_id": org_id,
                "name": "Legacy Default Org",
                "cost_center": "LEGACY",
            },
        )

    for legacy_user_id, user_id in user_map.items():
        tenant_id = user_tenant_map[legacy_user_id]
        display_name = _scalar(sync_conn, "SELECT display_name FROM users WHERE id = :id", {"id": legacy_user_id})
        email = _scalar(sync_conn, "SELECT email FROM users WHERE id = :id", {"id": legacy_user_id})
        sync_conn.execute(
            text(
                """
                INSERT INTO person(tenant_id, person_id, display_name, email, org_unit_id, user_id)
                VALUES (:tenant_id, :person_id, :display_name, :email, :org_unit_id, :user_id)
                """
            ),
            {
                "tenant_id": tenant_id,
                "person_id": user_id,
                "display_name": display_name or email or f"User {legacy_user_id}",
                "email": (email or "").strip().lower() or None,
                "org_unit_id": org_map[tenant_id],
                "user_id": user_id,
            },
        )

    if not _table_exists(sync_conn, "assets"):
        return

    type_map: dict[tuple[str, str], str] = {}
    location_map: dict[tuple[str, str], str] = {}
    assets = sync_conn.execute(text("SELECT * FROM assets ORDER BY id")).mappings().all()

    for a in assets:
        tenant_id = tenant_map.get(a.get("tenant_id"))
        if tenant_id is None:
            continue

        legacy_type = (a.get("asset_type") or "legacy_asset").strip()
        type_key = (tenant_id, legacy_type)
        asset_type_id = type_map.get(type_key)
        if asset_type_id is None:
            asset_type_id = str(uuid4())
            type_map[type_key] = asset_type_id
            sync_conn.execute(
                text(
                    """
                    INSERT INTO asset_type(tenant_id, asset_type_id, name, category)
                    VALUES (:tenant_id, :asset_type_id, :name, :category)
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "asset_type_id": asset_type_id,
                    "name": legacy_type,
                    "category": _asset_category(legacy_type),
                },
            )

        location_id = None
        standort = (a.get("standort") or "").strip()
        if standort:
            location_key = (tenant_id, standort)
            location_id = location_map.get(location_key)
            if location_id is None:
                location_id = str(uuid4())
                location_map[location_key] = location_id
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO location(tenant_id, location_id, site, building, room, country)
                        VALUES (:tenant_id, :location_id, :site, NULL, NULL, NULL)
                        """
                    ),
                    {"tenant_id": tenant_id, "location_id": location_id, "site": standort},
                )

        custodian_person_id = None
        if a.get("eigentuemer_id") in user_map:
            custodian_person_id = user_map[a["eigentuemer_id"]]

        asset_id = str(uuid4())
        asset_tag = (a.get("asset_tag") or "").strip() or f"AST-{a.get('id')}"
        status = (a.get("status") or "").strip() or ("in_use" if a.get("is_active", 1) else "retired")
        created_at = a.get("created_at") or None

        sync_conn.execute(
            text(
                """
                INSERT INTO asset(
                  tenant_id, asset_id, asset_tag, asset_type_id, status, serial_number,
                  owner_org_unit_id, custodian_person_id, supplier_name, purchase_date,
                  warranty_end, location_id, created_at
                ) VALUES (
                  :tenant_id, :asset_id, :asset_tag, :asset_type_id, :status, :serial_number,
                  :owner_org_unit_id, :custodian_person_id, :supplier_name, :purchase_date,
                  :warranty_end, :location_id, :created_at
                )
                """
            ),
            {
                "tenant_id": tenant_id,
                "asset_id": asset_id,
                "asset_tag": asset_tag,
                "asset_type_id": asset_type_id,
                "status": status,
                "serial_number": a.get("serial_number"),
                "owner_org_unit_id": org_map[tenant_id],
                "custodian_person_id": custodian_person_id,
                "supplier_name": a.get("supplier_name"),
                "purchase_date": a.get("purchase_date"),
                "warranty_end": a.get("warranty_end"),
                "location_id": location_id,
                "created_at": created_at,
            },
        )

        valid_from = created_at or "1970-01-01T00:00:00"
        sync_conn.execute(
            text(
                """
                INSERT INTO asset_status_history(
                  tenant_id, asset_id, status, valid_from, valid_to, changed_by_person_id, reason
                ) VALUES (:tenant_id, :asset_id, :status, :valid_from, NULL, :changed_by_person_id, :reason)
                """
            ),
            {
                "tenant_id": tenant_id,
                "asset_id": asset_id,
                "status": status,
                "valid_from": valid_from,
                "changed_by_person_id": custodian_person_id,
                "reason": "Migrated from legacy assets table",
            },
        )

        if location_id:
            sync_conn.execute(
                text(
                    """
                    INSERT INTO asset_location_history(tenant_id, asset_id, location_id, valid_from, valid_to)
                    VALUES (:tenant_id, :asset_id, :location_id, :valid_from, NULL)
                    """
                ),
                {
                    "tenant_id": tenant_id,
                    "asset_id": asset_id,
                    "location_id": location_id,
                    "valid_from": valid_from,
                },
            )

        if a.get("name"):
            sync_conn.execute(
                text(
                    """
                    INSERT INTO asset_attr(tenant_id, asset_id, key, value_text)
                    VALUES (:tenant_id, :asset_id, 'legacy_name', :value_text)
                    """
                ),
                {"tenant_id": tenant_id, "asset_id": asset_id, "value_text": a.get("name")},
            )
        if a.get("beschreibung"):
            sync_conn.execute(
                text(
                    """
                    INSERT INTO asset_attr(tenant_id, asset_id, key, value_text)
                    VALUES (:tenant_id, :asset_id, 'legacy_description', :value_text)
                    """
                ),
                {"tenant_id": tenant_id, "asset_id": asset_id, "value_text": a.get("beschreibung")},
            )
        for key in ["schutzbedarf_v", "schutzbedarf_i", "schutzbedarf_a"]:
            if a.get(key) is not None:
                sync_conn.execute(
                    text(
                        """
                        INSERT INTO asset_attr(tenant_id, asset_id, key, value_num)
                        VALUES (:tenant_id, :asset_id, :key, :value_num)
                        """
                    ),
                    {
                        "tenant_id": tenant_id,
                        "asset_id": asset_id,
                        "key": key,
                        "value_num": a.get(key),
                    },
                )


def ensure_uuid_foundation_and_migrate(sync_conn):
    migrate_legacy_to_uuid(sync_conn)
