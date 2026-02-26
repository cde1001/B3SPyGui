"""Controls Workbench -- B3S ControlInstance management per scope."""

from nicegui import ui
from sqlalchemy import select, func

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id, has_scope_access
from app.db.engine import async_session
from app.db.models.control import ControlInstance
from app.db.models.anforderung import Anforderung
from app.db.models.scope import Site, ServiceInstance
from app.db.models.user import User
from app.utils.constants import (
    CONTROL_STATUSES, CONTROL_STATUS_COLORS, SCOPE_TYPES, DEKLARATION_LABELS,
)


@ui.page('/controls')
async def controls_page():
    detail_drawer = ui.right_drawer(value=False).classes('detail-drawer w-[728px]')
    content = page_layout('Controls Workbench', current_path='/controls')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    # Load data
    async with async_session() as session:
        ci_result = await session.execute(
            select(ControlInstance).where(ControlInstance.tenant_id == tid)
        )
        control_instances = ci_result.scalars().all()

        anf_result = await session.execute(
            select(Anforderung).order_by(Anforderung.anf_id)
        )
        anforderungen = anf_result.scalars().all()

        site_result = await session.execute(
            select(Site).where(Site.tenant_id == tid).order_by(Site.code)
        )
        sites = site_result.scalars().all()

        si_result = await session.execute(
            select(ServiceInstance).where(ServiceInstance.tenant_id == tid)
        )
        service_instances = si_result.scalars().all()

        user_result = await session.execute(
            select(User).where(User.tenant_id == tid, User.is_active.is_(True))
        )
        users = user_result.scalars().all()

    anf_map = {a.id: a for a in anforderungen}
    site_map = {s.id: s for s in sites}
    si_map = {si.id: si for si in service_instances}
    user_map = {u.id: u for u in users}

    def scope_label(scope_type, scope_ref_id):
        if scope_type == 'tenant':
            return 'Mandant'
        if scope_type == 'site':
            s = site_map.get(scope_ref_id)
            return s.name if s else f'Site #{scope_ref_id}'
        if scope_type == 'service_instance':
            si = si_map.get(scope_ref_id)
            return si.code if si else f'SI #{scope_ref_id}'
        return f'{scope_type} #{scope_ref_id}'

    rows = []
    for ci in control_instances:
        anf = anf_map.get(ci.anforderung_id)
        owner = user_map.get(ci.owner_user_id)
        if not anf:
            continue
        rows.append({
            'id': ci.id,
            'anf_id': anf.anf_id,
            'kapitel': anf.kapitel_nr,
            'deklaration': anf.deklaration,
            'beschreibung': anf.beschreibung[:120] + '...' if len(anf.beschreibung) > 120 else anf.beschreibung,
            'beschreibung_full': anf.beschreibung,
            'scope_type': SCOPE_TYPES.get(ci.scope_type, ci.scope_type),
            'scope_type_raw': ci.scope_type,
            'scope_ref_id': ci.scope_ref_id,
            'scope': scope_label(ci.scope_type, ci.scope_ref_id),
            'status': CONTROL_STATUSES.get(ci.status, ci.status),
            'status_raw': ci.status,
            'owner': owner.display_name if owner else '–',
            'owner_user_id': ci.owner_user_id,
            'due_date': ci.due_date.isoformat() if ci.due_date else '',
            'bemerkung': ci.bemerkung or '',
            'anforderung_id': ci.anforderung_id,
        })

    # Status counts
    status_counts = {}
    for r in rows:
        s = r['status_raw']
        status_counts[s] = status_counts.get(s, 0) + 1

    with content:
        # Stats
        with ui.row().classes('w-full items-center gap-3 flex-wrap'):
            ui.badge(f'Gesamt: {len(rows)}', color='primary')
            for st_key, st_label in CONTROL_STATUSES.items():
                count = status_counts.get(st_key, 0)
                if count:
                    ui.badge(f'{st_label}: {count}', color=CONTROL_STATUS_COLORS.get(st_key, 'grey'))

            verified = status_counts.get('verified', 0)
            total = len(rows) or 1
            pct = int(verified / total * 100)
            ui.badge(f'Compliance: {pct}%', color='secondary')

            ui.space()
            ui.button('Controls initialisieren', icon='playlist_add',
                       on_click=lambda: open_init_dialog()).props('color=primary outline')

        # AG-Grid
        grid = ui.aggrid({
            'columnDefs': [
                {'headerName': 'ANF-ID', 'field': 'anf_id', 'width': 100, 'pinned': 'left',
                 'cellStyle': {'fontWeight': '700'}},
                {'headerName': 'Kapitel', 'field': 'kapitel', 'width': 100},
                {'headerName': 'Deklaration', 'field': 'deklaration', 'width': 110,
                 'cellClassRules': {
                     'text-red-700 font-bold': "x === 'MUSS'",
                     'text-orange-600': "x === 'SOLL'",
                     'text-blue-600': "x === 'KANN'",
                 }},
                {'headerName': 'Beschreibung', 'field': 'beschreibung', 'flex': 2,
                 'tooltipField': 'beschreibung_full'},
                {'headerName': 'Scope', 'field': 'scope', 'width': 170},
                {'headerName': 'Status', 'field': 'status', 'width': 160,
                 'cellClassRules': {
                     'text-red-700': "x === 'Nicht begonnen'",
                     'text-orange-600': "x === 'In Bearbeitung'",
                     'text-blue-600': "x === 'Implementiert'",
                     'text-teal-600': "x === 'Nachweis vollständig'",
                     'text-green-700 font-bold': "x === 'Verifiziert'",
                     'text-purple-600': "x === 'Ausnahme'",
                 }},
                {'headerName': 'Owner', 'field': 'owner', 'width': 140},
                {'headerName': 'Fällig', 'field': 'due_date', 'width': 110},
            ],
            'defaultColDef': {
                'sortable': True, 'filter': True, 'resizable': True, 'floatingFilter': True,
            },
            'rowData': rows,
            'pagination': True,
            'paginationPageSize': 30,
            'paginationPageSizeSelector': [20, 30, 50, 100],
            'animateRows': True,
            'rowSelection': 'single',
        }, auto_size_columns=False).classes('w-full').style('height: 800px')

    # --- Detail drawer ---
    async def show_detail(event):
        row = event.args['data']
        ci_id = row['id']

        async with async_session() as s:
            ci = (await s.execute(
                select(ControlInstance).where(ControlInstance.id == ci_id, ControlInstance.tenant_id == tid)
            )).scalar_one_or_none()

        if not ci:
            return

        anf = anf_map.get(ci.anforderung_id)

        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes('p-4 gap-3'):
                ui.label(f'{anf.anf_id} – {anf.kapitel_nr}').classes('detail-title')
                ui.label(anf.deklaration).classes('text-xs font-bold')

                ui.label('ANFORDERUNG').classes('detail-label mt-2')
                ui.label(anf.beschreibung).classes('detail-text')

                ui.separator()

                ui.label('SCOPE').classes('detail-label')
                ui.label(scope_label(ci.scope_type, ci.scope_ref_id)).classes('detail-text')

                ui.label('STATUS').classes('detail-label mt-2')
                user_opts = {0: '– Kein Owner –'} | {u.id: u.display_name for u in users}
                status_select = ui.select(
                    CONTROL_STATUSES, label='Status', value=ci.status,
                ).classes('w-full').props('outlined')
                owner_select = ui.select(
                    user_opts, label='Owner',
                    value=ci.owner_user_id if ci.owner_user_id else 0,
                ).classes('w-full').props('outlined')
                due_input = ui.input(
                    'Fälligkeitsdatum (YYYY-MM-DD)',
                    value=ci.due_date.isoformat() if ci.due_date else '',
                ).classes('w-full').props('outlined')
                bemerkung_input = ui.textarea(
                    'Bemerkung', value=ci.bemerkung or '',
                ).classes('w-full').props('outlined rows=3')

                async def save_control():
                    from datetime import date as date_type
                    async with async_session() as s:
                        ctrl = (await s.execute(
                            select(ControlInstance).where(ControlInstance.id == ci_id, ControlInstance.tenant_id == tid)
                        )).scalar_one_or_none()
                        if not ctrl:
                            ui.notify('Control nicht gefunden', type='warning')
                            return
                        if not has_scope_access(ctrl.scope_type, ctrl.scope_ref_id):
                            ui.notify('Keine Berechtigung fuer diesen Scope', type='warning')
                            return
                        ctrl.status = status_select.value
                        ctrl.owner_user_id = owner_select.value if owner_select.value else None
                        try:
                            ctrl.due_date = date_type.fromisoformat(due_input.value) if due_input.value.strip() else None
                        except ValueError:
                            ui.notify('Ungültiges Datum', type='warning')
                            return
                        ctrl.bemerkung = bemerkung_input.value.strip() or None
                        ctrl.updated_by = current_user_id()
                        await s.commit()
                    ui.notify('Gespeichert', type='positive')
                    detail_drawer.set_value(False)
                    # Update local row data + grid
                    for r in rows:
                        if r['id'] == ci_id:
                            r['status'] = CONTROL_STATUSES.get(status_select.value, status_select.value)
                            r['status_raw'] = status_select.value
                            owner = user_map.get(owner_select.value)
                            r['owner'] = owner.display_name if owner else '–'
                            r['owner_user_id'] = owner_select.value if owner_select.value else None
                            r['due_date'] = due_input.value.strip() if due_input.value.strip() else ''
                            r['bemerkung'] = bemerkung_input.value.strip() or ''
                            break
                    grid.update()

                with ui.row().classes('w-full gap-2 mt-2'):
                    ui.button('Speichern', icon='save', on_click=save_control).props('color=primary')
                    ui.button('Schließen', on_click=lambda: detail_drawer.set_value(False)).props('flat color=dark')

            detail_drawer.set_value(True)

    grid.on('cellDoubleClicked', show_detail)

    # --- Init dialog ---
    async def open_init_dialog():
        scope_opts = {'tenant': 'Mandant (verbundweit)'}
        for s in sites:
            scope_opts[f'site:{s.id}'] = f'Standort: {s.name}'
        for si in service_instances:
            scope_opts[f'service_instance:{si.id}'] = f'Service: {si.code}'

        deklaration_opts = {'MUSS': 'Nur MUSS', 'MUSS_SOLL': 'MUSS + SOLL', 'ALL': 'Alle (MUSS/SOLL/KANN)'}

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 650px; min-height: 300px'):
            ui.label('Controls initialisieren').classes('app-page-title mb-2')
            ui.label('Erzeugt ControlInstances für alle ausgewählten Anforderungen im gewählten Scope.').classes('text-sm text-gray-500 mb-3')

            scope_select = ui.select(scope_opts, label='Scope', value='tenant').classes('w-full').props('outlined')
            dekl_select = ui.select(deklaration_opts, label='Anforderungstypen', value='MUSS_SOLL').classes('w-full').props('outlined')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Initialisieren', icon='playlist_add',
                           on_click=lambda: init_controls(dlg, scope_select, dekl_select)).props('color=primary')

        dlg.open()

    async def init_controls(dlg, scope_select, dekl_select):
        scope_val = scope_select.value
        if scope_val == 'tenant':
            scope_type = 'tenant'
            scope_ref_id = tid
        else:
            parts = scope_val.split(':')
            scope_type = parts[0]
            scope_ref_id = int(parts[1])

        dekl_val = dekl_select.value
        filter_dekl = []
        if dekl_val == 'MUSS':
            filter_dekl = ['MUSS']
        elif dekl_val == 'MUSS_SOLL':
            filter_dekl = ['MUSS', 'SOLL']
        else:
            filter_dekl = ['MUSS', 'SOLL', 'KANN']

        created = 0
        async with async_session() as s:
            # Get applicable Anforderungen
            anf_query = select(Anforderung).where(
                Anforderung.deklaration.in_(filter_dekl),
                Anforderung.aufgehoben.is_(False),
            )
            anfs = (await s.execute(anf_query)).scalars().all()

            # Get existing ControlInstances for this scope
            existing = (await s.execute(
                select(ControlInstance.anforderung_id).where(
                    ControlInstance.tenant_id == tid,
                    ControlInstance.scope_type == scope_type,
                    ControlInstance.scope_ref_id == scope_ref_id,
                )
            )).scalars().all()
            existing_set = set(existing)

            for anf in anfs:
                if anf.id not in existing_set:
                    s.add(ControlInstance(
                        tenant_id=tid,
                        anforderung_id=anf.id,
                        scope_type=scope_type,
                        scope_ref_id=scope_ref_id,
                        status='not_started',
                        created_by=current_user_id(),
                    ))
                    created += 1
            await s.commit()

        dlg.close()
        ui.notify(f'{created} Controls initialisiert', type='positive')
        ui.navigate.to('/controls')
