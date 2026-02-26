"""Enhanced Dashboard with Compliance metrics, ECharts, and operational KPIs."""

from nicegui import ui
from sqlalchemy import select, func
from app.components.layout import page_layout
from app.auth.session import current_tenant_id
from app.db.engine import async_session
from app.db.models.gefaehrdung import Gefaehrdung
from app.db.models.anforderung import Anforderung
from app.db.models.scope import Site, ServiceInstance
from app.db.models.control import ControlInstance
from app.db.models.task import Task
from app.db.models.finding import Finding
from app.db.models.evidence import Evidence
from app.db.models.vendor import Vendor
from app.db.models.exception import Exception_
from app.utils.constants import (
    CONTROL_STATUSES, CONTROL_STATUS_COLORS,
    TASK_STATUSES, TASK_STATUS_COLORS,
    FINDING_STATUSES, FINDING_STATUS_COLORS,
    FINDING_SEVERITY, FINDING_SEVERITY_COLORS,
)
import datetime


@ui.page('/')
async def dashboard_page():
    content = page_layout('Dashboard', current_path='/')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        # Anforderungen
        anf_count = (await session.execute(
            select(func.count(Anforderung.id)).where(Anforderung.aufgehoben == False)
        )).scalar() or 0
        anf_muss = (await session.execute(
            select(func.count(Anforderung.id)).where(Anforderung.deklaration == 'MUSS', Anforderung.aufgehoben == False)
        )).scalar() or 0
        gef_count = (await session.execute(
            select(func.count(Gefaehrdung.id))
        )).scalar() or 0

        # Sites & Services
        site_count = (await session.execute(
            select(func.count(Site.id)).where(Site.tenant_id == tid)
        )).scalar() or 0
        si_count = (await session.execute(
            select(func.count(ServiceInstance.id)).where(ServiceInstance.tenant_id == tid)
        )).scalar() or 0

        # Control Instances
        ci_result = await session.execute(
            select(ControlInstance.status, func.count(ControlInstance.id))
            .where(ControlInstance.tenant_id == tid)
            .group_by(ControlInstance.status)
        )
        ci_counts = dict(ci_result.all())
        ci_total = sum(ci_counts.values())

        # Tasks
        task_result = await session.execute(
            select(Task.status, func.count(Task.id))
            .where(Task.tenant_id == tid)
            .group_by(Task.status)
        )
        task_counts = dict(task_result.all())
        task_total = sum(task_counts.values())
        tasks_overdue = (await session.execute(
            select(func.count(Task.id)).where(
                Task.tenant_id == tid,
                Task.status.notin_(['done']),
                Task.due_date < datetime.date.today(),
            )
        )).scalar() or 0

        # Findings
        finding_result = await session.execute(
            select(Finding.status, func.count(Finding.id))
            .where(Finding.tenant_id == tid)
            .group_by(Finding.status)
        )
        finding_counts = dict(finding_result.all())
        finding_total = sum(finding_counts.values())
        findings_open = finding_counts.get('open', 0) + finding_counts.get('triaged', 0)

        # Findings by severity
        sev_result = await session.execute(
            select(Finding.severity, func.count(Finding.id))
            .where(Finding.tenant_id == tid, Finding.status.notin_(['closed']))
            .group_by(Finding.severity)
        )
        sev_counts = dict(sev_result.all())

        # Top 5 findings by SLA
        top_findings_result = await session.execute(
            select(Finding)
            .where(Finding.tenant_id == tid, Finding.status.notin_(['closed']))
            .order_by(Finding.sla_due_date.asc())
            .limit(5)
        )
        top_findings = top_findings_result.scalars().all()

        # Evidence
        ev_total = (await session.execute(
            select(func.count(Evidence.id)).where(Evidence.tenant_id == tid)
        )).scalar() or 0
        ev_accepted = (await session.execute(
            select(func.count(Evidence.id)).where(
                Evidence.tenant_id == tid, Evidence.quality_status == 'accepted'
            )
        )).scalar() or 0

        # Vendors
        vendor_count = (await session.execute(
            select(func.count(Vendor.id)).where(Vendor.tenant_id == tid)
        )).scalar() or 0

        # Exceptions
        exc_active = (await session.execute(
            select(func.count(Exception_.id)).where(
                Exception_.tenant_id == tid, Exception_.status == 'approved'
            )
        )).scalar() or 0

    # Compute compliance %
    ci_verified = ci_counts.get('verified', 0) + ci_counts.get('evidence_complete', 0)
    compliance_pct = round(ci_verified / ci_total * 100) if ci_total else 0

    with content:
        # --- Row 1: KPI Cards ---
        with ui.row().classes('w-full gap-4 flex-wrap'):
            _kpi_card('Anforderungen', str(anf_count), 'menu_book', 'blue', f'davon {anf_muss} MUSS')
            _kpi_card('Compliance', f'{compliance_pct}%', 'verified',
                       'green' if compliance_pct >= 70 else 'orange' if compliance_pct >= 40 else 'red',
                       f'{ci_verified}/{ci_total} Controls')
            _kpi_card('Findings offen', str(findings_open), 'bug_report',
                       'red' if findings_open > 3 else 'orange' if findings_open else 'green',
                       f'{finding_total} gesamt')
            _kpi_card('Aufgaben', str(task_total), 'task_alt', 'blue',
                       f'{tasks_overdue} überfällig' if tasks_overdue else 'keine überfällig')
            _kpi_card('Nachweise', str(ev_total), 'attach_file', 'teal',
                       f'{ev_accepted} akzeptiert')
            _kpi_card('Services', str(si_count), 'hub', 'purple',
                       f'{site_count} Standorte')

        # --- Row 2: Charts ---
        with ui.row().classes('w-full gap-4'):
            # Control Status Donut
            with ui.card().classes('flex-1 p-4'):
                ui.label('Control-Status').classes('app-section-label mb-2')
                if ci_total:
                    donut_data = []
                    donut_colors = []
                    for key, label in CONTROL_STATUSES.items():
                        count = ci_counts.get(key, 0)
                        if count:
                            donut_data.append({'value': count, 'name': label})
                            donut_colors.append(_css_color(CONTROL_STATUS_COLORS.get(key, 'grey')))
                    ui.echart({
                        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
                        'series': [{
                            'type': 'pie',
                            'radius': ['40%', '70%'],
                            'data': donut_data,
                            'itemStyle': {'borderRadius': 4, 'borderColor': '#fff', 'borderWidth': 2},
                            'label': {'show': True, 'formatter': '{b}\n{c}'},
                        }],
                        'color': donut_colors,
                    }).classes('w-full').style('height: 300px')
                else:
                    ui.label('Keine Controls angelegt').classes('text-gray-400')

            # Finding Severity Bar
            with ui.card().classes('flex-1 p-4'):
                ui.label('Offene Findings nach Schwere').classes('app-section-label mb-2')
                if any(sev_counts.values()):
                    sev_labels = []
                    sev_values = []
                    sev_colors = []
                    for key in ['kritisch', 'hoch', 'mittel', 'gering', 'hinweis']:
                        c = sev_counts.get(key, 0)
                        sev_labels.append(FINDING_SEVERITY.get(key, key))
                        sev_values.append(c)
                        sev_colors.append(_css_color(FINDING_SEVERITY_COLORS.get(key, 'grey')))
                    ui.echart({
                        'tooltip': {'trigger': 'axis'},
                        'xAxis': {'type': 'category', 'data': sev_labels},
                        'yAxis': {'type': 'value', 'minInterval': 1},
                        'series': [{
                            'type': 'bar',
                            'data': [
                                {'value': v, 'itemStyle': {'color': c}}
                                for v, c in zip(sev_values, sev_colors)
                            ],
                            'barWidth': '50%',
                        }],
                    }).classes('w-full').style('height: 300px')
                else:
                    ui.label('Keine offenen Findings').classes('text-gray-400')

            # Task Status Donut
            with ui.card().classes('flex-1 p-4'):
                ui.label('Aufgaben-Status').classes('app-section-label mb-2')
                if task_total:
                    t_data = []
                    t_colors = []
                    for key, label in TASK_STATUSES.items():
                        count = task_counts.get(key, 0)
                        if count:
                            t_data.append({'value': count, 'name': label})
                            t_colors.append(_css_color(TASK_STATUS_COLORS.get(key, 'grey')))
                    ui.echart({
                        'tooltip': {'trigger': 'item', 'formatter': '{b}: {c} ({d}%)'},
                        'series': [{
                            'type': 'pie',
                            'radius': ['40%', '70%'],
                            'data': t_data,
                            'itemStyle': {'borderRadius': 4, 'borderColor': '#fff', 'borderWidth': 2},
                            'label': {'show': True, 'formatter': '{b}\n{c}'},
                        }],
                        'color': t_colors,
                    }).classes('w-full').style('height: 300px')
                else:
                    ui.label('Keine Aufgaben').classes('text-gray-400')

        # --- Row 3: Top Findings + Quick Stats ---
        with ui.row().classes('w-full gap-4'):
            # Top Findings
            with ui.card().classes('flex-[2] p-4'):
                ui.label('Dringendste Findings (nach SLA)').classes('app-section-label mb-2')
                if top_findings:
                    for f in top_findings:
                        sla_str = f.sla_due_date.isoformat() if f.sla_due_date else '–'
                        is_overdue = f.sla_due_date and f.sla_due_date < datetime.date.today()
                        with ui.row().classes('w-full items-center gap-2 py-1'):
                            ui.badge(f.finding_nr, color=FINDING_SEVERITY_COLORS.get(f.severity, 'grey')).props('dense')
                            ui.label(f.titel).classes('text-sm flex-1 truncate')
                            sla_label = ui.label(sla_str).classes('text-xs')
                            if is_overdue:
                                sla_label.classes('text-red-700 font-bold')
                            else:
                                sla_label.classes('text-gray-500')
                            ui.badge(
                                FINDING_STATUSES.get(f.status, f.status),
                                color=FINDING_STATUS_COLORS.get(f.status, 'grey'),
                            ).props('dense outline')
                else:
                    ui.label('Keine offenen Findings').classes('text-gray-400')

            # Quick stats sidebar
            with ui.card().classes('flex-1 p-4'):
                ui.label('Übersicht').classes('app-section-label mb-2')
                _stat_row('Gefährdungen', gef_count)
                _stat_row('Lieferanten', vendor_count)
                _stat_row('Aktive Ausnahmen', exc_active, color='orange' if exc_active else None)
                _stat_row('Evidence akzeptiert', f'{ev_accepted}/{ev_total}')
                _stat_row('Überfällige Tasks', tasks_overdue, color='red' if tasks_overdue else None)

        # Info
        with ui.card().classes('w-full p-4'):
            ui.label('B3S Medizinische Versorgung V1.3.1').classes('text-lg font-bold mb-1').style('color: var(--dk-primary)')
            ui.label(
                'ISMS-Tool auf Basis des B3S für die medizinische Versorgung '
                '(V1.3.1, gültig ab 03.11.2025).'
            ).classes('text-sm text-gray-600')


def _kpi_card(title: str, value: str, icon: str, color: str, subtitle: str = ''):
    with ui.card().classes('flex-1 min-w-[160px] p-4'):
        with ui.row().classes('items-center gap-2 mb-1'):
            ui.icon(icon, size='xs').classes(f'text-{color}-600')
            ui.label(title).classes('app-section-label')
        ui.label(value).classes(f'app-kpi-value text-{color}-800')
        if subtitle:
            ui.label(subtitle).classes('text-xs text-gray-500 mt-1')


def _stat_row(label: str, value, color: str | None = None):
    with ui.row().classes('w-full justify-between items-center py-1'):
        ui.label(label).classes('text-sm')
        lbl = ui.label(str(value)).classes('text-sm font-bold')
        if color:
            lbl.classes(f'text-{color}-700')


_COLOR_MAP = {
    'red': '#ef4444', 'orange': '#f97316', 'yellow': '#eab308', 'green': '#22c55e',
    'blue': '#3b82f6', 'teal': '#14b8a6', 'purple': '#a855f7', 'grey': '#9ca3af',
    'gray': '#9ca3af',
}


def _css_color(name: str) -> str:
    return _COLOR_MAP.get(name, name)
