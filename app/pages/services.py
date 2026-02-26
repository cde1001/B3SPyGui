"""Service-Map & Service-Instanzen page."""

from nicegui import ui
from sqlalchemy import select

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id, has_scope_access
from app.db.engine import async_session
from app.db.models.scope import ServiceType, ServiceInstance, Site
from app.db.models.user import User
from app.utils.constants import (
    CRITICALITY_LEVELS, CRITICALITY_COLORS, SERVICE_INSTANCE_STATUSES, SYSTEMKLASSEN,
)


@ui.page('/services')
async def services_page():
    content = page_layout('Service-Map', current_path='/services')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    # Load data
    async with async_session() as session:
        si_result = await session.execute(
            select(ServiceInstance).where(ServiceInstance.tenant_id == tid)
            .order_by(ServiceInstance.code)
        )
        instances = si_result.scalars().all()

        st_result = await session.execute(select(ServiceType).order_by(ServiceType.code))
        service_types = st_result.scalars().all()

        site_result = await session.execute(
            select(Site).where(Site.tenant_id == tid).order_by(Site.code)
        )
        sites = site_result.scalars().all()

        user_result = await session.execute(
            select(User).where(User.tenant_id == tid, User.is_active.is_(True))
        )
        users = user_result.scalars().all()

    st_map = {st.id: st for st in service_types}
    site_map = {s.id: s for s in sites}
    user_map = {u.id: u for u in users}

    rows = []
    for si in instances:
        st = st_map.get(si.service_type_id)
        site = site_map.get(si.site_id)
        owner = user_map.get(si.owner_user_id)
        rows.append({
            'id': si.id,
            'code': si.code,
            'name': si.name,
            'service_type': st.code if st else '?',
            'service_type_name': st.name if st else '?',
            'site': site.name if site else '?',
            'site_code': site.code if site else '?',
            'owner': owner.display_name if owner else '–',
            'criticality': CRITICALITY_LEVELS.get(si.criticality, si.criticality or '–'),
            'criticality_raw': si.criticality or '',
            'patient_safety': 'Ja' if si.patient_safety_impact else 'Nein',
            'systemklasse': SYSTEMKLASSEN.get(si.systemklasse, '–') if si.systemklasse else '–',
            'status': SERVICE_INSTANCE_STATUSES.get(si.status, si.status),
            'status_raw': si.status,
            'description': si.description or '',
        })

    with content:
        with ui.tabs().classes('w-full') as tabs:
            tab_grid = ui.tab('SERVICE-INSTANZEN').props('icon=list')
            tab_map = ui.tab('SERVICE-MAP').props('icon=hub')

        with ui.tab_panels(tabs, value=tab_grid).classes('w-full'):
            # --- Tab 1: Service-Instanzen AG-Grid ---
            with ui.tab_panel(tab_grid):
                with ui.row().classes('w-full items-center gap-3'):
                    ui.badge(f'Gesamt: {len(rows)}', color='primary')
                    crit_count = sum(1 for r in rows if r['criticality_raw'] == 'critical')
                    if crit_count:
                        ui.badge(f'Kritisch: {crit_count}', color='red')
                    ps_count = sum(1 for r in rows if r['patient_safety'] == 'Ja')
                    if ps_count:
                        ui.badge(f'Patientensicherheit: {ps_count}', color='orange')
                    ui.space()
                    ui.button('+ Neue Service-Instanz', on_click=lambda: open_si_dialog(None)).props('color=primary')

                grid = ui.aggrid({
                    'columnDefs': [
                        {'headerName': 'Code', 'field': 'code', 'width': 160, 'pinned': 'left',
                         'cellStyle': {'fontWeight': '700'}},
                        {'headerName': 'Name', 'field': 'name', 'flex': 2},
                        {'headerName': 'Typ', 'field': 'service_type', 'width': 100},
                        {'headerName': 'Standort', 'field': 'site', 'width': 180},
                        {'headerName': 'Owner', 'field': 'owner', 'width': 150},
                        {'headerName': 'Kritikalität', 'field': 'criticality', 'width': 120,
                         'cellClassRules': {
                             'text-red-700 font-bold': "x === 'Kritisch'",
                             'text-orange-600': "x === 'Hoch'",
                         }},
                        {'headerName': 'Pat.Sicherheit', 'field': 'patient_safety', 'width': 130,
                         'cellClassRules': {'text-red-700 font-bold': "x === 'Ja'"}},
                        {'headerName': 'Systemklasse', 'field': 'systemklasse', 'width': 130},
                        {'headerName': 'Status', 'field': 'status', 'width': 110},
                    ],
                    'defaultColDef': {
                        'sortable': True, 'filter': True, 'resizable': True, 'floatingFilter': True,
                    },
                    'rowData': rows,
                    'pagination': True,
                    'paginationPageSize': 20,
                    'paginationPageSizeSelector': [20, 50, 100],
                    'animateRows': True,
                    'rowSelection': 'single',
                }, auto_size_columns=False).classes('w-full').style('height: 800px')

            # --- Tab 2: Service-Map (EChart tree) ---
            with ui.tab_panel(tab_map):
                _build_service_map(sites, instances, st_map)

    # --- Dialog ---
    async def open_si_dialog(si_id: int | None):
        existing = None
        if si_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(ServiceInstance).where(
                        ServiceInstance.id == si_id, ServiceInstance.tenant_id == tid
                    )
                )).scalar_one_or_none()

        st_opts = {st.id: f'{st.code} – {st.name}' for st in service_types}
        site_opts = {s.id: f'{s.code} – {s.name}' for s in sites}
        user_opts = {0: '– Kein Owner –'} | {u.id: u.display_name for u in users}
        crit_opts = CRITICALITY_LEVELS
        status_opts = SERVICE_INSTANCE_STATUSES
        sk_opts = {0: '– Keine –'} | SYSTEMKLASSEN

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Service-Instanz bearbeiten' if existing else 'Neue Service-Instanz').classes('app-page-title mb-2')

            with ui.row().classes('w-full gap-4'):
                code_input = ui.input('Code (z.B. PACS@KlinikA)',
                                      value=existing.code if existing else '').classes('flex-1').props('outlined')
                name_input = ui.input('Name',
                                      value=existing.name if existing else '').classes('flex-[2]').props('outlined')

            with ui.row().classes('w-full gap-4'):
                type_select = ui.select(
                    st_opts, label='Service-Typ',
                    value=existing.service_type_id if existing else next(iter(st_opts), None),
                ).classes('flex-1').props('outlined')
                site_select = ui.select(
                    site_opts, label='Standort',
                    value=existing.site_id if existing else next(iter(site_opts), None),
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                owner_select = ui.select(
                    user_opts, label='Owner',
                    value=existing.owner_user_id if existing and existing.owner_user_id else 0,
                ).classes('flex-1').props('outlined')
                crit_select = ui.select(
                    crit_opts, label='Kritikalität',
                    value=existing.criticality if existing else 'medium',
                ).classes('flex-1').props('outlined')
                status_select = ui.select(
                    status_opts, label='Status',
                    value=existing.status if existing else 'active',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4 items-center'):
                sk_select = ui.select(
                    sk_opts, label='Systemklasse',
                    value=existing.systemklasse if existing and existing.systemklasse else 0,
                ).classes('flex-1').props('outlined')
                ps_switch = ui.switch('Patientensicherheit betroffen',
                                      value=existing.patient_safety_impact if existing else False)

            desc_input = ui.textarea(
                'Beschreibung', value=existing.description if existing else '',
            ).classes('w-full').props('outlined rows=3')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_si(
                    dlg, si_id, code_input, name_input, type_select, site_select,
                    owner_select, crit_select, status_select, sk_select, ps_switch, desc_input,
                )).props('color=primary')

        dlg.open()

    async def save_si(dlg, si_id, code_input, name_input, type_select, site_select,
                      owner_select, crit_select, status_select, sk_select, ps_switch, desc_input):
        code = code_input.value.strip()
        name = name_input.value.strip()
        if not code or not name:
            ui.notify('Code und Name sind erforderlich', type='warning')
            return

        async with async_session() as s:
            if si_id:
                si = (await s.execute(
                    select(ServiceInstance).where(ServiceInstance.id == si_id, ServiceInstance.tenant_id == tid)
                )).scalar_one_or_none()
                if not si:
                    ui.notify('Service-Instanz nicht gefunden', type='warning')
                    return
                if not has_scope_access('service_instance', si.id):
                    ui.notify('Keine Berechtigung fuer diese Service-Instanz', type='warning')
                    return
            else:
                si = ServiceInstance(tenant_id=tid, created_by=current_user_id())
                s.add(si)

            si.code = code
            si.name = name
            si.service_type_id = type_select.value
            si.site_id = site_select.value
            si.owner_user_id = owner_select.value if owner_select.value else None
            si.criticality = crit_select.value
            si.status = status_select.value
            si.systemklasse = sk_select.value if sk_select.value else None
            si.patient_safety_impact = ps_switch.value
            si.description = desc_input.value.strip() or None
            si.updated_by = current_user_id()
            await s.commit()

        dlg.close()
        ui.notify('Service-Instanz gespeichert', type='positive')
        ui.navigate.to('/services')

    async def on_cell_clicked(event):
        row = event.args['data']
        await open_si_dialog(row['id'])

    grid.on('cellDoubleClicked', on_cell_clicked)


def _build_service_map(sites, instances, st_map):
    """Build an EChart tree showing Sites -> ServiceInstances."""
    site_map = {s.id: s for s in sites}

    # Build tree nodes: top-level sites (no parent) first
    def build_children(parent_id):
        children = []
        for s in sites:
            if s.parent_site_id == parent_id:
                node = {
                    'name': s.name,
                    'itemStyle': {'color': '#0369ad'},
                    'children': [],
                }
                # Add service instances for this site
                for si in instances:
                    if si.site_id == s.id:
                        st = st_map.get(si.service_type_id)
                        color = '#d9534f' if si.criticality == 'critical' else (
                            '#f0ad4e' if si.criticality == 'high' else '#5aaa28'
                        )
                        node['children'].append({
                            'name': f'{st.code if st else "?"}: {si.name}',
                            'itemStyle': {'color': color},
                        })
                # Add child sites recursively
                node['children'].extend(build_children(s.id))
                children.append(node)
        return children

    root_sites = [s for s in sites if s.parent_site_id is None]
    tree_data = []
    for rs in root_sites:
        node = {
            'name': rs.name,
            'itemStyle': {'color': '#0369ad'},
            'children': [],
        }
        for si in instances:
            if si.site_id == rs.id:
                st = st_map.get(si.service_type_id)
                color = '#d9534f' if si.criticality == 'critical' else (
                    '#f0ad4e' if si.criticality == 'high' else '#5aaa28'
                )
                node['children'].append({
                    'name': f'{st.code if st else "?"}: {si.name}',
                    'itemStyle': {'color': color},
                })
        node['children'].extend(build_children(rs.id))
        tree_data.append(node)

    if not tree_data:
        ui.label('Keine Standorte oder Services vorhanden. Bitte zuerst Standorte und Service-Instanzen anlegen.').classes('text-gray-500 p-8')
        return

    chart_opts = {
        'tooltip': {'trigger': 'item', 'triggerOn': 'mousemove'},
        'series': [{
            'type': 'tree',
            'data': tree_data,
            'top': '5%',
            'left': '10%',
            'bottom': '5%',
            'right': '25%',
            'symbolSize': 12,
            'orient': 'LR',
            'label': {
                'position': 'left',
                'verticalAlign': 'middle',
                'align': 'right',
                'fontSize': 13,
                'fontFamily': 'Verdana',
            },
            'leaves': {
                'label': {
                    'position': 'right',
                    'verticalAlign': 'middle',
                    'align': 'left',
                },
            },
            'expandAndCollapse': True,
            'initialTreeDepth': 3,
            'animationDurationUpdate': 750,
        }],
    }
    ui.echart(chart_opts).classes('w-full').style('height: 600px')
