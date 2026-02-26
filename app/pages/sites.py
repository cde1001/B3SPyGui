"""Standorte & Verbund-Verwaltung page."""

from nicegui import ui
from sqlalchemy import select, func

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id, has_any_role, has_scope_access
from app.db.engine import async_session
from app.db.models.scope import Site
from app.utils.constants import SITE_TYPES


@ui.page('/sites')
async def sites_page():
    content = page_layout('Standorte & Verbund', current_path='/sites')

    if not has_any_role('admin', 'isb'):
        with content:
            ui.label('Keine Berechtigung fuer diese Seite.').classes('text-red-700')
        return

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        result = await session.execute(
            select(Site).where(Site.tenant_id == tid).order_by(Site.site_type, Site.code)
        )
        all_sites = result.scalars().all()

    # Build lookup for parent names
    site_map = {s.id: s for s in all_sites}

    rows = []
    for s in all_sites:
        parent_name = site_map[s.parent_site_id].name if s.parent_site_id and s.parent_site_id in site_map else ''
        rows.append({
            'id': s.id,
            'code': s.code,
            'name': s.name,
            'site_type': SITE_TYPES.get(s.site_type, s.site_type),
            'site_type_raw': s.site_type,
            'parent': parent_name,
            'parent_id': s.parent_site_id,
            'b3s_scope': 'Ja' if s.is_b3s_scope else 'Nein',
            'is_b3s_scope': s.is_b3s_scope,
            'description': s.description or '',
        })

    with content:
        # Stats badges
        with ui.row().classes('w-full items-center gap-3'):
            ui.badge(f'Gesamt: {len(rows)}', color='primary')
            scope_count = sum(1 for r in rows if r['is_b3s_scope'])
            ui.badge(f'Im B3S-Scope: {scope_count}', color='secondary')
            ui.space()
            ui.button('+ Neuer Standort', on_click=lambda: open_site_dialog(None)).props('color=primary')

        # AG-Grid
        grid = ui.aggrid({
            'columnDefs': [
                {'headerName': 'Code', 'field': 'code', 'width': 130, 'pinned': 'left',
                 'cellStyle': {'fontWeight': '700'}},
                {'headerName': 'Name', 'field': 'name', 'flex': 2},
                {'headerName': 'Typ', 'field': 'site_type', 'width': 160},
                {'headerName': 'Übergeordnet', 'field': 'parent', 'flex': 1},
                {'headerName': 'B3S-Scope', 'field': 'b3s_scope', 'width': 120,
                 'cellClassRules': {
                     'text-green-700 font-bold': "x === 'Ja'",
                     'text-gray-400': "x === 'Nein'",
                 }},
                {'headerName': 'Beschreibung', 'field': 'description', 'flex': 2,
                 'tooltipField': 'description'},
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
            'paginationPageSizeSelector': [20, 50, 100],
            'animateRows': True,
            'rowSelection': 'single',
        }, auto_size_columns=False).classes('w-full').style('height: 800px')

    async def open_site_dialog(site_id: int | None):
        existing = None
        if site_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(Site).where(Site.id == site_id, Site.tenant_id == tid)
                )).scalar_one_or_none()

        # Parent options
        parent_opts = {0: '– Keine –'}
        for s in all_sites:
            if not site_id or s.id != site_id:
                parent_opts[s.id] = f'{s.code} – {s.name}'

        type_opts = dict(SITE_TYPES)

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 806px; min-height: 520px'):
            ui.label('Standort bearbeiten' if existing else 'Neuer Standort').classes('app-page-title mb-2')

            with ui.row().classes('w-full gap-4'):
                code_input = ui.input('Code', value=existing.code if existing else '').classes('flex-1').props('outlined')
                name_input = ui.input('Name', value=existing.name if existing else '').classes('flex-[2]').props('outlined')

            with ui.row().classes('w-full gap-4'):
                type_select = ui.select(
                    type_opts, label='Typ',
                    value=existing.site_type if existing else 'klinik',
                ).classes('flex-1').props('outlined')
                parent_select = ui.select(
                    parent_opts, label='Übergeordneter Standort',
                    value=existing.parent_site_id if existing and existing.parent_site_id else 0,
                ).classes('flex-1').props('outlined')

            scope_switch = ui.switch('Im B3S-Scope', value=existing.is_b3s_scope if existing else True)

            desc_input = ui.textarea(
                'Beschreibung', value=existing.description if existing else '',
            ).classes('w-full').props('outlined rows=3')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button(
                    'Speichern', icon='save',
                    on_click=lambda: save_site(
                        dlg, site_id, code_input, name_input, type_select,
                        parent_select, scope_switch, desc_input,
                    ),
                ).props('color=primary')

        dlg.open()

    async def save_site(dlg, site_id, code_input, name_input, type_select,
                        parent_select, scope_switch, desc_input):
        code = code_input.value.strip().upper()
        name = name_input.value.strip()
        if not code or not name:
            ui.notify('Code und Name sind erforderlich', type='warning')
            return

        async with async_session() as s:
            if site_id:
                site = (await s.execute(
                    select(Site).where(Site.id == site_id, Site.tenant_id == tid)
                )).scalar_one_or_none()
                if not site:
                    ui.notify('Standort nicht gefunden', type='warning')
                    return
                if not has_scope_access('site', site.id):
                    ui.notify('Keine Berechtigung fuer diesen Standort', type='warning')
                    return
            else:
                site = Site(tenant_id=tid, created_by=current_user_id())
                s.add(site)

            site.code = code
            site.name = name
            site.site_type = type_select.value
            site.parent_site_id = parent_select.value if parent_select.value else None
            site.is_b3s_scope = scope_switch.value
            site.description = desc_input.value.strip() or None
            site.updated_by = current_user_id()
            await s.commit()

        dlg.close()
        ui.notify('Standort gespeichert', type='positive')
        ui.navigate.to('/sites')

    async def on_cell_clicked(event):
        row = event.args['data']
        await open_site_dialog(row['id'])

    grid.on('cellDoubleClicked', on_cell_clicked)
