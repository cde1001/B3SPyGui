"""Findings Register page -- generalized findings with remediation tracking."""

from nicegui import ui
from sqlalchemy import select

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id
from app.db.engine import async_session
from app.db.models.finding import Finding, Remediation
from app.db.models.task import Task
from app.db.models.scope import Site, ServiceInstance
from app.db.models.user import User
from app.utils.constants import (
    FINDING_SOURCES, FINDING_STATUSES, FINDING_STATUS_COLORS,
    FINDING_SEVERITY, FINDING_SEVERITY_COLORS,
    REMEDIATION_STATUSES, REMEDIATION_STATUS_COLORS,
    SCOPE_TYPES, TASK_PRIORITIES,
)


@ui.page('/findings')
async def findings_page():
    detail_drawer = ui.right_drawer(value=False).classes('detail-drawer w-[728px]')
    content = page_layout('Findings', current_path='/findings')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        f_result = await session.execute(
            select(Finding).where(Finding.tenant_id == tid).order_by(Finding.id.desc())
        )
        all_findings = f_result.scalars().all()

        rem_result = await session.execute(
            select(Remediation).where(Remediation.tenant_id == tid)
        )
        all_remediations = rem_result.scalars().all()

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
    rem_by_finding = {}
    for r in all_remediations:
        rem_by_finding.setdefault(r.finding_id, []).append(r)

    def service_label(si_id):
        si = si_map.get(si_id)
        return si.code if si else '–'

    def site_label(site_id):
        s = site_map.get(site_id)
        return s.name if s else '–'

    rows = []
    for f in all_findings:
        owner = user_map.get(f.owner_user_id)
        rows.append({
            'id': f.id,
            'finding_nr': f.finding_nr or f'#{f.id}',
            'titel': f.titel,
            'source': FINDING_SOURCES.get(f.source, f.source),
            'source_raw': f.source,
            'severity': FINDING_SEVERITY.get(f.severity, f.severity),
            'severity_raw': f.severity,
            'status': FINDING_STATUSES.get(f.status, f.status),
            'status_raw': f.status,
            'service': service_label(f.service_instance_id),
            'service_instance_id': f.service_instance_id,
            'site': site_label(f.site_id) if f.site_id else '–',
            'owner': owner.display_name if owner else '–',
            'owner_user_id': f.owner_user_id,
            'sla_due': f.sla_due_date.isoformat() if f.sla_due_date else '',
            'beschreibung': f.beschreibung or '',
            'rem_count': len(rem_by_finding.get(f.id, [])),
        })

    # Severity counts
    sev_counts = {}
    for r in rows:
        s = r['severity_raw']
        sev_counts[s] = sev_counts.get(s, 0) + 1

    with content:
        with ui.row().classes('w-full items-center gap-3 flex-wrap'):
            ui.badge(f'Gesamt: {len(rows)}', color='primary')
            for sev_key in ['kritisch', 'hoch', 'mittel', 'gering', 'hinweis']:
                count = sev_counts.get(sev_key, 0)
                if count:
                    ui.badge(f'{FINDING_SEVERITY[sev_key]}: {count}',
                             color=FINDING_SEVERITY_COLORS.get(sev_key, 'grey'))
            open_count = sum(1 for r in rows if r['status_raw'] == 'open')
            if open_count:
                ui.badge(f'Offen: {open_count}', color='red').props('outline')
            ui.space()
            ui.button('+ Neues Finding', on_click=lambda: open_finding_dialog(None)).props('color=primary')

        grid = ui.aggrid({
            'columnDefs': [
                {'headerName': 'Nr.', 'field': 'finding_nr', 'width': 90, 'pinned': 'left',
                 'cellStyle': {'fontWeight': '700'}},
                {'headerName': 'Titel', 'field': 'titel', 'flex': 2, 'tooltipField': 'beschreibung'},
                {'headerName': 'Quelle', 'field': 'source', 'width': 140},
                {'headerName': 'Schweregrad', 'field': 'severity', 'width': 120,
                 'cellClassRules': {
                     'text-red-700 font-bold': "x === 'Kritisch'",
                     'text-orange-600 font-bold': "x === 'Hoch'",
                     'text-yellow-600': "x === 'Mittel'",
                 }},
                {'headerName': 'Status', 'field': 'status', 'width': 150,
                 'cellClassRules': {
                     'text-red-700': "x === 'Offen'",
                     'text-orange-600': "x === 'Triagiert'",
                     'text-blue-600': "x === 'Maßnahme läuft'",
                     'text-teal-600': "x === 'Behoben (Prüfung)'",
                     'text-green-700 font-bold': "x === 'Geschlossen'",
                 }},
                {'headerName': 'Service', 'field': 'service', 'width': 150},
                {'headerName': 'Owner', 'field': 'owner', 'width': 140},
                {'headerName': 'SLA Fällig', 'field': 'sla_due', 'width': 110},
                {'headerName': 'Maßn.', 'field': 'rem_count', 'width': 80},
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

    # --- Detail Drawer ---
    async def show_detail(event):
        row = event.args['data']
        finding_id = row['id']

        async with async_session() as s:
            finding = (await s.execute(
                select(Finding).where(Finding.id == finding_id, Finding.tenant_id == tid)
            )).scalar_one_or_none()
            rems = (await s.execute(
                select(Remediation).where(Remediation.finding_id == finding_id, Remediation.tenant_id == tid)
            )).scalars().all()

        if not finding:
            return

        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes('p-4 gap-3'):
                ui.label(f'{finding.finding_nr or f"#{finding.id}"} – {finding.titel}').classes('detail-title')

                with ui.row().classes('gap-2'):
                    ui.badge(FINDING_SOURCES.get(finding.source, finding.source), color='grey')
                    ui.badge(FINDING_SEVERITY.get(finding.severity, finding.severity),
                             color=FINDING_SEVERITY_COLORS.get(finding.severity, 'grey'))
                    ui.badge(FINDING_STATUSES.get(finding.status, finding.status),
                             color=FINDING_STATUS_COLORS.get(finding.status, 'grey'))

                if finding.beschreibung:
                    ui.label('BESCHREIBUNG').classes('detail-label mt-2')
                    ui.label(finding.beschreibung).classes('detail-text')

                if finding.service_instance_id:
                    ui.label('SERVICE').classes('detail-label mt-2')
                    ui.label(service_label(finding.service_instance_id)).classes('detail-text')

                if finding.sla_due_date:
                    ui.label('SLA FÄLLIG').classes('detail-label mt-2')
                    ui.label(finding.sla_due_date.isoformat()).classes('detail-text')

                # Status update
                ui.separator()
                ui.label('STATUS ÄNDERN').classes('detail-label')
                status_select = ui.select(
                    FINDING_STATUSES, label='Status', value=finding.status,
                ).classes('w-full').props('outlined')

                async def save_status():
                    async with async_session() as s:
                        f = (await s.execute(
                            select(Finding).where(Finding.id == finding_id, Finding.tenant_id == tid)
                        )).scalar_one_or_none()
                        if not f:
                            ui.notify('Finding nicht gefunden', type='warning')
                            return
                        f.status = status_select.value
                        f.updated_by = current_user_id()
                        await s.commit()
                    ui.notify('Status aktualisiert', type='positive')
                    detail_drawer.set_value(False)
                    for r in rows:
                        if r['id'] == finding_id:
                            r['status'] = FINDING_STATUSES.get(status_select.value, status_select.value)
                            r['status_raw'] = status_select.value
                            break
                    grid.update()

                ui.button('Status speichern', icon='save', on_click=save_status).props('color=primary dense')

                # Remediations
                ui.separator()
                ui.label(f'MASSNAHMEN ({len(rems)})').classes('detail-label')
                if rems:
                    for r in rems:
                        with ui.card().classes('w-full p-3'):
                            ui.label(r.titel).classes('text-sm font-bold')
                            if r.beschreibung:
                                ui.label(r.beschreibung).classes('text-xs text-gray-500')
                            with ui.row().classes('gap-2 mt-1'):
                                ui.badge(REMEDIATION_STATUSES.get(r.status, r.status),
                                         color=REMEDIATION_STATUS_COLORS.get(r.status, 'grey'))
                                if r.due_date:
                                    ui.label(f'Fällig: {r.due_date.isoformat()}').classes('text-xs text-gray-500')
                else:
                    ui.label('Keine Maßnahmen vorhanden').classes('text-sm text-gray-400')

                with ui.row().classes('gap-2 mt-2'):
                    ui.button('Maßnahme anlegen', icon='add',
                              on_click=lambda: open_remediation_dialog(finding_id)).props('color=secondary dense')
                    ui.button('Task erstellen', icon='task_alt',
                              on_click=lambda: create_task_from_finding(finding)).props('color=primary dense outline')

                ui.button('Schließen', on_click=lambda: detail_drawer.set_value(False)).props('flat color=dark mt-3')

            detail_drawer.set_value(True)

    grid.on('cellDoubleClicked', show_detail)

    # --- Finding CRUD ---
    async def open_finding_dialog(finding_id: int | None):
        existing = None
        if finding_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(Finding).where(Finding.id == finding_id, Finding.tenant_id == tid)
                )).scalar_one_or_none()

        user_opts = {0: '– Kein Owner –'} | {u.id: u.display_name for u in users}
        si_opts = {0: '– Kein Service –'} | {si.id: si.code for si in service_instances}
        site_opts = {0: '– Kein Standort –'} | {s.id: s.name for s in sites}

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Finding bearbeiten' if existing else 'Neues Finding').classes('app-page-title mb-2')

            with ui.row().classes('w-full gap-4'):
                nr_input = ui.input('Finding-Nr.',
                                    value=existing.finding_nr if existing else '').classes('flex-1').props('outlined')
                titel_input = ui.input('Titel',
                                       value=existing.titel if existing else '').classes('flex-[3]').props('outlined')

            with ui.row().classes('w-full gap-4'):
                source_select = ui.select(
                    FINDING_SOURCES, label='Quelle',
                    value=existing.source if existing else 'manual',
                ).classes('flex-1').props('outlined')
                sev_select = ui.select(
                    FINDING_SEVERITY, label='Schweregrad',
                    value=existing.severity if existing else 'mittel',
                ).classes('flex-1').props('outlined')
                status_select = ui.select(
                    FINDING_STATUSES, label='Status',
                    value=existing.status if existing else 'open',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                si_select = ui.select(
                    si_opts, label='Service-Instanz',
                    value=existing.service_instance_id if existing and existing.service_instance_id else 0,
                ).classes('flex-1').props('outlined')
                site_select = ui.select(
                    site_opts, label='Standort',
                    value=existing.site_id if existing and existing.site_id else 0,
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                owner_select = ui.select(
                    user_opts, label='Owner',
                    value=existing.owner_user_id if existing and existing.owner_user_id else 0,
                ).classes('flex-1').props('outlined')
                sla_input = ui.input(
                    'SLA Fällig (YYYY-MM-DD)',
                    value=existing.sla_due_date.isoformat() if existing and existing.sla_due_date else '',
                ).classes('flex-1').props('outlined')

            beschr_input = ui.textarea(
                'Beschreibung', value=existing.beschreibung if existing else '',
            ).classes('w-full').props('outlined rows=3')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_finding(
                    dlg, finding_id, nr_input, titel_input, source_select, sev_select,
                    status_select, si_select, site_select, owner_select, sla_input, beschr_input,
                )).props('color=primary')

        dlg.open()

    async def save_finding(dlg, finding_id, nr_input, titel_input, source_select,
                           sev_select, status_select, si_select, site_select,
                           owner_select, sla_input, beschr_input):
        from datetime import date as date_type
        titel = titel_input.value.strip()
        if not titel:
            ui.notify('Titel ist erforderlich', type='warning')
            return

        async with async_session() as s:
            if finding_id:
                f = (await s.execute(
                    select(Finding).where(Finding.id == finding_id, Finding.tenant_id == tid)
                )).scalar_one_or_none()
                if not f:
                    ui.notify('Finding nicht gefunden', type='warning')
                    return
            else:
                f = Finding(tenant_id=tid, created_by=current_user_id())
                s.add(f)

            f.finding_nr = nr_input.value.strip() or None
            f.titel = titel
            f.source = source_select.value
            f.severity = sev_select.value
            f.status = status_select.value
            f.service_instance_id = si_select.value if si_select.value else None
            f.site_id = site_select.value if site_select.value else None
            f.owner_user_id = owner_select.value if owner_select.value else None
            f.beschreibung = beschr_input.value.strip() or None
            f.updated_by = current_user_id()
            try:
                f.sla_due_date = date_type.fromisoformat(sla_input.value) if sla_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum', type='warning')
                return
            await s.commit()

        dlg.close()
        ui.notify('Finding gespeichert', type='positive')
        ui.navigate.to('/findings')

    # --- Remediation Dialog ---
    async def open_remediation_dialog(finding_id: int):
        user_opts = {0: '– Kein Owner –'} | {u.id: u.display_name for u in users}

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 806px; min-height: 400px'):
            ui.label('Neue Maßnahme').classes('app-page-title mb-2')

            titel_input = ui.input('Titel').classes('w-full').props('outlined')
            beschr_input = ui.textarea('Beschreibung').classes('w-full').props('outlined rows=3')

            with ui.row().classes('w-full gap-4'):
                status_select = ui.select(
                    REMEDIATION_STATUSES, label='Status', value='planned',
                ).classes('flex-1').props('outlined')
                owner_select = ui.select(
                    user_opts, label='Owner', value=0,
                ).classes('flex-1').props('outlined')
                due_input = ui.input('Fällig (YYYY-MM-DD)').classes('flex-1').props('outlined')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_remediation(
                    dlg, finding_id, titel_input, beschr_input, status_select, owner_select, due_input,
                )).props('color=primary')

        dlg.open()

    async def save_remediation(dlg, finding_id, titel_input, beschr_input,
                               status_select, owner_select, due_input):
        from datetime import date as date_type
        titel = titel_input.value.strip()
        if not titel:
            ui.notify('Titel ist erforderlich', type='warning')
            return

        async with async_session() as s:
            parent = (await s.execute(
                select(Finding).where(Finding.id == finding_id, Finding.tenant_id == tid)
            )).scalar_one_or_none()
            if not parent:
                ui.notify('Finding nicht gefunden', type='warning')
                return
            rem = Remediation(
                tenant_id=tid,
                finding_id=finding_id,
                titel=titel,
                beschreibung=beschr_input.value.strip() or None,
                status=status_select.value,
                owner_user_id=owner_select.value if owner_select.value else None,
                created_by=current_user_id(),
            )
            try:
                rem.due_date = date_type.fromisoformat(due_input.value) if due_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum', type='warning')
                return
            s.add(rem)
            await s.commit()

        dlg.close()
        ui.notify('Maßnahme gespeichert', type='positive')
        ui.navigate.to('/findings')

    # --- Create Task from Finding ---
    async def create_task_from_finding(finding):
        async with async_session() as s:
            f_check = (await s.execute(
                select(Finding).where(Finding.id == finding.id, Finding.tenant_id == tid)
            )).scalar_one_or_none()
            if not f_check:
                ui.notify('Finding nicht gefunden', type='warning')
                return
            task = Task(
                tenant_id=tid,
                titel=f'Finding beheben: {finding.titel}',
                beschreibung=f'Automatisch erstellt aus Finding {finding.finding_nr or f"#{finding.id}"}.\n\n{finding.beschreibung or ""}',
                task_type='other',
                linked_type='finding',
                linked_ref_id=finding.id,
                priority='high' if finding.severity in ('kritisch', 'hoch') else 'medium',
                status='open',
                scope_type='service_instance' if finding.service_instance_id else None,
                scope_ref_id=finding.service_instance_id,
                assignee_user_id=finding.owner_user_id,
                due_date=finding.sla_due_date,
                created_by=current_user_id(),
            )
            s.add(task)
            await s.commit()
        ui.notify('Task erstellt', type='positive')
        ui.navigate.to('/tasks')
