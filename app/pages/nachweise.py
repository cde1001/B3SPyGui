from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

from nicegui import ui
from sqlalchemy import select

import config
from app.auth.session import current_tenant_id, current_user_id
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.evidence import Evidence, EvidenceAnforderung, EvidenceControlInstance
from app.db.models.anforderung import Anforderung
from app.db.models.control import ControlInstance
from app.db.models.user import User
from app.utils.constants import EVIDENCE_QUALITY_STATUSES, EVIDENCE_QUALITY_COLORS

TYPE_LABELS = {
    "file": "Datei",
    "link": "Link",
}


def _format_date(value: date | None) -> str:
    if not value:
        return ""
    return value.strftime("%d.%m.%Y")


def _format_datetime(value: datetime | None) -> str:
    if not value:
        return ""
    return value.strftime("%d.%m.%Y %H:%M")


def _parse_iso_date(raw_value: str | None, field_name: str) -> date | None:
    value = (raw_value or "").strip()
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field_name} muss im Format YYYY-MM-DD sein.") from exc


def _to_row(item: Evidence, users: dict[int, str]) -> dict:
    source = item.url or item.file_name or item.file_path or ""
    qs = getattr(item, 'quality_status', None) or 'pending'
    return {
        "id": item.id,
        "titel": item.titel,
        "typ": TYPE_LABELS.get(item.evidence_type, item.evidence_type),
        "evidence_type": item.evidence_type,
        "quelle": source,
        "beschreibung": item.beschreibung or "",
        "url": item.url or "",
        "file_name": item.file_name or "",
        "file_path": item.file_path or "",
        "gueltig_ab": _format_date(item.gueltig_ab),
        "gueltig_bis": _format_date(item.gueltig_bis),
        "erstellt_am": _format_datetime(item.created_at),
        "erstellt_von": users.get(item.created_by or -1, "-"),
        "quality_status": EVIDENCE_QUALITY_STATUSES.get(qs, qs),
        "quality_status_raw": qs,
        "quality_notes": getattr(item, 'quality_notes', '') or '',
    }


