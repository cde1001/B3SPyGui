from __future__ import annotations

from datetime import date

from nicegui import ui
from sqlalchemy import func, select

from app.auth.session import current_tenant_id, has_any_role
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.audit import Audit, AuditFinding

AUDIT_TYPE_LABELS = {
    "intern": "Intern",
    "extern": "Extern",
    "bsi_8a": "BSI 8a",
    "rezertifizierung": "Rezertifizierung",
}

AUDIT_STATUS_LABELS = {
    "geplant": "Geplant",
    "in_durchfuehrung": "In Durchfuehrung",
    "abgeschlossen": "Abgeschlossen",
    "nachbereitung": "Nachbereitung",
}


def _parse_iso_date(raw_value: str | None, field_name: str) -> date | None:
    value = (raw_value or "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} muss im Format YYYY-MM-DD sein.") from exc


def _format_date(value: date | None) -> str:
    if not value:
        return ""
    return value.strftime("%d.%m.%Y")


@ui.page("/audit")
async def audit_page():
    content = page_layout("Audit-Management", current_path="/audit")

    if not has_any_role("admin", "isb", "auditor"):
        with content:
            ui.label("Keine Berechtigung fuer diese Seite.").classes("text-red-700")
        return

    tenant_id = current_tenant_id()
    if not tenant_id:
        with content:
            ui.label("Kein Tenant aktiv. Bitte neu anmelden.").classes("text-red-700")
        return

    async with async_session() as session:
        audits_result = await session.execute(
            select(Audit)
            .where(Audit.tenant_id == tenant_id)
            .order_by(Audit.geplant_datum.desc(), Audit.id.desc())
        )
        audits = audits_result.scalars().all()

        finding_count_result = await session.execute(
            select(AuditFinding.audit_id, func.count(AuditFinding.id))
            .where(AuditFinding.tenant_id == tenant_id)
            .group_by(AuditFinding.audit_id)
        )
        finding_count_map = {audit_id: count for audit_id, count in finding_count_result.all()}

        open_findings = (
            await session.execute(
                select(func.count(AuditFinding.id)).where(
                    AuditFinding.tenant_id == tenant_id,
                    AuditFinding.status.in_(["offen", "in_bearbeitung"]),
                )
            )
        ).scalar() or 0

    rows = []
    for audit in audits:
        rows.append(
            {
                "id": audit.id,
                "titel": audit.titel,
                "audit_type": AUDIT_TYPE_LABELS.get(audit.audit_type, audit.audit_type),
                "status": AUDIT_STATUS_LABELS.get(audit.status or "", audit.status or "-"),
                "status_key": audit.status or "",
                "geplant_datum": _format_date(audit.geplant_datum),
                "durchfuehrungs_datum": _format_date(audit.durchfuehrungs_datum),
                "auditor": audit.auditor or "",
                "findings": finding_count_map.get(audit.id, 0),
                "bemerkung": audit.bemerkung or "",
            }
        )

    with content:
        with ui.row().classes("w-full items-center mb-1"):
            ui.badge(f"Audits: {len(rows)}", color="primary").classes("px-3 py-1")
            ui.badge(f"Offene Findings: {open_findings}", color="red").classes("px-3 py-1")
            ui.space()
            ui.button("Neues Audit", icon="add", on_click=lambda: open_audit_dialog(None)).props("color=primary dense")

        grid = ui.aggrid(
            {
                "columnDefs": [
                    {"headerName": "Titel", "field": "titel", "flex": 1, "sort": "asc"},
                    {"headerName": "Typ", "field": "audit_type", "width": 140},
                    {"headerName": "Status", "field": "status", "width": 170},
                    {"headerName": "Geplant", "field": "geplant_datum", "width": 120},
                    {"headerName": "Durchgefuehrt", "field": "durchfuehrungs_datum", "width": 130},
                    {"headerName": "Auditor", "field": "auditor", "width": 170},
                    {"headerName": "Findings", "field": "findings", "width": 100},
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

        if not rows:
            ui.label("Noch keine Audits vorhanden.").classes("text-sm")

    async def save_audit(dialog, audit_id, titel_input, type_select, status_select, geplant_input, durchgef_input, auditor_input, bemerkung_input):
        titel = (titel_input.value or "").strip()
        if not titel:
            ui.notify("Titel ist erforderlich.", type="warning")
            return

        try:
            geplant_datum = _parse_iso_date(geplant_input.value, "Geplantes Datum")
            durchgef_datum = _parse_iso_date(durchgef_input.value, "Durchfuehrungsdatum")
        except ValueError as err:
            ui.notify(str(err), type="warning")
            return

        async with async_session() as session:
            if audit_id:
                audit = (
                    await session.execute(
                        select(Audit).where(
                            Audit.id == audit_id,
                            Audit.tenant_id == tenant_id,
                        )
                    )
                ).scalar_one_or_none()
                if not audit:
                    ui.notify("Audit nicht gefunden.", type="warning")
                    return
            else:
                audit = Audit(tenant_id=tenant_id)
                session.add(audit)

            audit.titel = titel
            audit.audit_type = type_select.value
            audit.status = status_select.value
            audit.geplant_datum = geplant_datum
            audit.durchfuehrungs_datum = durchgef_datum
            audit.auditor = (auditor_input.value or "").strip() or None
            audit.bemerkung = (bemerkung_input.value or "").strip() or None
            await session.commit()

        dialog.close()
        ui.notify("Audit gespeichert.", type="positive")
        ui.navigate.to("/audit")

    async def open_audit_dialog(audit_id: int | None):
        existing = None
        if audit_id:
            async with async_session() as session:
                existing = (
                    await session.execute(
                        select(Audit).where(Audit.id == audit_id, Audit.tenant_id == tenant_id)
                    )
                ).scalar_one_or_none()

        with ui.dialog() as dialog, ui.card().classes("w-full").style("max-width: 832px; min-height: 670px"):
            ui.label("Audit bearbeiten" if existing else "Neues Audit").classes("app-page-title mb-2")

            titel_input = ui.input("Titel", value=existing.titel if existing else "").classes("w-full").props("outlined")
            type_select = ui.select(
                AUDIT_TYPE_LABELS,
                label="Audit-Typ",
                value=existing.audit_type if existing else "intern",
            ).classes("w-full").props("outlined")
            status_select = ui.select(
                AUDIT_STATUS_LABELS,
                label="Status",
                value=existing.status if existing else "geplant",
            ).classes("w-full").props("outlined")

            with ui.row().classes("w-full gap-3"):
                geplant_input = ui.input(
                    "Geplantes Datum (YYYY-MM-DD)",
                    value=existing.geplant_datum.isoformat() if existing and existing.geplant_datum else "",
                ).classes("flex-1").props("outlined")
                durchgef_input = ui.input(
                    "Durchfuehrung (YYYY-MM-DD)",
                    value=existing.durchfuehrungs_datum.isoformat() if existing and existing.durchfuehrungs_datum else "",
                ).classes("flex-1").props("outlined")

            auditor_input = ui.input("Auditor", value=existing.auditor if existing else "").classes("w-full").props("outlined")
            bemerkung_input = ui.textarea(
                "Bemerkung",
                value=existing.bemerkung if existing else "",
            ).classes("w-full").props("outlined rows=3")

            with ui.row().classes("w-full justify-end gap-2 mt-3"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat color=dark")
                ui.button(
                    "Speichern",
                    icon="save",
                    on_click=lambda: save_audit(
                        dialog,
                        audit_id,
                        titel_input,
                        type_select,
                        status_select,
                        geplant_input,
                        durchgef_input,
                        auditor_input,
                        bemerkung_input,
                    ),
                ).props("color=primary")

        dialog.open()

    async def on_cell_clicked(event):
        row = event.args["data"]
        await open_audit_dialog(row["id"])

    grid.on("cellDoubleClicked", on_cell_clicked)
