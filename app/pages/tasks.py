"""Task Board page -- Liste + Kanban view."""

from nicegui import ui
from sqlalchemy import select

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id
from app.db.engine import async_session
from app.db.models.task import Task
from app.db.models.scope import Site, ServiceInstance
from app.db.models.user import User
from app.utils.constants import (
    TASK_STATUSES, TASK_STATUS_COLORS, TASK_PRIORITIES, TASK_PRIORITY_COLORS,
    TASK_TYPES, SCOPE_TYPES,
)


@ui.page('/tasks')
async def tasks_page():
    content = page_layout('Aufgaben', current_path='/tasks')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        task_result = await session.execute(
            select(Task).where(Task.tenant_id == tid).order_by(Task.due_date)
        )
        tasks = task_result.scalars().all()

        user_result = await session.execute(
            select(User).where(User.tenant_id == tid, User.is_active.is_(True))
        )
        users = user_result.scalars().all()

        si_result = await session.execute(
            select(ServiceInstance).where(ServiceInstance.tenant_id == tid)
        )
        service_instances = si_result.scalars().all()

        site_result = await session.execute(
            select(Site).where(Site.tenant_id == tid)
        )
        sites = site_result.scalars().all()

    user_map = {u.id: u for u in users}
    si_map = {si.id: si for si in service_instances}
    site_map = {s.id: s for s in sites}

    def scope_label(scope_type, scope_ref_id):
        if not scope_type:
            return '–'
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
    for t in tasks:
        assignee = user_map.get(t.assignee_user_id)
        rows.append({
            'id': t.id,
            'titel': t.titel,
            'task_type': TASK_TYPES.get(t.task_type, t.task_type or '–'),
            'task_type_raw': t.task_type or '',
            'priority': TASK_PRIORITIES.get(t.priority, t.priority),
            'priority_raw': t.priority,
            'status': TASK_STATUSES.get(t.status, t.status),
            'status_raw': t.status,
            'assignee': assignee.display_name if assignee else '–',
            'scope': scope_label(t.scope_type, t.scope_ref_id),
            'due_date': t.due_date.isoformat() if t.due_date else '',
            'beschreibung': t.beschreibung or '',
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
            for st_key, st_label in TASK_STATUSES.items():
                count = status_counts.get(st_key, 0)
                if count:
                    ui.badge(f'{st_label}: {count}', color=TASK_STATUS_COLORS.get(st_key, 'grey'))
            overdue = sum(1 for r in rows if r['due_date'] and r['status_raw'] not in ('done',)
                          and r['due_date'] < __import__('datetime').date.today().isoformat())
            if overdue:
                ui.badge(f'Überfällig: {overdue}', color='red')
            ui.space()
            ui.button('+ Neue Aufgabe', on_click=lambda: open_task_dialog(None)).props('color=primary')

        with ui.tabs().classes('w-full') as tabs:
            tab_list = ui.tab('LISTE').props('icon=list')
            tab_kanban = ui.tab('KANBAN').props('icon=view_kanban')

        with ui.tab_panels(tabs, value=tab_list).classes('w-full'):
            # --- Tab 1: AG-Grid ---
            with ui.tab_panel(tab_list):
                grid = ui.aggrid({
                    'columnDefs': [
                        {'headerName': 'Titel', 'field': 'titel', 'flex': 2,
                         'cellStyle': {'fontWeight': '700'}, 'tooltipField': 'beschreibung'},
                        {'headerName': 'Typ', 'field': 'task_type', 'width': 150},
                        {'headerName': 'Priorität', 'field': 'priority', 'width': 110,
                         'cellClassRules': {
                             'text-red-700 font-bold': "x === 'Kritisch'",
                             'text-orange-600': "x === 'Hoch'",
                         }},
                        {'headerName': 'Status', 'field': 'status', 'width': 150,
                         'cellClassRules': {
                             'text-red-700': "x === 'Offen'",
                             'text-orange-600': "x === 'In Bearbeitung'",
                             'text-blue-600': "x === 'Review ausstehend'",
                             'text-green-700 font-bold': "x === 'Erledigt'",
                             'text-gray-500': "x === 'Blockiert'",
                         }},
                        {'headerName': 'Zuständig', 'field': 'assignee', 'width': 140},
                        {'headerName': 'Scope', 'field': 'scope', 'width': 170},
                        {'headerName': 'Fällig', 'field': 'due_date', 'width': 110, 'sort': 'asc'},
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

            # --- Tab 2: Kanban ---
            with ui.tab_panel(tab_kanban):
                _build_kanban(rows)

    # --- CRUD Dialog ---
    async def open_task_dialog(task_id: int | None):
        existing = None
        if task_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(Task).where(Task.id == task_id, Task.tenant_id == tid)
                )).scalar_one_or_none()

        user_opts = {0: '– Nicht zugewiesen –'} | {u.id: u.display_name for u in users}
        scope_opts = {'': '– Kein Scope –', 'tenant': 'Mandant (verbundweit)'}
        for s in sites:
            scope_opts[f'site:{s.id}'] = f'Standort: {s.name}'
        for si in service_instances:
            scope_opts[f'service_instance:{si.id}'] = f'Service: {si.code}'

        current_scope = ''
        if existing and existing.scope_type:
            if existing.scope_type == 'tenant':
                current_scope = 'tenant'
            else:
                current_scope = f'{existing.scope_type}:{existing.scope_ref_id}'

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Aufgabe bearbeiten' if existing else 'Neue Aufgabe').classes('app-page-title mb-2')

            titel_input = ui.input('Titel', value=existing.titel if existing else '').classes('w-full').props('outlined')

            with ui.row().classes('w-full gap-4'):
                type_select = ui.select(
                    TASK_TYPES, label='Typ',
                    value=existing.task_type if existing and existing.task_type else 'other',
                ).classes('flex-1').props('outlined')
                prio_select = ui.select(
                    TASK_PRIORITIES, label='Priorität',
                    value=existing.priority if existing else 'medium',
                ).classes('flex-1').props('outlined')
                status_select = ui.select(
                    TASK_STATUSES, label='Status',
                    value=existing.status if existing else 'open',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                assignee_select = ui.select(
                    user_opts, label='Zuständig',
                    value=existing.assignee_user_id if existing and existing.assignee_user_id else 0,
                ).classes('flex-1').props('outlined')
                scope_select = ui.select(
                    scope_opts, label='Scope',
                    value=current_scope,
                ).classes('flex-1').props('outlined')
                due_input = ui.input(
                    'Fällig (YYYY-MM-DD)',
                    value=existing.due_date.isoformat() if existing and existing.due_date else '',
                ).classes('flex-1').props('outlined')

            beschr_input = ui.textarea(
                'Beschreibung', value=existing.beschreibung if existing else '',
            ).classes('w-full').props('outlined rows=3')

            if existing and existing.status == 'blocked':
                blocked_input = ui.textarea(
                    'Blockierungsgrund', value=existing.blocked_reason or '',
                ).classes('w-full').props('outlined rows=2')
            else:
                blocked_input = None

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_task(
                    dlg, task_id, titel_input, type_select, prio_select,
                    status_select, assignee_select, scope_select, due_input,
                    beschr_input, blocked_input,
                )).props('color=primary')

        dlg.open()

    async def save_task(dlg, task_id, titel_input, type_select, prio_select,
                        status_select, assignee_select, scope_select, due_input,
                        beschr_input, blocked_input):
        from datetime import date as date_type

        titel = titel_input.value.strip()
        if not titel:
            ui.notify('Titel ist erforderlich', type='warning')
            return

        scope_val = scope_select.value
        scope_type = None
        scope_ref_id = None
        if scope_val == 'tenant':
            scope_type = 'tenant'
            scope_ref_id = tid
        elif scope_val and ':' in scope_val:
            parts = scope_val.split(':')
            scope_type = parts[0]
            scope_ref_id = int(parts[1])

        async with async_session() as s:
            if task_id:
                task = (await s.execute(
                    select(Task).where(Task.id == task_id, Task.tenant_id == tid)
                )).scalar_one_or_none()
                if not task:
                    ui.notify('Aufgabe nicht gefunden', type='warning')
                    return
            else:
                task = Task(tenant_id=tid, created_by=current_user_id())
                s.add(task)

            task.titel = titel
            task.task_type = type_select.value
            task.priority = prio_select.value
            task.status = status_select.value
            task.assignee_user_id = assignee_select.value if assignee_select.value else None
            task.scope_type = scope_type
            task.scope_ref_id = scope_ref_id
            task.beschreibung = beschr_input.value.strip() or None
            task.blocked_reason = blocked_input.value.strip() if blocked_input else None
            task.updated_by = current_user_id()
            try:
                task.due_date = date_type.fromisoformat(due_input.value) if due_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum', type='warning')
                return
            if task.status == 'done' and not task.completed_at:
                from datetime import datetime
                task.completed_at = datetime.now()
            await s.commit()

        dlg.close()
        ui.notify('Aufgabe gespeichert', type='positive')
        ui.navigate.to('/tasks')

    async def on_cell_clicked(event):
        row = event.args['data']
        await open_task_dialog(row['id'])

    grid.on('cellDoubleClicked', on_cell_clicked)


def _build_kanban(rows):
    """Build a simple Kanban board with 4 columns."""
    columns = [
        ('open', 'Offen', 'red'),
        ('in_work', 'In Bearbeitung', 'orange'),
        ('ready_for_review', 'Review', 'blue'),
        ('done', 'Erledigt', 'green'),
    ]
    with ui.row().classes('w-full gap-4'):
        for col_key, col_label, col_color in columns:
            col_tasks = [r for r in rows if r['status_raw'] == col_key]
            with ui.column().classes('flex-1 min-w-[200px]'):
                with ui.row().classes('items-center gap-2 mb-2'):
                    ui.badge(col_label, color=col_color)
                    ui.badge(str(len(col_tasks)), color='grey').props('outline')
                with ui.column().classes('gap-2 w-full'):
                    if not col_tasks:
                        ui.label('Keine Aufgaben').classes('text-gray-400 text-sm p-2')
                    for t in col_tasks:
                        prio_color = TASK_PRIORITY_COLORS.get(t['priority_raw'], 'grey')
                        with ui.card().classes('w-full p-3').style('border-left: 4px solid var(--q-' + prio_color + ')'):
                            ui.label(t['titel']).classes('text-sm font-bold')
                            with ui.row().classes('gap-2 mt-1'):
                                ui.badge(t['priority'], color=prio_color).props('outline dense')
                                if t['scope'] != '–':
                                    ui.badge(t['scope'], color='grey').props('outline dense')
                            with ui.row().classes('gap-2 mt-1'):
                                ui.label(t['assignee']).classes('text-xs text-gray-500')
                                if t['due_date']:
                                    ui.label(f'Fällig: {t["due_date"]}').classes('text-xs text-gray-500')

    # Blocked tasks
    blocked = [r for r in rows if r['status_raw'] == 'blocked']
    if blocked:
        ui.separator().classes('my-4')
        with ui.row().classes('items-center gap-2 mb-2'):
            ui.badge('Blockiert', color='grey')
            ui.badge(str(len(blocked)), color='grey').props('outline')
        with ui.row().classes('gap-4 flex-wrap'):
            for t in blocked:
                with ui.card().classes('p-3 w-[300px]').style('border-left: 4px solid grey'):
                    ui.label(t['titel']).classes('text-sm font-bold')
                    ui.label(t['assignee']).classes('text-xs text-gray-500')
