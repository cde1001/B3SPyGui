import bcrypt
import nicegui
from nicegui import ui
from sqlalchemy import select
from app.db.engine import async_session
from app.db.models.tenant import Tenant
from app.db.models.user import User, UserRole, Role
from app.db.models.role_scope import RoleScope
from app.auth.session import login_user
from app.components.theme import apply_diakonissenhaus_theme


@ui.page('/login')
async def login_page():
    apply_diakonissenhaus_theme()

    async def try_login():
        email = email_input.value
        password = password_input.value

        if not email or not password:
            ui.notify('Bitte E-Mail und Passwort eingeben', type='warning')
            return

        async with async_session() as session:
            result = await session.execute(
                select(User).where(User.email == email, User.is_active == True)
            )
            user = result.scalar_one_or_none()

            if user and bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
                # Get roles
                role_result = await session.execute(
                    select(Role.name)
                    .join(UserRole, UserRole.role_id == Role.id)
                    .where(UserRole.user_id == user.id)
                )
                roles = [r[0] for r in role_result.all()]

                # Get tenant name
                tenant_result = await session.execute(
                    select(Tenant.name).where(Tenant.id == user.tenant_id)
                )
                tenant_name = tenant_result.scalar_one_or_none() or ''

                # Get scoped roles
                scope_result = await session.execute(
                    select(RoleScope).where(
                        RoleScope.user_id == user.id,
                        RoleScope.tenant_id == user.tenant_id,
                    )
                )
                scopes = [
                    {'role': rs.role_name, 'scope_type': rs.scope_type, 'scope_ref_id': rs.scope_ref_id}
                    for rs in scope_result.scalars().all()
                ]

                await login_user(
                    user_id=user.id,
                    tenant_id=user.tenant_id,
                    display_name=user.display_name,
                    email=user.email,
                    roles=roles,
                    tenant_name=tenant_name,
                    scopes=scopes,
                )

                redirect = nicegui.app.storage.user.get('redirect_to', '/')
                ui.navigate.to(redirect)
            else:
                ui.notify('Ungültige Anmeldedaten', type='negative')

    with ui.column().classes('app-login-wrap w-full items-center justify-center'):
        with ui.card().classes('app-login-card'):
            ui.label('B3S ISMS Tool').classes('app-title text-center w-full mb-2')
            ui.label('Anmelden').classes('app-page-title text-center w-full mb-4')

            email_input = ui.input(
                label='E-Mail',
                placeholder='admin@example.com',
            ).classes('w-full').props('outlined')

            password_input = ui.input(
                label='Passwort',
                password=True,
                password_toggle_button=True,
            ).classes('w-full').props('outlined')
            password_input.on('keydown.enter', try_login)

            ui.button('Anmelden', on_click=try_login).classes('w-full mt-4').props('color=primary')
