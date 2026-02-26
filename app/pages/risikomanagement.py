from nicegui import ui
from sqlalchemy import select, func
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.risk import RiskAssessment
from app.db.models.gefaehrdung import Gefaehrdung
from app.db.models.asset import Asset
from app.db.models.kdl_prozess import KdlProzess
from app.db.models.user import User
from app.auth.session import current_tenant_id, current_user_id
from app.utils.constants import (
    RELEVANZ_LABELS, RELEVANZ_COLORS, RISK_MATRIX,
    AUSWIRKUNG_LABELS, EINTRITTSWAHRSCHEINLICHKEIT_LABELS,
)


async def _load_risks():
    """Load all risks for current tenant."""
    tid = current_tenant_id()
    async with async_session() as s:
        result = await s.execute(
            select(RiskAssessment)
            .where(RiskAssessment.tenant_id == tid)
            .order_by(RiskAssessment.id)
        )
        return result.scalars().all()


async def _load_options():
    """Load dropdown options for risk form."""
    tid = current_tenant_id()
    async with async_session() as s:
        gef = (await s.execute(select(Gefaehrdung).order_by(Gefaehrdung.kennung))).scalars().all()
        assets = (await s.execute(
            select(Asset).where(Asset.tenant_id == tid, Asset.is_active == True).order_by(Asset.name)
        )).scalars().all()
        kdl = (await s.execute(select(KdlProzess).order_by(KdlProzess.id))).scalars().all()
        users = (await s.execute(
            select(User).where(User.tenant_id == tid, User.is_active == True).order_by(User.display_name)
        )).scalars().all()
    return {
        'gefaehrdungen': [(g.id, f'{g.kennung} – {g.beschreibung[:60]}') for g in gef],
        'assets': [(a.id, a.name) for a in assets],
        'kdl': [(k.id, k.name) for k in kdl],
        'users': [(u.id, u.display_name) for u in users],
    }


def _risk_to_row(r: RiskAssessment) -> dict:
    return {
        'id': r.id,
        'titel': r.titel,
        'beschreibung': r.beschreibung or '',
        'auswirkung': r.auswirkung,
        'auswirkung_label': AUSWIRKUNG_LABELS.get(r.auswirkung, '?'),
        'eintritt': r.eintrittswahrscheinlichkeit,
        'eintritt_label': EINTRITTSWAHRSCHEINLICHKEIT_LABELS.get(r.eintrittswahrscheinlichkeit, '?'),
        'relevanzklasse': r.relevanzklasse or '?',
        'behandlung': r.risiko_behandlung or 'offen',
        'status': r.status or 'offen',
    }


def _build_heatmap_data(rows: list[dict]) -> dict:
    """Build EChart heatmap data from risk rows."""
    # Count risks per matrix cell
    cell_counts = {}
    for r in rows:
        key = (r['auswirkung'], r['eintritt'])
        cell_counts[key] = cell_counts.get(key, 0) + 1

    data = []
    for ew in range(1, 5):
        for au in range(1, 5):
            count = cell_counts.get((au, ew), 0)
            rel = RISK_MATRIX.get((au, ew), 'D')
            data.append([ew - 1, au - 1, count, rel])

    return {
        'tooltip': {'position': 'top'},
        'grid': {'top': '12%', 'left': '18%', 'right': '8%', 'bottom': '18%'},
        'xAxis': {
            'type': 'category',
            'data': [EINTRITTSWAHRSCHEINLICHKEIT_LABELS[i] for i in range(1, 5)],
            'splitArea': {'show': True},
            'axisLabel': {'fontSize': 11},
            'name': 'Eintrittswahrscheinlichkeit',
            'nameLocation': 'center',
            'nameGap': 40,
            'nameTextStyle': {'fontSize': 12, 'fontWeight': 'bold'},
        },
        'yAxis': {
            'type': 'category',
            'data': [AUSWIRKUNG_LABELS[i] for i in range(1, 5)],
            'splitArea': {'show': True},
            'axisLabel': {'fontSize': 11},
            'name': 'Auswirkung',
            'nameLocation': 'center',
            'nameGap': 70,
            'nameTextStyle': {'fontSize': 12, 'fontWeight': 'bold'},
        },
        'visualMap': {
            'show': False,
            'min': 0,
            'max': 10,
            'inRange': {'color': ['#ffffff', '#ff4444']},
        },
        'series': [{
            'type': 'heatmap',
            'data': data,
            'label': {
                'show': True,
                'formatter': '{@[2]}',
                'fontSize': 16,
                'fontWeight': 'bold',
            },
            'itemStyle': {
                'borderWidth': 2,
                'borderColor': '#ffffff',
            },
            'emphasis': {
                'itemStyle': {'shadowBlur': 6, 'shadowColor': 'rgba(0,0,0,0.3)'},
            },
        }],
    }


