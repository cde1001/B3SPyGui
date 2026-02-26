from nicegui import ui
from sqlalchemy import select
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.anforderung import Anforderung
from app.db.models.implementation import ImplementationStatus
from app.db.models.user import User
from app.auth.session import current_tenant_id, current_user_id
from app.utils.constants import DEKLARATION_LABELS, IMPLEMENTATION_STATUSES, STATUS_COLORS


@ui.page('/anforderungen')
async def anforderungen_page():
    detail_drawer = ui.right_drawer(value=False).classes('detail-drawer w-[650px]')

    content = page_layout('B3S Anforderungen', current_path='/anforderungen')

    tid = current_tenant_id()

    # Load data
    async with async_session() as session:
        anf_result = await session.execute(
            select(Anforderung).order_by(Anforderung.anf_id)
        )
        anforderungen = anf_result.scalars().all()

        # Load implementation status for this tenant
        impl_result = await session.execute(
            select(ImplementationStatus).where(ImplementationStatus.tenant_id == tid)
        )
        impl_map = {impl.anforderung_id: impl for impl in impl_result.scalars().all()}

        # Load users for responsible person display
        user_result = await session.execute(
            select(User).where(User.tenant_id == tid, User.is_active == True)
        )
        users = {u.id: u.display_name for u in user_result.scalars().all()}

    rows = []
    for a in anforderungen:
        impl = impl_map.get(a.id)
        status_key = impl.status if impl else 'nicht_begonnen'
        verantwortlicher = users.get(impl.verantwortlicher_id) if impl and impl.verantwortlicher_id else ''
        rows.append({
            'id': a.id,
            'anf_id': a.anf_id,
            'kapitel_nr': a.kapitel_nr,
            'kapitel_titel': a.kapitel_titel or '',
            'deklaration': a.deklaration,
            'beschreibung': a.beschreibung,
            'aufgehoben': 'Ja' if a.aufgehoben else '',
            'status': IMPLEMENTATION_STATUSES.get(status_key, status_key),
            'status_key': status_key,
            'verantwortlicher': verantwortlicher,
            'bemerkung': impl.bemerkung if impl else '',
        })

    aktiv_count = sum(1 for r in rows if not r['aufgehoben'])
    muss_count = sum(1 for r in rows if r['deklaration'] == 'MUSS' and not r['aufgehoben'])
    umgesetzt_count = sum(1 for r in rows if r['status_key'] == 'umgesetzt' and not r['aufgehoben'])

    with content:
        # Stats badges
        with ui.row().classes('gap-3 flex-wrap'):
            ui.badge(f'Aktive Anforderungen: {aktiv_count}', color='primary').classes('px-3 py-1')
            ui.badge(f'MUSS: {muss_count}', color='red').classes('px-3 py-1')
            ui.badge(f'Umgesetzt: {umgesetzt_count}', color='green').classes('px-3 py-1')
            if aktiv_count > 0:
                pct = round(umgesetzt_count / aktiv_count * 100)
                ui.badge(f'Compliance: {pct}%', color='green' if pct >= 80 else 'orange' if pct >= 50 else 'red').classes('px-3 py-1')

        # AG-Grid table
        grid = ui.aggrid({
            'columnDefs': [
                {
                    'headerName': 'ANF-ID',
                    'field': 'anf_id',
                    'width': 110,
                    'sort': 'asc',
                    'cellStyle': {'fontWeight': '700'},
                    'pinned': 'left',
                },
                {
                    'headerName': 'Kapitel',
                    'field': 'kapitel_nr',
                    'width': 90,
                },
                {
                    'headerName': 'Dekl.',
                    'field': 'deklaration',
                    'width': 80,
                    'cellClassRules': {
                        'text-red-700 font-bold': "x === 'MUSS'",
                        'text-orange-700 font-bold': "x === 'SOLL'",
                        'text-blue-700': "x === 'KANN'",
                    },
                },
                {
                    'headerName': 'Beschreibung',
                    'field': 'beschreibung',
                    'flex': 1,
                    'minWidth': 250,
                    'tooltipField': 'beschreibung',
                },
                {
                    'headerName': 'Status',
                    'field': 'status',
                    'width': 160,
                    'cellClassRules': {
                        'text-red-700': "x === 'Nicht begonnen'",
                        'text-orange-700': "x === 'In Bearbeitung' || x === 'Teilweise umgesetzt'",
                        'text-green-700 font-bold': "x === 'Umgesetzt'",
                        'text-grey': "x === 'Nicht anwendbar'",
                    },
                },
                {
                    'headerName': 'Verantwortlich',
                    'field': 'verantwortlicher',
                    'width': 140,
                },
            ],
            'defaultColDef': {
                'sortable': True,
                'filter': True,
                'resizable': True,
                'floatingFilter': True,
            },
            'rowData': rows,
            'pagination': True,
            'paginationPageSize': 30,
            'paginationPageSizeSelector': [20, 30, 50, 100],
            'animateRows': True,
            'tooltipShowDelay': 300,
            'rowSelection': 'single',
        }, auto_size_columns=False).classes('w-full').style('height: 800px')

    # --- Detail drawer with inline status editing ---
    async def show_detail(e):
        row = e.args['data']
        anforderung_id = row['id']
        dekl_label, dekl_color = DEKLARATION_LABELS.get(row['deklaration'], (row['deklaration'], 'grey'))

        # Fetch fresh implementation data
        async with async_session() as s:
            impl = (await s.execute(
                select(ImplementationStatus).where(
                    ImplementationStatus.tenant_id == tid,
                    ImplementationStatus.anforderung_id == anforderung_id,
                )
            )).scalar_one_or_none()

        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes('p-4 gap-3'):
                # Header
                with ui.row().classes('items-center gap-2'):
                    ui.badge(row['anf_id'], color='primary').classes('text-sm px-2')
                    ui.badge(dekl_label, color=dekl_color).classes('text-sm px-2')
                ui.label(f"Kapitel {row['kapitel_nr']}: {row['kapitel_titel']}").classes('detail-title')
                if row['aufgehoben']:
                    ui.badge('AUFGEHOBEN', color='grey').classes('text-sm')

                # Requirement text
                ui.separator()
                ui.label('Anforderung').classes('detail-label')
                ui.label(row['beschreibung']).classes('detail-text')

                # --- Implementation status editing ---
                ui.separator()
                ui.label('Umsetzungsstatus').classes('detail-label')

                status_select = ui.select(
                    IMPLEMENTATION_STATUSES,
                    label='Status',
                    value=impl.status if impl else 'nicht_begonnen',
                ).classes('w-full').props('outlined dense')

                user_opts = {0: '\u2013 Nicht zugewiesen \u2013'} | users
                verantw_select = ui.select(
                    user_opts,
                    label='Verantwortlich',
                    value=impl.verantwortlicher_id if impl and impl.verantwortlicher_id else 0,
                ).classes('w-full').props('outlined dense')

                bemerkung_input = ui.textarea(
                    'Bemerkung',
                    value=impl.bemerkung if impl and impl.bemerkung else '',
                ).classes('w-full').props('outlined dense rows=3')

                async def save_status():
                    async with async_session() as s:
                        existing = (await s.execute(
                            select(ImplementationStatus).where(
                                ImplementationStatus.tenant_id == tid,
                                ImplementationStatus.anforderung_id == anforderung_id,
                            )
                        )).scalar_one_or_none()

                        if existing:
                            existing.status = status_select.value
                            existing.verantwortlicher_id = verantw_select.value if verantw_select.value else None
                            existing.bemerkung = bemerkung_input.value.strip() or None
                            existing.updated_by = current_user_id()
                        else:
                            new_impl = ImplementationStatus(
                                tenant_id=tid,
                                anforderung_id=anforderung_id,
                                status=status_select.value,
                                verantwortlicher_id=verantw_select.value if verantw_select.value else None,
                                bemerkung=bemerkung_input.value.strip() or None,
                                created_by=current_user_id(),
                            )
                            s.add(new_impl)
                        await s.commit()

                    ui.notify('Status gespeichert', type='positive')
                    detail_drawer.set_value(False)
                    # Update local row data + grid
                    for r in rows:
                        if r['id'] == anforderung_id:
                            r['status'] = IMPLEMENTATION_STATUSES.get(status_select.value, status_select.value)
                            r['status_key'] = status_select.value
                            r['verantwortlicher'] = users.get(verantw_select.value, '') if verantw_select.value else ''
                            r['bemerkung'] = bemerkung_input.value.strip() or ''
                            break
                    grid.update()

                with ui.row().classes('w-full justify-end gap-2 mt-2'):
                    ui.button('Schlie\u00dfen', on_click=lambda: detail_drawer.set_value(False)).props(
                        'flat dense color=dark'
                    )
                    ui.button('Speichern', icon='save', on_click=save_status).props('dense color=primary')

        detail_drawer.set_value(True)

    grid.on('cellDoubleClicked', show_detail)


@ui.page('/massnahmen')
def massnahmen_legacy_redirect():
    """Legacy route: redirect old measures page to new requirements page."""
    ui.navigate.to('/anforderungen')
