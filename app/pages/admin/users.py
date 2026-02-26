from __future__ import annotations

from nicegui import ui
from sqlalchemy import select

from app.auth.session import current_tenant_id, current_user_id, has_any_role
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.user import Role, User, UserRole
from app.db.models.role_scope import RoleScope
from app.db.models.scope import Site, ServiceInstance
from app.utils.constants import SCOPE_TYPES


SCOPED_ROLES = {
    'service_owner': 'Service Owner',
    'site_admin': 'Standort-Admin',
    'auditor': 'Auditor',
    'viewer': 'Betrachter',
}


@ui.page("/admin/users")
async def admin_users_page():
    content = page_layout("Administration - Benutzer", current_path="/admin/users")

    if not has_any_role("admin"):
        with content:
            ui.label("Keine Berechtigung fuer diese Seite.").classes("text-red-700")
        return

    tenant_id = current_tenant_id()
    if not tenant_id:
        with content:
            ui.label("Kein Tenant aktiv. Bitte neu anmelden.").classes("text-red-700")
        return

    async with async_session() as session:
        user_result = await session.execute(
            select(User).where(User.tenant_id == tenant_id).order_by(User.display_name)
        )
        users = user_result.scalars().all()

        role_result = await session.execute(
            select(UserRole.user_id, Role.name)
            .join(Role, Role.id == UserRole.role_id)
            .join(User, User.id == UserRole.user_id)
            .where(User.tenant_id == tenant_id)
        )
        role_rows = role_result.all()

        # RoleScopes
        rs_result = await session.execute(
            select(RoleScope).where(RoleScope.tenant_id == tenant_id)
        )
        role_scopes = rs_result.scalars().all()

        # Sites and ServiceInstances for scope selectors
        sites = (await session.execute(
            select(Site).where(Site.tenant_id == tenant_id)
        )).scalars().all()
        service_instances = (await session.execute(
            select(ServiceInstance).where(ServiceInstance.tenant_id == tenant_id)
        )).scalars().all()

    role_map: dict[int, list[str]] = {}
    for user_id, role_name in role_rows:
        role_map.setdefault(user_id, []).append(role_name)

    # RoleScope by user
    rs_by_user: dict[int, list[RoleScope]] = {}
    for rs in role_scopes:
        rs_by_user.setdefault(rs.user_id, []).append(rs)

    site_map = {s.id: s.name for s in sites}
    si_map = {si.id: si.code for si in service_instances}

    def scope_label(scope_type, scope_ref_id):
        if scope_type == 'tenant':
            return 'Mandant'
        if scope_type == 'site':
            return site_map.get(scope_ref_id, f'Site #{scope_ref_id}')
        if scope_type == 'service_instance':
            return si_map.get(scope_ref_id, f'SI #{scope_ref_id}')
        return f'{scope_type} #{scope_ref_id}'

    rows = []
    for user in users:
        roles = sorted(role_map.get(user.id, []))
        scopes = rs_by_user.get(user.id, [])
        scope_str = ", ".join(
            f"{SCOPED_ROLES.get(rs.role_name, rs.role_name)}@{scope_label(rs.scope_type, rs.scope_ref_id)}"
            for rs in scopes
        ) if scopes else "–"
        rows.append(
            {
                "id": user.id,
                "display_name": user.display_name,
                "email": user.email,
                "roles": ", ".join(roles) if roles else "-",
                "scopes": scope_str,
                "is_active": "Ja" if user.is_active else "Nein",
                "last_login": user.last_login.strftime("%d.%m.%Y %H:%M") if user.last_login else "-",
            }
        )

    with content:
        with ui.row().classes("w-full items-center mb-1"):
            ui.badge(f"Benutzer: {len(rows)}", color="primary").classes("px-3 py-1")
            ui.badge(
                f"Aktiv: {sum(1 for r in rows if r['is_active'] == 'Ja')}",
                color="green",
            ).classes("px-3 py-1")
            ui.badge(
                f"Scope-Zuweisungen: {len(role_scopes)}",
                color="blue",
            ).classes("px-3 py-1")
            ui.space()

        grid = ui.aggrid(
            {
                "columnDefs": [
                    {"headerName": "Name", "field": "display_name", "flex": 1, "sort": "asc",
                     "cellStyle": {"fontWeight": "700"}},
                    {"headerName": "E-Mail", "field": "email", "flex": 1},
                    {"headerName": "Rollen", "field": "roles", "width": 200},
                    {"headerName": "Scope-Rollen", "field": "scopes", "flex": 1},
                    {"headerName": "Aktiv", "field": "is_active", "width": 80},
                    {"headerName": "Letzter Login", "field": "last_login", "width": 150},
                ],
                "defaultColDef": {
                    "sortable": True,
                    "filter": True,
                    "resizable": True,
                    "floatingFilter": True,
                },
                "rowData": rows,
                "pagination": True,
                "paginationPageSize": 20,
                "rowSelection": "single",
                "animateRows": True,
            },
            auto_size_columns=False,
        ).classes("w-full").style("height: 800px")

    # --- Scope Role Dialog ---
    async def open_scope_dialog(user_id: int):
        user = next((u for u in users if u.id == user_id), None)
        if not user:
            return

        user_scopes = rs_by_user.get(user_id, [])

        # Build scope options
        scope_opts = {'tenant:0': 'Mandant (verbundweit)'}
        for s in sites:
            scope_opts[f'site:{s.id}'] = f'Standort: {s.name}'
        for si in service_instances:
            scope_opts[f'service_instance:{si.id}'] = f'Service: {si.code}'

        with ui.dialog() as dlg, ui.card().classes('w-full').style('max-width: 1082px; min-height: 500px'):
            ui.label(f'Scope-Rollen: {user.display_name}').classes('app-page-title mb-2')

            # Existing scopes
            if user_scopes:
                ui.label('Aktuelle Scope-Rollen').classes('font-bold text-sm mb-1')
                for rs in user_scopes:
                    with ui.row().classes('w-full items-center gap-2 py-1'):
                        ui.badge(SCOPED_ROLES.get(rs.role_name, rs.role_name), color='blue').props('dense')
                        ui.label(f'{SCOPE_TYPES.get(rs.scope_type, rs.scope_type)}: {scope_label(rs.scope_type, rs.scope_ref_id)}').classes('text-sm flex-1')
                        ui.button(icon='delete', on_click=lambda rid=rs.id: delete_scope(dlg, rid)).props('flat color=negative dense')
                ui.separator().classes('my-2')

            # Add new scope role
            ui.label('Neue Scope-Rolle hinzufügen').classes('font-bold text-sm mb-1')
            with ui.row().classes('w-full gap-4'):
                role_select = ui.select(
                    SCOPED_ROLES, label='Rolle',
                    value='service_owner',
                ).classes('flex-1').props('outlined')
                scope_select = ui.select(
                    scope_opts, label='Scope',
                    value='tenant:0',
                ).classes('flex-1').props('outlined')

            with ui.row().classes('w-full justify-end gap-2 mt-3'):
                ui.button('Schließen', on_click=dlg.close).props('flat color=dark')
                ui.button('Hinzufügen', icon='add', on_click=lambda: add_scope(
                    dlg, user_id, role_select, scope_select,
                )).props('color=primary')

        dlg.open()

    async def add_scope(dlg, user_id, role_select, scope_select):
        scope_val = scope_select.value
        role_name = role_select.value

        scope_type = 'tenant'
        scope_ref_id = 0
        if scope_val and ':' in scope_val:
            parts = scope_val.split(':')
            scope_type = parts[0]
            scope_ref_id = int(parts[1])

        async with async_session() as s:
            # Check duplicate
            existing = (await s.execute(
                select(RoleScope).where(
                    RoleScope.tenant_id == tenant_id,
                    RoleScope.user_id == user_id,
                    RoleScope.role_name == role_name,
                    RoleScope.scope_type == scope_type,
                    RoleScope.scope_ref_id == scope_ref_id,
                )
            )).scalar_one_or_none()
            if existing:
                ui.notify('Diese Scope-Rolle existiert bereits', type='warning')
                return

            s.add(RoleScope(
                tenant_id=tenant_id,
                user_id=user_id,
                role_name=role_name,
                scope_type=scope_type,
                scope_ref_id=scope_ref_id,
            ))
            await s.commit()

        dlg.close()
        ui.notify('Scope-Rolle hinzugefügt', type='positive')
        ui.navigate.to('/admin/users')

    async def delete_scope(dlg, scope_id):
        async with async_session() as s:
            rs = (await s.execute(
                select(RoleScope).where(RoleScope.id == scope_id, RoleScope.tenant_id == tenant_id)
            )).scalar_one_or_none()
            if rs:
                await s.delete(rs)
                await s.commit()
            else:
                ui.notify('Scope-Rolle nicht gefunden', type='warning')
                dlg.close()
                return
        dlg.close()
        ui.notify('Scope-Rolle entfernt', type='positive')
        ui.navigate.to('/admin/users')

    async def on_cell_clicked(event):
        row = event.args['data']
        await open_scope_dialog(row['id'])

    grid.on('cellDoubleClicked', on_cell_clicked)
