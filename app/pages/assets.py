from datetime import date, datetime

from nicegui import ui
from sqlalchemy import select

from app.auth.session import current_tenant_id
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.asset import (
    Asset,
    AssetLocationHistory,
    AssetStatusHistory,
    AssetType,
    Location,
    OrgUnit,
    Person,
)
from app.db.models.user import User

LEGACY_ASSET_TYPES = {
    "application": "Anwendung",
    "server": "Server",
    "network": "Netzwerk",
    "database": "Datenbank",
    "medical_device": "Medizingeraet",
    "workstation": "Arbeitsplatz",
    "infrastructure": "Infrastruktur",
    "other": "Sonstiges",
}

DEFAULT_ASSET_TYPES = [
    ("Laptop", "Hardware"),
    ("Server", "Hardware"),
    ("Switch", "Hardware"),
    ("Mobile", "Hardware"),
    ("CloudResource", "Cloud"),
    ("SaaSSubscription", "SaaS"),
    ("Software", "Software"),
]

ASSET_STATUS = {
    "ordered": "Bestellt",
    "in_stock": "Im Lager",
    "in_use": "In Nutzung",
    "repair": "In Reparatur",
    "retired": "Ausgemustert",
    "disposed": "Entsorgt",
}

SCHUTZBEDARF_LABELS = {0: "Nicht bewertet", 1: "Normal", 2: "Hoch", 3: "Sehr hoch"}


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _to_int(value) -> int | None:
    if value in (None, "", 0, "0"):
        return None
    return int(value)


def _format_date(value: date | None) -> str:
    return value.isoformat() if value else ""


def _location_label(location: Location) -> str:
    chunks = [location.site, location.building, location.room]
    return " / ".join([c for c in chunks if c]) or "Unbekannt"


def _generate_tag(name: str, asset_id: int | None = None) -> str:
    stem = "".join(ch for ch in name.upper() if ch.isalnum())[:8] or "ASSET"
    suffix = f"{asset_id:04d}" if asset_id else datetime.utcnow().strftime("%H%M%S")
    return f"{stem}-{suffix}"


async def _ensure_asset_reference_data(session, tenant_id: int):
    asset_types = (
        await session.execute(select(AssetType).where(AssetType.tenant_id == tenant_id).limit(1))
    ).scalar_one_or_none()
    if asset_types is None:
        for name, category in DEFAULT_ASSET_TYPES:
            session.add(AssetType(tenant_id=tenant_id, name=name, category=category))

    org_unit = (
        await session.execute(select(OrgUnit).where(OrgUnit.tenant_id == tenant_id).limit(1))
    ).scalar_one_or_none()
    if org_unit is None:
        session.add(
            OrgUnit(
                tenant_id=tenant_id,
                name="Default Organisation",
                cost_center="GEN",
            )
        )

    location = (
        await session.execute(select(Location).where(Location.tenant_id == tenant_id).limit(1))
    ).scalar_one_or_none()
    if location is None:
        session.add(
            Location(
                tenant_id=tenant_id,
                site="Hauptstandort",
                building="A",
                room="IT",
                country="DE",
            )
        )

    users = (
        await session.execute(
            select(User).where(User.tenant_id == tenant_id, User.is_active == True)
        )
    ).scalars().all()
    persons = (
        await session.execute(select(Person).where(Person.tenant_id == tenant_id))
    ).scalars().all()
    person_by_email = {(p.email or "").lower(): p for p in persons}
    for user in users:
        user_email = (user.email or "").lower()
        person = person_by_email.get(user_email)
        if person is None:
            session.add(
                Person(
                    tenant_id=tenant_id,
                    display_name=user.display_name,
                    email=user.email,
                )
            )
        elif person.display_name != user.display_name:
            person.display_name = user.display_name


async def _record_status_history(session, tenant_id: int, asset_id: int, status: str):
    open_entry = (
        await session.execute(
            select(AssetStatusHistory)
            .where(
                AssetStatusHistory.tenant_id == tenant_id,
                AssetStatusHistory.asset_id == asset_id,
                AssetStatusHistory.valid_to.is_(None),
            )
            .order_by(AssetStatusHistory.valid_from.desc())
        )
    ).scalars().first()

    if open_entry and open_entry.status == status:
        return

    now = datetime.utcnow()
    if open_entry:
        open_entry.valid_to = now

    session.add(
        AssetStatusHistory(
            tenant_id=tenant_id,
            asset_id=asset_id,
            status=status,
            valid_from=now,
        )
    )


