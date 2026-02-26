"""Vendors & Remote Access management page."""

from nicegui import ui
from sqlalchemy import select

from app.components.layout import page_layout
from app.auth.session import current_tenant_id, current_user_id
from app.db.engine import async_session
from app.db.models.vendor import Vendor, RemoteAccessProfile
from app.db.models.user import User
from app.utils.constants import (
    VENDOR_TYPES, VENDOR_RISK_CLASSIFICATIONS, VENDOR_RISK_COLORS,
    REMOTE_ACCESS_TYPES, REMOTE_ACCESS_STATUSES, REMOTE_ACCESS_STATUS_COLORS,
)


@ui.page('/vendors')
async def vendors_page():
    content = page_layout('Lieferanten & Fernzugriff', current_path='/vendors')

    tid = current_tenant_id()
    if not tid:
        with content:
            ui.label('Kein Mandant ausgewählt.').classes('text-red-600')
        return

    async with async_session() as session:
        vendor_result = await session.execute(
            select(Vendor).where(Vendor.tenant_id == tid).order_by(Vendor.name)
        )
        vendors = vendor_result.scalars().all()

        rap_result = await session.execute(
            select(RemoteAccessProfile).where(RemoteAccessProfile.tenant_id == tid)
        )
        remote_profiles = rap_result.scalars().all()

        user_result = await session.execute(
            select(User).where(User.tenant_id == tid, User.is_active.is_(True))
        )
        users = user_result.scalars().all()

    vendor_map = {v.id: v for v in vendors}
    user_map = {u.id: u.display_name for u in users}

    # Vendor rows
    vendor_rows = []
    for v in vendors:
        rap_count = sum(1 for r in remote_profiles if r.vendor_id == v.id)
        vendor_rows.append({
            'id': v.id,
            'name': v.name,
            'vendor_type': VENDOR_TYPES.get(v.vendor_type, v.vendor_type),
            'vendor_type_raw': v.vendor_type,
            'contact_name': v.contact_name or '–',
            'contact_email': v.contact_email or '–',
            'contract_ref': v.contract_ref or '–',
            'contract_end': v.contract_end.isoformat() if v.contract_end else '',
            'has_remote_access': 'Ja' if v.has_remote_access else 'Nein',
            'avv': 'Ja' if v.data_processing_agreement else 'Nein',
            'risk': VENDOR_RISK_CLASSIFICATIONS.get(v.risk_classification, v.risk_classification or '–'),
            'risk_raw': v.risk_classification or '',
            'rap_count': rap_count,
            'notes': v.notes or '',
        })

    # Remote access rows
    rap_rows = []
    for r in remote_profiles:
        v = vendor_map.get(r.vendor_id)
        rap_rows.append({
            'id': r.id,
            'vendor_id': r.vendor_id,
            'vendor_name': v.name if v else f'Vendor #{r.vendor_id}',
            'access_type': REMOTE_ACCESS_TYPES.get(r.access_type, r.access_type),
            'access_type_raw': r.access_type,
            'target': r.target_description or '–',
            'mfa': 'Ja' if r.mfa_required else 'Nein',
            'logging': 'Ja' if r.logging_enabled else 'Nein',
            'approval': 'Ja' if r.approval_required else 'Nein',
            'recording': 'Ja' if r.session_recording else 'Nein',
            'hours': r.allowed_hours or '–',
            'next_review': r.next_review_date.isoformat() if r.next_review_date else '',
            'status': REMOTE_ACCESS_STATUSES.get(r.status, r.status),
            'status_raw': r.status,
            'notes': r.notes or '',
        })

    # Counts
    active_rap = sum(1 for r in rap_rows if r['status_raw'] == 'active')
    no_mfa = sum(1 for r in rap_rows if r['mfa'] == 'Nein' and r['status_raw'] == 'active')
    no_avv = sum(1 for v in vendors if not v.data_processing_agreement)

    with content:
        # Stats
        with ui.row().classes('w-full items-center gap-3 flex-wrap'):
            ui.badge(f'Lieferanten: {len(vendors)}', color='primary')
            ui.badge(f'Fernzugriffe aktiv: {active_rap}', color='blue')
            if no_mfa:
                ui.badge(f'Ohne MFA: {no_mfa}', color='red')
            if no_avv:
                ui.badge(f'Ohne AVV: {no_avv}', color='orange')
            ui.space()
            ui.button('+ Neuer Lieferant', on_click=lambda: open_vendor_dialog(None)).props('color=primary')

        with ui.tabs().classes('w-full') as tabs:
            tab_vendors = ui.tab('LIEFERANTEN').props('icon=business')
            tab_remote = ui.tab('FERNZUGRIFF').props('icon=vpn_key')

        with ui.tab_panels(tabs, value=tab_vendors).classes('w-full'):
            # --- Tab 1: Vendors AG-Grid ---
            with ui.tab_panel(tab_vendors):
                vendor_grid = ui.aggrid({
                    'columnDefs': [
                        {'headerName': 'Name', 'field': 'name', 'flex': 2,
                         'cellStyle': {'fontWeight': '700'}},
                        {'headerName': 'Typ', 'field': 'vendor_type', 'width': 140},
                        {'headerName': 'Risiko', 'field': 'risk', 'width': 110,
                         'cellClassRules': {
                             'text-red-700 font-bold': "x === 'Kritisch'",
                             'text-orange-600': "x === 'Hoch'",
                         }},
                        {'headerName': 'Kontakt', 'field': 'contact_name', 'width': 150},
                        {'headerName': 'Vertrag', 'field': 'contract_ref', 'width': 140},
                        {'headerName': 'Vertrag bis', 'field': 'contract_end', 'width': 120},
                        {'headerName': 'AVV', 'field': 'avv', 'width': 80,
                         'cellClassRules': {
                             'text-green-700': "x === 'Ja'",
                             'text-red-700': "x === 'Nein'",
                         }},
                        {'headerName': 'Fernzugriff', 'field': 'has_remote_access', 'width': 110,
                         'cellClassRules': {
                             'text-orange-600': "x === 'Ja'",
                         }},
                        {'headerName': 'Zugänge', 'field': 'rap_count', 'width': 90},
                    ],
                    'defaultColDef': {
                        'sortable': True, 'filter': True, 'resizable': True, 'floatingFilter': True,
                    },
                    'rowData': vendor_rows,
                    'pagination': True,
                    'paginationPageSize': 20,
                    'paginationPageSizeSelector': [20, 50, 100],
                    'animateRows': True,
                    'rowSelection': 'single',
                }, auto_size_columns=False).classes('w-full').style('height: 800px')

            # --- Tab 2: Remote Access AG-Grid ---
            with ui.tab_panel(tab_remote):
                with ui.row().classes('w-full items-center gap-3 mb-2'):
                    ui.space()
                    ui.button('+ Neuer Fernzugriff', on_click=lambda: open_rap_dialog(None)).props('color=primary')

                rap_grid = ui.aggrid({
                    'columnDefs': [
                        {'headerName': 'Lieferant', 'field': 'vendor_name', 'flex': 1,
                         'cellStyle': {'fontWeight': '700'}},
                        {'headerName': 'Zugriffsart', 'field': 'access_type', 'width': 130},
                        {'headerName': 'Ziel', 'field': 'target', 'flex': 1},
                        {'headerName': 'MFA', 'field': 'mfa', 'width': 70,
                         'cellClassRules': {
                             'text-green-700': "x === 'Ja'",
                             'text-red-700 font-bold': "x === 'Nein'",
                         }},
                        {'headerName': 'Logging', 'field': 'logging', 'width': 80,
                         'cellClassRules': {
                             'text-green-700': "x === 'Ja'",
                             'text-red-700': "x === 'Nein'",
                         }},
                        {'headerName': 'Recording', 'field': 'recording', 'width': 90,
                         'cellClassRules': {
                             'text-green-700': "x === 'Ja'",
                             'text-red-700': "x === 'Nein'",
                         }},
                        {'headerName': 'Genehmigung', 'field': 'approval', 'width': 110},
                        {'headerName': 'Zeitfenster', 'field': 'hours', 'width': 150},
                        {'headerName': 'Status', 'field': 'status', 'width': 110,
                         'cellClassRules': {
                             'text-green-700': "x === 'Aktiv'",
                             'text-orange-600': "x === 'Ausgesetzt'",
                             'text-red-700': "x === 'Widerrufen'",
                         }},
                        {'headerName': 'Nächstes Review', 'field': 'next_review', 'width': 140},
                    ],
                    'defaultColDef': {
                        'sortable': True, 'filter': True, 'resizable': True, 'floatingFilter': True,
                    },
                    'rowData': rap_rows,
                    'pagination': True,
                    'paginationPageSize': 20,
                    'animateRows': True,
                    'rowSelection': 'single',
                }, auto_size_columns=False).classes('w-full').style('height: 800px')

    # --- Vendor CRUD Dialog ---
    async def open_vendor_dialog(vendor_id: int | None):
        existing = None
        if vendor_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(Vendor).where(Vendor.id == vendor_id, Vendor.tenant_id == tid)
                )).scalar_one_or_none()

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Lieferant bearbeiten' if existing else 'Neuer Lieferant').classes('app-page-title mb-2')

            name_input = ui.input('Name', value=existing.name if existing else '').classes('w-full').props('outlined')

            with ui.row().classes('w-full gap-4'):
                type_select = ui.select(
                    VENDOR_TYPES, label='Typ',
                    value=existing.vendor_type if existing else 'dienstleister',
                ).classes('flex-1').props('outlined')
                risk_select = ui.select(
                    VENDOR_RISK_CLASSIFICATIONS, label='Risikoklassifizierung',
                    value=existing.risk_classification if existing and existing.risk_classification else 'medium',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                contact_name_input = ui.input(
                    'Kontaktperson', value=existing.contact_name if existing else ''
                ).classes('flex-1').props('outlined')
                contact_email_input = ui.input(
                    'Kontakt-E-Mail', value=existing.contact_email if existing else ''
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                contract_ref_input = ui.input(
                    'Vertragsreferenz', value=existing.contract_ref if existing else ''
                ).classes('flex-1').props('outlined')
                contract_start_input = ui.input(
                    'Vertragsbeginn (YYYY-MM-DD)',
                    value=existing.contract_start.isoformat() if existing and existing.contract_start else '',
                ).classes('flex-1').props('outlined')
                contract_end_input = ui.input(
                    'Vertragsende (YYYY-MM-DD)',
                    value=existing.contract_end.isoformat() if existing and existing.contract_end else '',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full gap-4'):
                remote_toggle = ui.switch(
                    'Hat Fernzugriff', value=existing.has_remote_access if existing else False
                )
                avv_toggle = ui.switch(
                    'AVV vorhanden', value=existing.data_processing_agreement if existing else False
                )

            notes_input = ui.textarea(
                'Notizen', value=existing.notes if existing else '',
            ).classes('w-full').props('outlined rows=2')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_vendor(
                    dlg, vendor_id, name_input, type_select, risk_select,
                    contact_name_input, contact_email_input,
                    contract_ref_input, contract_start_input, contract_end_input,
                    remote_toggle, avv_toggle, notes_input,
                )).props('color=primary')

        dlg.open()

    async def save_vendor(dlg, vendor_id, name_input, type_select, risk_select,
                          contact_name_input, contact_email_input,
                          contract_ref_input, contract_start_input, contract_end_input,
                          remote_toggle, avv_toggle, notes_input):
        from datetime import date as date_type

        name = name_input.value.strip()
        if not name:
            ui.notify('Name ist erforderlich', type='warning')
            return

        async with async_session() as s:
            if vendor_id:
                vendor = (await s.execute(
                    select(Vendor).where(Vendor.id == vendor_id, Vendor.tenant_id == tid)
                )).scalar_one_or_none()
                if not vendor:
                    ui.notify('Lieferant nicht gefunden', type='warning')
                    return
            else:
                vendor = Vendor(tenant_id=tid, created_by=current_user_id())
                s.add(vendor)

            vendor.name = name
            vendor.vendor_type = type_select.value
            vendor.risk_classification = risk_select.value
            vendor.contact_name = contact_name_input.value.strip() or None
            vendor.contact_email = contact_email_input.value.strip() or None
            vendor.contract_ref = contract_ref_input.value.strip() or None
            vendor.has_remote_access = remote_toggle.value
            vendor.data_processing_agreement = avv_toggle.value
            vendor.notes = notes_input.value.strip() or None
            vendor.updated_by = current_user_id()

            try:
                vendor.contract_start = date_type.fromisoformat(contract_start_input.value) if contract_start_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum (Vertragsbeginn)', type='warning')
                return
            try:
                vendor.contract_end = date_type.fromisoformat(contract_end_input.value) if contract_end_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum (Vertragsende)', type='warning')
                return

            await s.commit()

        dlg.close()
        ui.notify('Lieferant gespeichert', type='positive')
        ui.navigate.to('/vendors')

    # --- Remote Access Profile CRUD Dialog ---
    async def open_rap_dialog(rap_id: int | None):
        existing = None
        if rap_id:
            async with async_session() as s:
                existing = (await s.execute(
                    select(RemoteAccessProfile).where(
                        RemoteAccessProfile.id == rap_id, RemoteAccessProfile.tenant_id == tid
                    )
                )).scalar_one_or_none()

        vendor_opts = {v.id: v.name for v in vendors}

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 610px'):
            ui.label('Fernzugriff bearbeiten' if existing else 'Neuer Fernzugriff').classes('app-page-title mb-2')

            with ui.row().classes('w-full gap-4'):
                vendor_select = ui.select(
                    vendor_opts, label='Lieferant',
                    value=existing.vendor_id if existing else (vendors[0].id if vendors else None),
                ).classes('flex-1').props('outlined')
                type_select = ui.select(
                    REMOTE_ACCESS_TYPES, label='Zugriffsart',
                    value=existing.access_type if existing else 'vpn',
                ).classes('flex-1').props('outlined')
                status_select = ui.select(
                    REMOTE_ACCESS_STATUSES, label='Status',
                    value=existing.status if existing else 'active',
                ).classes('flex-1').props('outlined')

            target_input = ui.input(
                'Zielsystem / Beschreibung',
                value=existing.target_description if existing else '',
            ).classes('w-full').props('outlined')

            with ui.row().classes('w-full gap-4'):
                mfa_toggle = ui.switch('MFA erforderlich', value=existing.mfa_required if existing else False)
                logging_toggle = ui.switch('Logging aktiv', value=existing.logging_enabled if existing else False)
                approval_toggle = ui.switch('Genehmigung nötig', value=existing.approval_required if existing else False)
                recording_toggle = ui.switch('Session Recording', value=existing.session_recording if existing else False)

            with ui.row().classes('w-full gap-4'):
                hours_input = ui.input(
                    'Erlaubte Zeiten (z.B. Mo-Fr 08:00-18:00)',
                    value=existing.allowed_hours if existing else '',
                ).classes('flex-1').props('outlined')
                review_input = ui.input(
                    'Nächstes Review (YYYY-MM-DD)',
                    value=existing.next_review_date.isoformat() if existing and existing.next_review_date else '',
                ).classes('flex-1').props('outlined')

            notes_input = ui.textarea(
                'Notizen', value=existing.notes if existing else '',
            ).classes('w-full').props('outlined rows=2')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Abbrechen', on_click=dlg.close).props('flat color=dark')
                ui.button('Speichern', icon='save', on_click=lambda: save_rap(
                    dlg, rap_id, vendor_select, type_select, status_select,
                    target_input, mfa_toggle, logging_toggle, approval_toggle,
                    recording_toggle, hours_input, review_input, notes_input,
                )).props('color=primary')

        dlg.open()

    async def save_rap(dlg, rap_id, vendor_select, type_select, status_select,
                       target_input, mfa_toggle, logging_toggle, approval_toggle,
                       recording_toggle, hours_input, review_input, notes_input):
        from datetime import date as date_type

        if not vendor_select.value:
            ui.notify('Lieferant ist erforderlich', type='warning')
            return

        async with async_session() as s:
            if rap_id:
                rap = (await s.execute(
                    select(RemoteAccessProfile).where(RemoteAccessProfile.id == rap_id, RemoteAccessProfile.tenant_id == tid)
                )).scalar_one_or_none()
                if not rap:
                    ui.notify('Fernzugriff nicht gefunden', type='warning')
                    return
            else:
                rap = RemoteAccessProfile(tenant_id=tid, created_by=current_user_id())
                s.add(rap)

            rap.vendor_id = vendor_select.value
            rap.access_type = type_select.value
            rap.status = status_select.value
            rap.target_description = target_input.value.strip() or None
            rap.mfa_required = mfa_toggle.value
            rap.logging_enabled = logging_toggle.value
            rap.approval_required = approval_toggle.value
            rap.session_recording = recording_toggle.value
            rap.allowed_hours = hours_input.value.strip() or None
            rap.notes = notes_input.value.strip() or None
            rap.updated_by = current_user_id()

            try:
                rap.next_review_date = date_type.fromisoformat(review_input.value) if review_input.value.strip() else None
            except ValueError:
                ui.notify('Ungültiges Datum', type='warning')
                return

            await s.commit()

        dlg.close()
        ui.notify('Fernzugriff gespeichert', type='positive')
        ui.navigate.to('/vendors')

    # Grid click handlers
    async def on_vendor_click(event):
        row = event.args['data']
        await open_vendor_dialog(row['id'])

    async def on_rap_click(event):
        row = event.args['data']
        await open_rap_dialog(row['id'])

    vendor_grid.on('cellDoubleClicked', on_vendor_click)
    rap_grid.on('cellDoubleClicked', on_rap_click)
