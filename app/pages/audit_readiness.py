"""Audit Readiness dashboard -- Coverage, Evidence Gate, Gap Analysis."""

from nicegui import ui
from sqlalchemy import select, func
import datetime

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, has_any_role
from app.db.engine import async_session
from app.db.models.anforderung import Anforderung
from app.db.models.b3s_kapitel import B3sKapitel
from app.db.models.control import ControlInstance
from app.db.models.evidence import Evidence, EvidenceAnforderung, EvidenceControlInstance
from app.db.models.finding import Finding
from app.db.models.exception import Exception_
from app.utils.constants import (
    CONTROL_STATUSES, CONTROL_STATUS_COLORS,
    FINDING_SEVERITY_COLORS,
)


@ui.page('/audit-readiness')
async def audit_readiness_page():
    content = page_layout('Audit Readiness', current_path='/audit-readiness')

    if not has_any_role('admin', 'isb', 'auditor'):
        with content:
            ui.label('Keine Berechtigung für diese Seite.').classes('text-red-700')
        return

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        # B3S Kapitel
        kapitel_result = await session.execute(
            select(B3sKapitel).order_by(B3sKapitel.nummer)
        )
        kapitel_list = kapitel_result.scalars().all()

        # Anforderungen (active only)
        anf_result = await session.execute(
            select(Anforderung).where(Anforderung.aufgehoben == False)
        )
        anforderungen = anf_result.scalars().all()

        # ControlInstances
        ci_result = await session.execute(
            select(ControlInstance).where(ControlInstance.tenant_id == tid)
        )
        control_instances = ci_result.scalars().all()

        # Evidence linked to ANF or Controls (compliance-relevant only)
        from sqlalchemy import distinct, union_all
        linked_via_anf = select(EvidenceAnforderung.evidence_id)
        linked_via_ci = select(EvidenceControlInstance.evidence_id)
        linked_ids_sub = union_all(linked_via_anf, linked_via_ci).subquery()

        ev_total = (await session.execute(
            select(func.count(distinct(Evidence.id))).where(
                Evidence.tenant_id == tid,
                Evidence.id.in_(select(linked_ids_sub.c.evidence_id))
            )
        )).scalar() or 0
        ev_accepted = (await session.execute(
            select(func.count(distinct(Evidence.id))).where(
                Evidence.tenant_id == tid, Evidence.quality_status == 'accepted',
                Evidence.id.in_(select(linked_ids_sub.c.evidence_id))
            )
        )).scalar() or 0
        ev_rejected = (await session.execute(
            select(func.count(distinct(Evidence.id))).where(
                Evidence.tenant_id == tid, Evidence.quality_status == 'rejected',
                Evidence.id.in_(select(linked_ids_sub.c.evidence_id))
            )
        )).scalar() or 0
        ev_pending = (await session.execute(
            select(func.count(distinct(Evidence.id))).where(
                Evidence.tenant_id == tid, Evidence.quality_status == 'pending',
                Evidence.id.in_(select(linked_ids_sub.c.evidence_id))
            )
        )).scalar() or 0

        # Open Findings
        open_findings = (await session.execute(
            select(Finding)
            .where(Finding.tenant_id == tid, Finding.status.notin_(['closed']))
            .order_by(Finding.severity, Finding.sla_due_date)
        )).scalars().all()

        # Active Exceptions
        active_exceptions = (await session.execute(
            select(Exception_)
            .where(Exception_.tenant_id == tid, Exception_.status == 'approved')
        )).scalars().all()

    # Build kapitel -> anforderung mapping
    anf_by_kapitel = {}
    for a in anforderungen:
        anf_by_kapitel.setdefault(a.b3s_kapitel_id, []).append(a)

    # Build anforderung_id -> controls mapping
    ci_by_anf = {}
    for ci in control_instances:
        ci_by_anf.setdefault(ci.anforderung_id, []).append(ci)

    # Compute per-kapitel coverage
    kapitel_stats = []
    total_anf = 0
    total_covered = 0
    total_verified = 0
    for k in kapitel_list:
        anfs = anf_by_kapitel.get(k.id, [])
        if not anfs:
            continue
        covered = 0
        verified = 0
        for a in anfs:
            cis = ci_by_anf.get(a.id, [])
            if cis:
                covered += 1
                if any(c.status in ('verified', 'evidence_complete') for c in cis):
                    verified += 1
        coverage_pct = round(covered / len(anfs) * 100) if anfs else 0
        verified_pct = round(verified / len(anfs) * 100) if anfs else 0
        kapitel_stats.append({
            'nummer': k.nummer,
            'titel': k.titel,
            'anf_count': len(anfs),
            'covered': covered,
            'verified': verified,
            'coverage_pct': coverage_pct,
            'verified_pct': verified_pct,
        })
        total_anf += len(anfs)
        total_covered += covered
        total_verified += verified

    overall_coverage = round(total_covered / total_anf * 100) if total_anf else 0
    overall_verified = round(total_verified / total_anf * 100) if total_anf else 0

    # CI status counts
    ci_status_counts = {}
    for ci in control_instances:
        ci_status_counts[ci.status] = ci_status_counts.get(ci.status, 0) + 1

    with content:
        # --- Readiness Score ---
        with ui.row().classes('w-full gap-4 flex-wrap'):
            _score_card('Control Coverage', f'{overall_coverage}%', 'checklist',
                        'green' if overall_coverage >= 80 else 'orange' if overall_coverage >= 50 else 'red',
                        f'{total_covered}/{total_anf} Anforderungen')
            _score_card('Verifiziert', f'{overall_verified}%', 'verified',
                        'green' if overall_verified >= 70 else 'orange' if overall_verified >= 30 else 'red',
                        f'{total_verified}/{total_anf} Anforderungen')
            _score_card('Evidence Quality', f'{ev_accepted}/{ev_total}', 'attach_file',
                        'green' if ev_rejected == 0 and ev_pending == 0 else 'orange' if ev_rejected == 0 else 'red',
                        f'{ev_rejected} abgelehnt, {ev_pending} ausstehend')
            _score_card('Offene Findings', str(len(open_findings)), 'bug_report',
                        'red' if len(open_findings) > 5 else 'orange' if open_findings else 'green',
                        f'{sum(1 for f in open_findings if f.severity == "kritisch")} kritisch')
            _score_card('Ausnahmen', str(len(active_exceptions)), 'gpp_maybe',
                        'orange' if active_exceptions else 'green',
                        f'{sum(1 for e in active_exceptions if e.expiry_date and e.expiry_date < datetime.date.today())} abgelaufen')

        with ui.tabs().classes('w-full') as tabs:
            tab_coverage = ui.tab('COVERAGE').props('icon=bar_chart')
            tab_evidence = ui.tab('EVIDENCE GATE').props('icon=attach_file')
            tab_gaps = ui.tab('GAP-ANALYSE').props('icon=warning')

        with ui.tab_panels(tabs, value=tab_coverage).classes('w-full'):
            # --- Tab 1: Coverage per B3S chapter ---
            with ui.tab_panel(tab_coverage):
                if kapitel_stats:
                    # EChart horizontal bar
                    k_labels = [f'{ks["nummer"]}' for ks in kapitel_stats]
                    k_coverage = [ks['coverage_pct'] for ks in kapitel_stats]
                    k_verified = [ks['verified_pct'] for ks in kapitel_stats]

                    ui.echart({
                        'tooltip': {'trigger': 'axis', 'axisPointer': {'type': 'shadow'}},
                        'legend': {'data': ['Coverage %', 'Verifiziert %']},
                        'grid': {'left': 80, 'right': 40, 'top': 40, 'bottom': 30},
                        'xAxis': {'type': 'value', 'max': 100},
                        'yAxis': {'type': 'category', 'data': list(reversed(k_labels)),
                                  'axisLabel': {'fontSize': 11}},
                        'series': [
                            {
                                'name': 'Coverage %',
                                'type': 'bar',
                                'data': list(reversed(k_coverage)),
                                'itemStyle': {'color': '#3b82f6'},
                                'barWidth': '35%',
                            },
                            {
                                'name': 'Verifiziert %',
                                'type': 'bar',
                                'data': list(reversed(k_verified)),
                                'itemStyle': {'color': '#22c55e'},
                                'barWidth': '35%',
                            },
                        ],
                    }).classes('w-full').style('height: 500px')

                    # Detail table
                    grid_rows = []
                    for ks in kapitel_stats:
                        grid_rows.append({
                            'kapitel': f'{ks["nummer"]} {ks["titel"]}',
                            'anforderungen': ks['anf_count'],
                            'covered': ks['covered'],
                            'verified': ks['verified'],
                            'coverage_pct': ks['coverage_pct'],
                            'verified_pct': ks['verified_pct'],
                        })
                    ui.aggrid({
                        'columnDefs': [
                            {'headerName': 'B3S Kapitel', 'field': 'kapitel', 'flex': 2},
                            {'headerName': 'ANF', 'field': 'anforderungen', 'width': 80},
                            {'headerName': 'Covered', 'field': 'covered', 'width': 90},
                            {'headerName': 'Verifiziert', 'field': 'verified', 'width': 100},
                            {'headerName': 'Coverage %', 'field': 'coverage_pct', 'width': 110,
                             'cellClassRules': {
                                 'text-green-700 font-bold': 'x >= 80',
                                 'text-orange-600': 'x >= 50 && x < 80',
                                 'text-red-700': 'x < 50',
                             }},
                            {'headerName': 'Verifiziert %', 'field': 'verified_pct', 'width': 110,
                             'cellClassRules': {
                                 'text-green-700 font-bold': 'x >= 70',
                                 'text-orange-600': 'x >= 30 && x < 70',
                                 'text-red-700': 'x < 30',
                             }},
                        ],
                        'defaultColDef': {'sortable': True, 'filter': True, 'resizable': True},
                        'rowData': grid_rows,
                        'pagination': True,
                        'paginationPageSize': 30,
                    }, auto_size_columns=False).classes('w-full').style('height: 500px')
                else:
                    ui.label('Keine B3S-Kapitel / Anforderungen gefunden.').classes('text-gray-400')

            # --- Tab 2: Evidence Quality Gate ---
            with ui.tab_panel(tab_evidence):
                with ui.row().classes('w-full gap-4 mb-4'):
                    _score_card('Gesamt', str(ev_total), 'description', 'blue')
                    _score_card('Akzeptiert', str(ev_accepted), 'check_circle', 'green')
                    _score_card('Abgelehnt', str(ev_rejected), 'cancel', 'red' if ev_rejected else 'grey')
                    _score_card('Ausstehend', str(ev_pending), 'pending', 'orange' if ev_pending else 'grey')

                if ev_total == 0:
                    ui.label(
                        'Hinweis: Keine Nachweise mit Anforderungen oder Controls verknuepft. '
                        'Verknuepfen Sie Nachweise auf der Nachweise-Seite.'
                    ).classes('text-orange-600 text-sm mb-2')
                ev_pct = round(ev_accepted / ev_total * 100) if ev_total else 0
                ui.echart({
                    'series': [{
                        'type': 'gauge',
                        'startAngle': 180,
                        'endAngle': 0,
                        'min': 0,
                        'max': 100,
                        'pointer': {'show': True},
                        'progress': {'show': True, 'width': 18},
                        'axisLine': {'lineStyle': {'width': 18}},
                        'axisTick': {'show': False},
                        'splitLine': {'show': False},
                        'axisLabel': {'show': False},
                        'detail': {'valueAnimation': True, 'formatter': '{value}%',
                                   'fontSize': 24, 'offsetCenter': [0, '20%']},
                        'title': {'offsetCenter': [0, '45%'], 'fontSize': 14},
                        'data': [{'value': ev_pct, 'name': 'Evidence Akzeptanzrate'}],
                        'itemStyle': {
                            'color': '#22c55e' if ev_pct >= 80 else '#f97316' if ev_pct >= 50 else '#ef4444',
                        },
                    }],
                }).classes('w-full').style('height: 300px')

            # --- Tab 3: Gap Analysis ---
            with ui.tab_panel(tab_gaps):
                # Open Findings
                ui.label('Offene Findings').classes('app-section-label mb-2')
                if open_findings:
                    finding_rows = []
                    for f in open_findings:
                        sla = f.sla_due_date.isoformat() if f.sla_due_date else ''
                        overdue = f.sla_due_date and f.sla_due_date < datetime.date.today()
                        finding_rows.append({
                            'nr': f.finding_nr,
                            'titel': f.titel,
                            'severity': f.severity,
                            'status': f.status,
                            'sla': sla,
                            'overdue': 'Ja' if overdue else '',
                        })
                    ui.aggrid({
                        'columnDefs': [
                            {'headerName': 'Nr', 'field': 'nr', 'width': 100},
                            {'headerName': 'Titel', 'field': 'titel', 'flex': 2},
                            {'headerName': 'Schwere', 'field': 'severity', 'width': 110,
                             'cellClassRules': {
                                 'text-red-700 font-bold': "x === 'kritisch'",
                                 'text-orange-600': "x === 'hoch'",
                             }},
                            {'headerName': 'Status', 'field': 'status', 'width': 140},
                            {'headerName': 'SLA', 'field': 'sla', 'width': 120, 'sort': 'asc'},
                            {'headerName': 'Überfällig', 'field': 'overdue', 'width': 100,
                             'cellClassRules': {'text-red-700 font-bold': "x === 'Ja'"}},
                        ],
                        'defaultColDef': {'sortable': True, 'filter': True, 'resizable': True},
                        'rowData': finding_rows,
                    }, auto_size_columns=False).classes('w-full').style('height: 400px')
                else:
                    ui.label('Keine offenen Findings.').classes('text-gray-400 mb-4')

                # Active Exceptions
                ui.separator().classes('my-4')
                ui.label('Aktive Ausnahmen').classes('app-section-label mb-2')
                if active_exceptions:
                    for e in active_exceptions:
                        exp = e.expiry_date.isoformat() if e.expiry_date else '–'
                        is_expired = e.expiry_date and e.expiry_date < datetime.date.today()
                        with ui.card().classes('w-full p-3 mb-2'):
                            with ui.row().classes('items-center gap-2'):
                                ui.badge('Ausnahme', color='orange' if not is_expired else 'red').props('dense')
                                ui.label(e.titel).classes('font-bold text-sm')
                                ui.space()
                                ui.label(f'Gültig bis: {exp}').classes(
                                    'text-xs text-red-700 font-bold' if is_expired else 'text-xs text-gray-500'
                                )
                            if e.compensating_controls:
                                ui.label(f'Kompensation: {e.compensating_controls}').classes('text-xs text-gray-600 mt-1')
                else:
                    ui.label('Keine aktiven Ausnahmen.').classes('text-gray-400')


def _score_card(title: str, value: str, icon: str, color: str, subtitle: str = ''):
    with ui.card().classes('flex-1 min-w-[140px] p-3'):
        with ui.row().classes('items-center gap-2 mb-1'):
            ui.icon(icon, size='xs').classes(f'text-{color}-600')
            ui.label(title).classes('text-xs font-bold')
        ui.label(value).classes(f'text-xl font-bold text-{color}-800')
        if subtitle:
            ui.label(subtitle).classes('text-xs text-gray-500')