async def _record_location_history(session, tenant_id: int, asset_id: int, location_id: int | None):
    open_entry = (
        await session.execute(
            select(AssetLocationHistory)
            .where(
                AssetLocationHistory.tenant_id == tenant_id,
                AssetLocationHistory.asset_id == asset_id,
                AssetLocationHistory.valid_to.is_(None),
            )
            .order_by(AssetLocationHistory.valid_from.desc())
        )
    ).scalars().first()

    if location_id is None:
        if open_entry:
            open_entry.valid_to = datetime.utcnow()
        return

    if open_entry and open_entry.location_id == location_id:
        return

    now = datetime.utcnow()
    if open_entry:
        open_entry.valid_to = now

    session.add(
        AssetLocationHistory(
            tenant_id=tenant_id,
            asset_id=asset_id,
            location_id=location_id,
            valid_from=now,
        )
    )


@ui.page("/assets")
async def assets_page():
    detail_drawer = ui.right_drawer(value=False).classes("detail-drawer w-[728px]")
    content = page_layout("Asset-Management", current_path="/assets")

    tid = current_tenant_id()
    if tid is None:
        ui.navigate.to("/login")
        return

    async with async_session() as s:
        await _ensure_asset_reference_data(s, tid)
        await s.commit()

        assets = (
            await s.execute(select(Asset).where(Asset.tenant_id == tid).order_by(Asset.name))
        ).scalars().all()
        asset_types = (
            await s.execute(select(AssetType).where(AssetType.tenant_id == tid).order_by(AssetType.name))
        ).scalars().all()
        org_units = (
            await s.execute(select(OrgUnit).where(OrgUnit.tenant_id == tid).order_by(OrgUnit.name))
        ).scalars().all()
        persons = (
            await s.execute(select(Person).where(Person.tenant_id == tid).order_by(Person.display_name))
        ).scalars().all()
        locations = (
            await s.execute(select(Location).where(Location.tenant_id == tid).order_by(Location.site))
        ).scalars().all()
        users = (
            await s.execute(select(User).where(User.tenant_id == tid, User.is_active == True))
        ).scalars().all()

    asset_type_by_id = {t.id: t.name for t in asset_types}
    org_unit_by_id = {o.id: o.name for o in org_units}
    person_by_id = {p.id: p.display_name for p in persons}
    user_by_id = {u.id: u.display_name for u in users}
    location_by_id = {l.id: _location_label(l) for l in locations}

    rows = []
    for a in assets:
        type_label = asset_type_by_id.get(a.asset_type_id)
        if not type_label:
            type_label = LEGACY_ASSET_TYPES.get(a.asset_type, a.asset_type or "Unbekannt")

        owner_label = org_unit_by_id.get(a.owner_org_unit_id)
        if not owner_label:
            owner_label = user_by_id.get(a.eigentuemer_id, "-")

        rows.append(
            {
                "id": a.id,
                "name": a.name,
                "asset_tag": a.asset_tag or _generate_tag(a.name, a.id),
                "asset_type": type_label,
                "status": ASSET_STATUS.get(a.status or "", a.status or ("Aktiv" if a.is_active else "Inaktiv")),
                "serial_number": a.serial_number or "",
                "owner_org": owner_label,
                "custodian": person_by_id.get(a.custodian_person_id, "-"),
                "standort": location_by_id.get(a.location_id, a.standort or "-"),
                "supplier_name": a.supplier_name or "",
                "purchase_date": _format_date(a.purchase_date),
                "warranty_end": _format_date(a.warranty_end),
                "beschreibung": a.beschreibung or "",
                "schutzbedarf_v": SCHUTZBEDARF_LABELS.get(a.schutzbedarf_v, "?"),
                "schutzbedarf_i": SCHUTZBEDARF_LABELS.get(a.schutzbedarf_i, "?"),
                "schutzbedarf_a": SCHUTZBEDARF_LABELS.get(a.schutzbedarf_a, "?"),
            }
        )

    with content:
        with ui.row().classes("w-full items-center mb-1"):
            ui.badge(f"Assets: {len(rows)}", color="primary").classes("px-3 py-1")
            ui.space()
            ui.button("Neues Asset", icon="add", on_click=lambda: open_asset_dialog(None)).props(
                "color=primary dense"
            )

        grid = ui.aggrid(
            {
                "columnDefs": [
                    {
                        "headerName": "Name",
                        "field": "name",
                        "flex": 1,
                        "sort": "asc",
                        "cellStyle": {"fontWeight": "700"},
                    },
                    {"headerName": "Asset-Tag", "field": "asset_tag", "width": 150},
                    {"headerName": "Typ", "field": "asset_type", "width": 140},
                    {"headerName": "Status", "field": "status", "width": 120},
                    {"headerName": "Seriennr.", "field": "serial_number", "width": 140},
                    {"headerName": "Owner", "field": "owner_org", "width": 150},
                    {"headerName": "Custodian", "field": "custodian", "width": 150},
                    {"headerName": "Standort", "field": "standort", "width": 170},
                ],
                "defaultColDef": {
                    "sortable": True,
                    "filter": True,
                    "resizable": True,
                    "floatingFilter": True,
                },
                "rowData": rows,
                "pagination": True,
                "paginationPageSize": 20,
                "rowSelection": "single",
                "animateRows": True,
            },
            auto_size_columns=False,
        ).classes("w-full").style("height: 800px")

    async def show_detail(e):
        row = e.args["data"]
        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes("p-4 gap-3"):
                ui.label(row["name"]).classes("detail-title")
                with ui.row().classes("gap-2"):
                    ui.badge(row["asset_type"], color="primary")
                    ui.badge(row["status"], color="secondary")
                ui.separator()
                with ui.grid(columns=2).classes("w-full gap-2"):
                    ui.label("Asset-Tag").classes("detail-label")
                    ui.label(row["asset_tag"]).classes("detail-text")
                    ui.label("Seriennummer").classes("detail-label")
                    ui.label(row["serial_number"] or "-").classes("detail-text")
                    ui.label("Organisation").classes("detail-label")
                    ui.label(row["owner_org"] or "-").classes("detail-text")
                    ui.label("Custodian").classes("detail-label")
                    ui.label(row["custodian"] or "-").classes("detail-text")
                    ui.label("Standort").classes("detail-label")
                    ui.label(row["standort"] or "-").classes("detail-text")
                    ui.label("Lieferant").classes("detail-label")
                    ui.label(row["supplier_name"] or "-").classes("detail-text")
                    ui.label("Kaufdatum").classes("detail-label")
                    ui.label(row["purchase_date"] or "-").classes("detail-text")
                    ui.label("Garantieende").classes("detail-label")
                    ui.label(row["warranty_end"] or "-").classes("detail-text")
                ui.separator()
                ui.label("Beschreibung").classes("detail-label")
                ui.label(row["beschreibung"] or "-").classes("detail-text")
                ui.separator()
                ui.label("Schutzbedarf").classes("detail-label")
                with ui.row().classes("gap-4"):
                    ui.badge(f'V: {row["schutzbedarf_v"]}', color="blue")
                    ui.badge(f'I: {row["schutzbedarf_i"]}', color="blue")
                    ui.badge(f'A: {row["schutzbedarf_a"]}', color="blue")
                with ui.row().classes("w-full justify-end gap-2 mt-3"):
                    ui.button("Bearbeiten", icon="edit", on_click=lambda: open_asset_dialog(row["id"])).props(
                        "color=primary"
                    )
                    ui.button("Schliessen", icon="close", on_click=lambda: detail_drawer.set_value(False)).props(
                        "flat dense color=primary"
                    )
        detail_drawer.set_value(True)

    grid.on("cellDoubleClicked", show_detail)

    async def open_asset_dialog(asset_id: int | None):
        async with async_session() as s:
            await _ensure_asset_reference_data(s, tid)
            await s.commit()

            existing = None
            if asset_id:
                existing = (
                    await s.execute(select(Asset).where(Asset.id == asset_id, Asset.tenant_id == tid))
                ).scalar_one_or_none()

            asset_types = (
                await s.execute(select(AssetType).where(AssetType.tenant_id == tid).order_by(AssetType.name))
            ).scalars().all()
            org_units = (
                await s.execute(select(OrgUnit).where(OrgUnit.tenant_id == tid).order_by(OrgUnit.name))
            ).scalars().all()
            persons = (
                await s.execute(select(Person).where(Person.tenant_id == tid).order_by(Person.display_name))
            ).scalars().all()
            locations = (
                await s.execute(select(Location).where(Location.tenant_id == tid).order_by(Location.site))
            ).scalars().all()

        type_options = {t.id: f"{t.name} ({t.category})" for t in asset_types}
        type_name_by_id = {t.id: t.name for t in asset_types}
        type_id_by_name = {t.name.lower(): t.id for t in asset_types}
        owner_options = {o.id: o.name for o in org_units}
        person_options = {0: "- Kein Custodian -"} | {p.id: p.display_name for p in persons}
        location_options = {0: "- Kein Standort -"} | {l.id: _location_label(l) for l in locations}

        default_owner_id = next(iter(owner_options.keys()), None)
        selected_type = None
        if existing:
            selected_type = existing.asset_type_id
            if selected_type is None:
                selected_type = type_id_by_name.get((existing.asset_type or "").lower())

        with ui.dialog() as dlg, ui.card().classes("w-full").style("max-width: 1118px; min-height: 720px"):
            ui.label("Asset bearbeiten" if existing else "Neues Asset").classes("app-page-title mb-2")

            with ui.row().classes("w-full gap-4"):
                name_input = ui.input("Name", value=existing.name if existing else "").classes("flex-[2]").props("outlined")
                tag_input = ui.input(
                    "Asset-Tag",
                    value=existing.asset_tag if existing and existing.asset_tag else "",
                ).classes("flex-1").props("outlined")

            with ui.row().classes("w-full gap-4"):
                type_select = ui.select(
                    type_options,
                    label="Typ",
                    value=selected_type if selected_type in type_options else next(iter(type_options), None),
                ).classes("flex-1").props("outlined")
                status_select = ui.select(
                    ASSET_STATUS,
                    label="Status",
                    value=existing.status if existing and existing.status else "in_stock",
                ).classes("flex-1").props("outlined")
                serial_input = ui.input(
                    "Seriennummer", value=existing.serial_number if existing else ""
                ).classes("flex-1").props("outlined")

            beschr_input = ui.textarea(
                "Beschreibung", value=existing.beschreibung if existing else ""
            ).classes("w-full").props("outlined rows=2")

            with ui.row().classes("w-full gap-4"):
                owner_select = ui.select(
                    owner_options,
                    label="Owner-Organisation",
                    value=(
                        existing.owner_org_unit_id
                        if existing and existing.owner_org_unit_id in owner_options
                        else default_owner_id
                    ),
                ).classes("flex-1").props("outlined")
                custodian_select = ui.select(
                    person_options,
                    label="Custodian (Person)",
                    value=existing.custodian_person_id if existing and existing.custodian_person_id else 0,
                ).classes("flex-1").props("outlined")
                location_select = ui.select(
                    location_options,
                    label="Standort",
                    value=existing.location_id if existing and existing.location_id else 0,
                ).classes("flex-1").props("outlined")

            with ui.row().classes("w-full gap-4"):
                supplier_input = ui.input(
                    "Lieferant", value=existing.supplier_name if existing else ""
                ).classes("flex-1").props("outlined")
                purchase_input = ui.input(
                    "Kaufdatum", value=_format_date(existing.purchase_date) if existing else ""
                ).classes("flex-1").props("type=date outlined")
                warranty_input = ui.input(
                    "Garantieende", value=_format_date(existing.warranty_end) if existing else ""
                ).classes("flex-1").props("type=date outlined")

            with ui.row().classes("w-full gap-4"):
                sv = ui.select(
                    SCHUTZBEDARF_LABELS,
                    label="Schutzbedarf V",
                    value=existing.schutzbedarf_v if existing else 0,
                ).classes("flex-1").props("outlined")
                si = ui.select(
                    SCHUTZBEDARF_LABELS,
                    label="Schutzbedarf I",
                    value=existing.schutzbedarf_i if existing else 0,
                ).classes("flex-1").props("outlined")
                sa = ui.select(
                    SCHUTZBEDARF_LABELS,
                    label="Schutzbedarf A",
                    value=existing.schutzbedarf_a if existing else 0,
                ).classes("flex-1").props("outlined")

            standort_input = ui.input(
                "Freitext-Standort (Legacy)",
                value=existing.standort if existing else "",
            ).classes("w-full").props("outlined")

            with ui.row().classes("w-full justify-end gap-2 mt-3"):
                ui.button("Abbrechen", on_click=dlg.close).props("flat color=dark")
                ui.button(
                    "Speichern",
                    icon="save",
                    on_click=lambda: save_asset(
                        dlg,
                        asset_id,
                        name_input,
                        tag_input,
                        type_select,
                        status_select,
                        serial_input,
                        beschr_input,
                        owner_select,
                        custodian_select,
                        location_select,
                        supplier_input,
                        purchase_input,
                        warranty_input,
                        standort_input,
                        sv,
                        si,
                        sa,
                        type_name_by_id,
                        location_options,
                    ),
                ).props("color=primary")

        dlg.open()

    async def save_asset(
        dlg,
        asset_id,
        name_input,
        tag_input,
        type_select,
        status_select,
        serial_input,
        beschr_input,
        owner_select,
        custodian_select,
        location_select,
        supplier_input,
        purchase_input,
        warranty_input,
        standort_input,
        sv,
        si,
        sa,
        type_name_by_id,
        location_options,
    ):
        name = (name_input.value or "").strip()
        if not name:
            ui.notify("Name ist erforderlich", type="warning")
            return

        owner_org_unit_id = _to_int(owner_select.value)
        if owner_org_unit_id is None:
            ui.notify("Owner-Organisation ist erforderlich", type="warning")
            return

        status_key = status_select.value or "in_stock"
        location_id = _to_int(location_select.value)
        custodian_person_id = _to_int(custodian_select.value)
        type_id = _to_int(type_select.value)

        try:
            purchase_date = _parse_date(purchase_input.value)
            warranty_end = _parse_date(warranty_input.value)
        except ValueError:
            ui.notify("Datum ungueltig. Bitte YYYY-MM-DD verwenden.", type="warning")
            return

        async with async_session() as s:
            if asset_id:
                asset = (
                    await s.execute(select(Asset).where(Asset.id == asset_id, Asset.tenant_id == tid))
                ).scalar_one()
            else:
                asset = Asset(tenant_id=tid)
                s.add(asset)

            asset.name = name
            asset.asset_type_id = type_id
            asset.asset_type = (
                type_name_by_id[type_id].lower().replace(" ", "_")
                if type_id in type_name_by_id
                else asset.asset_type or "other"
            )
            asset.status = status_key
            asset.serial_number = (serial_input.value or "").strip() or None
            asset.owner_org_unit_id = owner_org_unit_id
            asset.custodian_person_id = custodian_person_id
            asset.location_id = location_id
            asset.supplier_name = (supplier_input.value or "").strip() or None
            asset.purchase_date = purchase_date
            asset.warranty_end = warranty_end
            asset.beschreibung = (beschr_input.value or "").strip() or None
            asset.schutzbedarf_v = sv.value
            asset.schutzbedarf_i = si.value
            asset.schutzbedarf_a = sa.value
            asset.is_active = status_key not in {"retired", "disposed"}

            legacy_location = (standort_input.value or "").strip()
            if location_id is not None:
                asset.standort = location_options.get(location_id, legacy_location) or None
            else:
                asset.standort = legacy_location or None

            await s.flush()

            asset.asset_tag = (tag_input.value or "").strip() or _generate_tag(name, asset.id)

            await _record_status_history(s, tid, asset.id, status_key)
            await _record_location_history(s, tid, asset.id, location_id)
            await s.commit()

        dlg.close()
        ui.notify("Asset gespeichert", type="positive")
        ui.navigate.to("/assets")
