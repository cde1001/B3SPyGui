from __future__ import annotations

from nicegui import ui
from sqlalchemy import func, select

from app.auth.session import current_tenant_id, has_any_role
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.anforderung import Anforderung
from app.db.models.audit import Audit, AuditFinding
from app.db.models.evidence import Evidence
from app.db.models.implementation import ImplementationStatus
from app.db.models.risk import RiskAssessment


@ui.page("/reporting")
async def reporting_page():
    content = page_layout("Reporting", current_path="/reporting")

    if not has_any_role("admin", "isb", "auditor", "management"):
        with content:
            ui.label("Keine Berechtigung fuer diese Seite.").classes("text-red-700")
        return

    tenant_id = current_tenant_id()
    if not tenant_id:
        with content:
            ui.label("Kein Tenant aktiv. Bitte neu anmelden.").classes("text-red-700")
        return

    async with async_session() as session:
        req_total = (
            await session.execute(
                select(func.count(Anforderung.id)).where(Anforderung.aufgehoben == False)
            )
        ).scalar() or 0

        req_done = (
            await session.execute(
                select(func.count(ImplementationStatus.id)).where(
                    ImplementationStatus.tenant_id == tenant_id,
                    ImplementationStatus.status == "umgesetzt",
                )
            )
        ).scalar() or 0

        risk_total = (
            await session.execute(
                select(func.count(RiskAssessment.id)).where(RiskAssessment.tenant_id == tenant_id)
            )
        ).scalar() or 0

        evidence_total = (
            await session.execute(
                select(func.count(Evidence.id)).where(Evidence.tenant_id == tenant_id)
            )
        ).scalar() or 0

        audit_total = (
            await session.execute(
                select(func.count(Audit.id)).where(Audit.tenant_id == tenant_id)
            )
        ).scalar() or 0

        findings_open = (
            await session.execute(
                select(func.count(AuditFinding.id)).where(
                    AuditFinding.tenant_id == tenant_id,
                    AuditFinding.status.in_(["offen", "in_bearbeitung"]),
                )
            )
        ).scalar() or 0

    compliance_pct = round((req_done / req_total) * 100) if req_total else 0

    with content:
        with ui.row().classes("w-full gap-4 flex-wrap"):
            _kpi("Compliance", f"{compliance_pct}%", "verified", "green")
            _kpi("Anforderungen", str(req_total), "menu_book", "blue")
            _kpi("Risiken", str(risk_total), "assessment", "orange")
            _kpi("Nachweise", str(evidence_total), "attach_file", "purple")
            _kpi("Audits", str(audit_total), "fact_check", "teal")
            _kpi("Offene Findings", str(findings_open), "report_problem", "red")

        with ui.card().classes("w-full p-5"):
            ui.label("Report-Export").classes("text-lg font-bold")
            ui.label(
                "Exportieren Sie Ihre ISMS-Daten als PDF oder Excel. "
                "Waehlen Sie einen Report-Typ, um den Download zu starten."
            ).classes("text-sm text-gray-600")
            with ui.row().classes("w-full gap-3 mt-3 flex-wrap"):
                ui.button("Management Summary", icon="picture_as_pdf",
                           on_click=lambda: _notify_todo()).props("outline")
                ui.button("Compliance Report", icon="table_view",
                           on_click=lambda: _notify_todo()).props("outline")
                ui.button("Risk Report", icon="grid_view",
                           on_click=lambda: _notify_todo()).props("outline")
                ui.button("Evidence List", icon="description",
                           on_click=lambda: _notify_todo()).props("outline")


def _kpi(title: str, value: str, icon: str, color: str) -> None:
    with ui.card().classes("flex-1 min-w-[180px] p-4"):
        with ui.row().classes("items-center gap-2 mb-1"):
            ui.icon(icon, size="sm").classes(f"text-{color}-700")
            ui.label(title).classes("app-section-label")
        ui.label(value).classes(f"app-kpi-value text-{color}-800")


def _notify_todo() -> None:
    ui.notify("Export folgt in der naechsten Ausbaustufe.", type="info")