@ui.page("/nachweise")
async def nachweise_page():
    tenant_id = current_tenant_id()
    content = page_layout("Nachweise", current_path="/nachweise")
    detail_drawer = ui.right_drawer(value=False).classes("detail-drawer w-[499px]")

    if not tenant_id:
        with content:
            ui.label("Kein Tenant aktiv. Bitte neu anmelden.").classes("text-red-700")
        return

    async with async_session() as session:
        evidence_result = await session.execute(
            select(Evidence)
            .where(Evidence.tenant_id == tenant_id)
            .order_by(Evidence.created_at.desc(), Evidence.id.desc())
        )
        evidence_items = evidence_result.scalars().all()

        user_result = await session.execute(
            select(User)
            .where(User.tenant_id == tenant_id, User.is_active == True)
        )
        users = {u.id: u.display_name for u in user_result.scalars().all()}

        # Evidence links
        ea_rows = (await session.execute(select(EvidenceAnforderung))).all()
        eci_rows = (await session.execute(select(EvidenceControlInstance))).all()

        anf_result = await session.execute(select(Anforderung).order_by(Anforderung.anf_id))
        anf_list = anf_result.scalars().all()
        anf_map = {a.id: a.anf_id for a in anf_list}

        ci_result = await session.execute(
            select(ControlInstance).where(ControlInstance.tenant_id == tenant_id)
        )
        ci_list = ci_result.scalars().all()
        ci_map = {ci.id: f'{anf_map.get(ci.anforderung_id, "?")} ({ci.scope_type})' for ci in ci_list}

    # Build link lookups
    ea_by_evidence: dict[int, list[int]] = {}
    for ea in ea_rows:
        ea_by_evidence.setdefault(ea.evidence_id, []).append(ea.anforderung_id)
    eci_by_evidence: dict[int, list[int]] = {}
    for eci in eci_rows:
        eci_by_evidence.setdefault(eci.evidence_id, []).append(eci.control_instance_id)

    rows = [_to_row(item, users) for item in evidence_items]
    file_count = sum(1 for row in rows if row["evidence_type"] == "file")
    link_count = sum(1 for row in rows if row["evidence_type"] == "link")
    accepted_count = sum(1 for row in rows if row["quality_status_raw"] == "accepted")
    rejected_count = sum(1 for row in rows if row["quality_status_raw"] == "rejected")

    with content:
        with ui.row().classes("w-full items-center mb-1"):
            ui.badge(f"Nachweise: {len(rows)}", color="primary").classes("px-3 py-1")
            ui.badge(f"Dateien: {file_count}", color="blue").classes("px-3 py-1")
            ui.badge(f"Links: {link_count}", color="secondary").classes("px-3 py-1")
            if accepted_count:
                ui.badge(f"Akzeptiert: {accepted_count}", color="green").classes("px-3 py-1")
            if rejected_count:
                ui.badge(f"Abgelehnt: {rejected_count}", color="red").classes("px-3 py-1")
            ui.space()
            ui.button("Neuer Link", icon="add_link", on_click=lambda: open_link_dialog()).props("color=primary dense")

        with ui.card().classes("w-full"):
            ui.label("Datei hochladen").classes("text-lg font-semibold")
            ui.label("Optional Titel/Beschreibung setzen und dann Datei per Drag-and-drop hochladen.").classes("text-sm")
            upload_title = ui.input("Titel (optional)").classes("w-full").props("outlined")
            upload_description = ui.textarea("Beschreibung (optional)").classes("w-full").props("outlined rows=2")
            with ui.row().classes("w-full gap-3"):
                upload_valid_from = ui.input("Gueltig ab (YYYY-MM-DD)").classes("flex-1").props("outlined")
                upload_valid_to = ui.input("Gueltig bis (YYYY-MM-DD)").classes("flex-1").props("outlined")

            async def handle_upload(event):
                try:
                    valid_from = _parse_iso_date(upload_valid_from.value, "Gueltig ab")
                    valid_to = _parse_iso_date(upload_valid_to.value, "Gueltig bis")
                except ValueError as err:
                    ui.notify(str(err), type="warning")
                    return

                file = event.file
                safe_name = Path(file.name).name
                target_dir = config.UPLOAD_DIR / f"tenant_{tenant_id}"
                target_dir.mkdir(parents=True, exist_ok=True)
                stored_name = f"{uuid4().hex}_{safe_name}"
                target_path = target_dir / stored_name
                await file.save(target_path)

                rel_path = str(target_path.relative_to(config.BASE_DIR)).replace("\\", "/")
                async with async_session() as session:
                    new_item = Evidence(
                        tenant_id=tenant_id,
                        titel=(upload_title.value or "").strip() or safe_name,
                        beschreibung=(upload_description.value or "").strip() or None,
                        evidence_type="file",
                        file_path=rel_path,
                        file_name=safe_name,
                        file_size=file.size(),
                        mime_type=file.content_type or None,
                        gueltig_ab=valid_from,
                        gueltig_bis=valid_to,
                        created_by=current_user_id(),
                    )
                    session.add(new_item)
                    await session.commit()

                ui.notify("Datei als Nachweis gespeichert.", type="positive")
                ui.navigate.to("/nachweise")

            ui.upload(
                label="Datei hier ablegen oder klicken",
                auto_upload=True,
                on_upload=handle_upload,
            ).classes("w-full")

        grid = ui.aggrid(
            {
                "columnDefs": [
                    {"headerName": "Titel", "field": "titel", "flex": 1, "sort": "asc"},
                    {"headerName": "Typ", "field": "typ", "width": 110},
                    {"headerName": "Quelle", "field": "quelle", "flex": 1},
                    {"headerName": "Gueltig ab", "field": "gueltig_ab", "width": 120},
                    {"headerName": "Gueltig bis", "field": "gueltig_bis", "width": 120},
                    {"headerName": "Qualität", "field": "quality_status", "width": 120,
                     "cellClassRules": {
                         "text-green-700 font-bold": "x === 'Akzeptiert'",
                         "text-red-700 font-bold": "x === 'Abgelehnt'",
                         "text-orange-600": "x === 'In Prüfung'",
                     }},
                    {"headerName": "Erstellt am", "field": "erstellt_am", "width": 150},
                    {"headerName": "Erstellt von", "field": "erstellt_von", "width": 150},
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
            ui.label("Noch keine Nachweise vorhanden.").classes("text-sm")

    async def delete_evidence(evidence_id: int):
        async with async_session() as session:
            item = (
                await session.execute(
                    select(Evidence).where(
                        Evidence.id == evidence_id,
                        Evidence.tenant_id == tenant_id,
                    )
                )
            ).scalar_one_or_none()
            if not item:
                ui.notify("Nachweis wurde nicht gefunden.", type="warning")
                return

            if item.file_path:
                file_path = Path(item.file_path)
                if not file_path.is_absolute():
                    file_path = config.BASE_DIR / file_path
                file_path.unlink(missing_ok=True)

            await session.delete(item)
            await session.commit()

        ui.notify("Nachweis geloescht.", type="positive")
        ui.navigate.to("/nachweise")

    async def set_quality_status(evidence_id: int, new_status: str, notes_val: str):
        async with async_session() as session:
            item = (await session.execute(
                select(Evidence).where(Evidence.id == evidence_id, Evidence.tenant_id == tenant_id)
            )).scalar_one_or_none()
            if item:
                item.quality_status = new_status
                item.quality_reviewer_id = current_user_id()
                item.quality_reviewed_at = datetime.now()
                item.quality_notes = notes_val.strip() or None
                await session.commit()
        ui.notify(f"Qualitätsstatus: {EVIDENCE_QUALITY_STATUSES.get(new_status, new_status)}", type="positive")
        ui.navigate.to("/nachweise")

    async def show_detail(event):
        row = event.args["data"]
        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes("p-4 gap-2"):
                ui.label(row["titel"]).classes("detail-title")
                with ui.row().classes("gap-2"):
                    ui.badge(row["typ"], color="primary")
                    qs_raw = row.get("quality_status_raw", "pending")
                    ui.badge(
                        row.get("quality_status", "Ausstehend"),
                        color=EVIDENCE_QUALITY_COLORS.get(qs_raw, "grey"),
                    )
                if row["beschreibung"]:
                    ui.separator()
                    ui.label("Beschreibung").classes("detail-label")
                    ui.label(row["beschreibung"]).classes("detail-text")
                ui.separator()
                ui.label("Quelle").classes("detail-label")
                if row["evidence_type"] == "link" and row["url"]:
                    ui.link(row["url"], row["url"], new_tab=True).classes("break-all")
                else:
                    ui.label(row["quelle"] or "-").classes("detail-text")

                # Quality review section
                ui.separator()
                ui.label("Qualitätsprüfung").classes("detail-label font-bold")
                quality_notes = ui.textarea(
                    "Prüfnotizen",
                    value=row.get("quality_notes", ""),
                ).classes("w-full").props("outlined rows=2 dense")
                with ui.row().classes("w-full gap-2"):
                    ui.button(
                        "Akzeptieren", icon="check_circle",
                        on_click=lambda eid=row["id"]: set_quality_status(eid, "accepted", quality_notes.value),
                    ).props("color=positive dense")
                    ui.button(
                        "Ablehnen", icon="cancel",
                        on_click=lambda eid=row["id"]: set_quality_status(eid, "rejected", quality_notes.value),
                    ).props("color=negative dense")
                    ui.button(
                        "In Prüfung", icon="pending",
                        on_click=lambda eid=row["id"]: set_quality_status(eid, "in_review", quality_notes.value),
                    ).props("color=warning dense")

                # Evidence links section
                ui.separator()
                ui.label("Verknuepfungen").classes("detail-label font-bold")
                linked_anfs = ea_by_evidence.get(row["id"], [])
                linked_cis = eci_by_evidence.get(row["id"], [])
                if linked_anfs:
                    ui.label("Anforderungen:").classes("text-xs font-bold mt-1")
                    for aid in linked_anfs:
                        ui.label(f"  {anf_map.get(aid, f'#{aid}')}").classes("text-xs")
                if linked_cis:
                    ui.label("Controls:").classes("text-xs font-bold mt-1")
                    for cid in linked_cis:
                        ui.label(f"  {ci_map.get(cid, f'#{cid}')}").classes("text-xs")
                if not linked_anfs and not linked_cis:
                    ui.label("Keine Verknuepfungen").classes("text-xs text-gray-400")
                with ui.row().classes("w-full gap-2 mt-1"):
                    ui.button(
                        "ANF verknuepfen", icon="link",
                        on_click=lambda eid=row["id"]: open_link_anf_dialog(eid),
                    ).props("dense outline color=primary")
                    ui.button(
                        "Control verknuepfen", icon="link",
                        on_click=lambda eid=row["id"]: open_link_ci_dialog(eid),
                    ).props("dense outline color=secondary")

                ui.separator()
                with ui.row().classes("w-full justify-between"):
                    ui.button(
                        "Loeschen",
                        icon="delete",
                        on_click=lambda evidence_id=row["id"]: delete_evidence(evidence_id),
                    ).props("flat color=negative")
                    ui.button("Schliessen", icon="close", on_click=lambda: detail_drawer.set_value(False)).props(
                        "flat color=dark"
                    )
        detail_drawer.set_value(True)

    grid.on("cellDoubleClicked", show_detail)

    async def save_link(dialog, title_input, url_input, description_input, valid_from_input, valid_to_input):
        title = (title_input.value or "").strip()
        url = (url_input.value or "").strip()
        if not title:
            ui.notify("Titel ist erforderlich.", type="warning")
            return
        if not url:
            ui.notify("URL ist erforderlich.", type="warning")
            return
        if not (url.startswith("http://") or url.startswith("https://")):
            ui.notify("URL muss mit http:// oder https:// beginnen.", type="warning")
            return

        try:
            valid_from = _parse_iso_date(valid_from_input.value, "Gueltig ab")
            valid_to = _parse_iso_date(valid_to_input.value, "Gueltig bis")
        except ValueError as err:
            ui.notify(str(err), type="warning")
            return

        async with async_session() as session:
            item = Evidence(
                tenant_id=tenant_id,
                titel=title,
                beschreibung=(description_input.value or "").strip() or None,
                evidence_type="link",
                url=url,
                gueltig_ab=valid_from,
                gueltig_bis=valid_to,
                created_by=current_user_id(),
            )
            session.add(item)
            await session.commit()

        dialog.close()
        ui.notify("Link-Nachweis gespeichert.", type="positive")
        ui.navigate.to("/nachweise")

    def open_link_dialog():
        with ui.dialog() as dialog, ui.card().classes("w-full").style("max-width: 806px; min-height: 520px"):
            ui.label("Neuer Link-Nachweis").classes("app-page-title mb-2")
            title_input = ui.input("Titel").classes("w-full").props("outlined")
            url_input = ui.input("URL").classes("w-full").props("outlined")
            description_input = ui.textarea("Beschreibung (optional)").classes("w-full").props("outlined rows=3")
            with ui.row().classes("w-full gap-3"):
                valid_from_input = ui.input("Gueltig ab (YYYY-MM-DD)").classes("flex-1").props("outlined")
                valid_to_input = ui.input("Gueltig bis (YYYY-MM-DD)").classes("flex-1").props("outlined")
            with ui.row().classes("w-full justify-end gap-2 mt-3"):
                ui.button("Abbrechen", on_click=dialog.close).props("flat color=dark")
                ui.button(
                    "Speichern",
                    icon="save",
                    on_click=lambda: save_link(
                        dialog,
                        title_input,
                        url_input,
                        description_input,
                        valid_from_input,
                        valid_to_input,
                    ),
                ).props("color=primary")
        dialog.open()

    async def open_link_anf_dialog(evidence_id: int):
        anf_opts = {a.id: f'{a.anf_id} – {a.beschreibung[:60]}' for a in anf_list}
        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 650px'):
            ui.label('Anforderung verknuepfen').classes('app-page-title mb-2')
            anf_select = ui.select(anf_opts, label='Anforderung').classes('w-full').props('outlined')
            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Verknuepfen', icon='link', on_click=lambda: _save_anf_link(
                    dlg, evidence_id, anf_select,
                )).props('color=primary')
        dlg.open()

    async def _save_anf_link(dlg, evidence_id, anf_select):
        if not anf_select.value:
            ui.notify('Bitte Anforderung waehlen', type='warning')
            return
        async with async_session() as s:
            existing = (await s.execute(select(EvidenceAnforderung).where(
                EvidenceAnforderung.evidence_id == evidence_id,
                EvidenceAnforderung.anforderung_id == anf_select.value,
            ))).scalar_one_or_none()
            if existing:
                ui.notify('Verknuepfung existiert bereits', type='warning')
                dlg.close()
                return
            s.add(EvidenceAnforderung(evidence_id=evidence_id, anforderung_id=anf_select.value))
            await s.commit()
        dlg.close()
        ui.notify('Anforderung verknuepft', type='positive')
        ui.navigate.to('/nachweise')

    async def open_link_ci_dialog(evidence_id: int):
        ci_opts = {ci.id: ci_map.get(ci.id, f'#{ci.id}') for ci in ci_list}
        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 650px'):
            ui.label('Control verknuepfen').classes('app-page-title mb-2')
            ci_select = ui.select(ci_opts, label='Control Instance').classes('w-full').props('outlined')
            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Verknuepfen', icon='link', on_click=lambda: _save_ci_link(
                    dlg, evidence_id, ci_select,
                )).props('color=primary')
        dlg.open()

    async def _save_ci_link(dlg, evidence_id, ci_select):
        if not ci_select.value:
            ui.notify('Bitte Control waehlen', type='warning')
            return
        async with async_session() as s:
            existing = (await s.execute(select(EvidenceControlInstance).where(
                EvidenceControlInstance.evidence_id == evidence_id,
                EvidenceControlInstance.control_instance_id == ci_select.value,
            ))).scalar_one_or_none()
            if existing:
                ui.notify('Verknuepfung existiert bereits', type='warning')
                dlg.close()
                return
            s.add(EvidenceControlInstance(evidence_id=evidence_id, control_instance_id=ci_select.value))
            await s.commit()
        dlg.close()
        ui.notify('Control verknuepft', type='positive')
        ui.navigate.to('/nachweise')