@ui.page('/risiken')
async def risikomanagement_page():
    content = page_layout('Risikomanagement', current_path='/risiken')

    risks = await _load_risks()
    rows = [_risk_to_row(r) for r in risks]
    options = await _load_options()

    with content:
        with ui.tabs().classes('w-full') as tabs:
            tab_register = ui.tab('Risikoregister', icon='list')
            tab_matrix = ui.tab('Risikomatrix', icon='grid_view')

        with ui.tab_panels(tabs, value=tab_register).classes('w-full'):
            # === Tab 1: Risikoregister ===
            with ui.tab_panel(tab_register):
                with ui.row().classes('w-full items-center mb-3'):
                    total = len(rows)
                    offen = sum(1 for r in rows if r['status'] == 'offen')
                    ui.badge(f'Gesamt: {total}', color='primary').classes('px-3 py-1')
                    ui.badge(f'Offen: {offen}', color='red').classes('px-3 py-1')
                    ui.space()
                    ui.button('Neues Risiko', icon='add', on_click=lambda: open_risk_dialog(None)).props(
                        'color=primary dense'
                    )

                grid = ui.aggrid({
                    'columnDefs': [
                        {'headerName': 'ID', 'field': 'id', 'width': 65},
                        {'headerName': 'Titel', 'field': 'titel', 'flex': 1, 'tooltipField': 'beschreibung'},
                        {'headerName': 'Auswirkung', 'field': 'auswirkung_label', 'width': 130},
                        {'headerName': 'Eintr.wahrsch.', 'field': 'eintritt_label', 'width': 150},
                        {
                            'headerName': 'Relevanz',
                            'field': 'relevanzklasse',
                            'width': 100,
                            'cellClassRules': {
                                'text-red-700 font-bold': "x === 'A'",
                                'text-orange-700 font-bold': "x === 'B'",
                                'text-yellow-700 font-bold': "x === 'C'",
                                'text-green-700 font-bold': "x === 'D'",
                            },
                        },
                        {'headerName': 'Behandlung', 'field': 'behandlung', 'width': 130},
                        {'headerName': 'Status', 'field': 'status', 'width': 100},
                    ],
                    'defaultColDef': {
                        'sortable': True,
                        'filter': True,
                        'resizable': True,
                        'floatingFilter': True,
                    },
                    'rowData': rows,
                    'pagination': True,
                    'paginationPageSize': 20,
                    'rowSelection': 'single',
                    'animateRows': True,
                }, auto_size_columns=False).classes('w-full').style('height: 800px')

            # === Tab 2: Risikomatrix ===
            with ui.tab_panel(tab_matrix):
                if not rows:
                    ui.label('Noch keine Risiken erfasst. Erstellen Sie ein Risiko im Risikoregister.').classes(
                        'text-sm'
                    ).style('color: var(--dk-muted)')
                else:
                    # Legend
                    with ui.row().classes('gap-4 mb-3'):
                        for key in ['A', 'B', 'C', 'D']:
                            color = RELEVANZ_COLORS[key]
                            label = RELEVANZ_LABELS[key]
                            ui.badge(f'{key}: {label}', color=color).classes('px-3 py-1')

                    heatmap_opts = _build_heatmap_data(rows)
                    # Custom color per cell based on relevance class
                    echart = ui.echart(heatmap_opts).classes('w-full').style('height: 540px')

    # --- Risk create/edit dialog ---
    async def open_risk_dialog(risk_id: int | None):
        existing = None
        if risk_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(RiskAssessment).where(RiskAssessment.id == risk_id)
                )).scalar_one_or_none()

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Risiko bearbeiten' if existing else 'Neues Risiko').classes('app-page-title mb-2')

            titel_input = ui.input('Titel', value=existing.titel if existing else '').classes('w-full').props('outlined')
            beschr_input = ui.textarea('Beschreibung', value=existing.beschreibung if existing else '').classes(
                'w-full'
            ).props('outlined rows=3')

            with ui.row().classes('w-full gap-4'):
                gef_opts = {0: '– Keine –'} | dict(options['gefaehrdungen'])
                gef_select = ui.select(
                    gef_opts,
                    label='Gef\u00e4hrdung',
                    value=existing.gefaehrdung_id if existing and existing.gefaehrdung_id else 0,
                ).classes('flex-1').props('outlined')

                kdl_opts = {0: '– Keine –'} | dict(options['kdl'])
                kdl_select = ui.select(
                    kdl_opts,
                    label='kDL-Prozess',
                    value=existing.kdl_prozess_id if existing and existing.kdl_prozess_id else 0,
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                ausw_select = ui.select(
                    AUSWIRKUNG_LABELS,
                    label='Auswirkung',
                    value=existing.auswirkung if existing else 1,
                ).classes('flex-1').props('outlined')

                eintr_select = ui.select(
                    EINTRITTSWAHRSCHEINLICHKEIT_LABELS,
                    label='Eintrittswahrscheinlichkeit',
                    value=existing.eintrittswahrscheinlichkeit if existing else 1,
                ).classes('flex-1').props('outlined')

            # Live relevance preview
            relevanz_label = ui.label('Relevanzklasse: D – Gering (GR\u00dcN)').classes('font-bold text-sm mt-1')

            def update_relevanz():
                au = ausw_select.value
                ew = eintr_select.value
                if au and ew:
                    rel = RISK_MATRIX.get((au, ew), 'D')
                    relevanz_label.text = f'Relevanzklasse: {rel} \u2013 {RELEVANZ_LABELS[rel]}'

            ausw_select.on_value_change(lambda _: update_relevanz())
            eintr_select.on_value_change(lambda _: update_relevanz())

            behandlung_select = ui.select(
                {'offen': 'Offen', 'mindern': 'Mindern', 'vermeiden': 'Vermeiden',
                 'akzeptieren': 'Akzeptieren', 'transferieren': 'Transferieren'},
                label='Behandlung',
                value=existing.risiko_behandlung if existing else 'offen',
            ).classes('w-full').props('outlined')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button(
                    'Speichern',
                    icon='save',
                    on_click=lambda: save_risk(dlg, risk_id, titel_input, beschr_input,
                                               gef_select, kdl_select, ausw_select, eintr_select,
                                               behandlung_select),
                ).props('color=primary')

        if existing:
            update_relevanz()
        dlg.open()

    async def save_risk(dlg, risk_id, titel_input, beschr_input,
                        gef_select, kdl_select, ausw_select, eintr_select,
                        behandlung_select):
        titel = titel_input.value.strip()
        if not titel:
            ui.notify('Titel ist erforderlich', type='warning')
            return

        au = ausw_select.value
        ew = eintr_select.value
        rel = RISK_MATRIX.get((au, ew), 'D')

        async with async_session() as s:
            if risk_id:
                risk = (await s.execute(
                    select(RiskAssessment).where(RiskAssessment.id == risk_id)
                )).scalar_one()
            else:
                risk = RiskAssessment(
                    tenant_id=current_tenant_id(),
                    created_by=current_user_id(),
                )
                s.add(risk)

            risk.titel = titel
            risk.beschreibung = beschr_input.value.strip() or None
            risk.gefaehrdung_id = gef_select.value if gef_select.value else None
            risk.kdl_prozess_id = kdl_select.value if kdl_select.value else None
            risk.auswirkung = au
            risk.eintrittswahrscheinlichkeit = ew
            risk.relevanzklasse = rel
            risk.risiko_behandlung = behandlung_select.value
            risk.updated_by = current_user_id()
            await s.commit()

        dlg.close()
        ui.notify('Risiko gespeichert', type='positive')
        ui.navigate.to('/risiken')
