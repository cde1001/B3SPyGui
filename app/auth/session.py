import nicegui


def current_user_id() -> int | None:
    return nicegui.app.storage.user.get('user_id')


def current_tenant_id() -> int | None:
    return nicegui.app.storage.user.get('tenant_id')


def current_display_name() -> str:
    return nicegui.app.storage.user.get('display_name', '')


def current_roles() -> list[str]:
    return nicegui.app.storage.user.get('roles', [])


def has_role(role: str) -> bool:
    roles = current_roles()
    return role in roles or 'admin' in roles


def has_any_role(*roles: str) -> bool:
    user_roles = current_roles()
    if 'admin' in user_roles:
        return True
    return any(r in user_roles for r in roles)


def is_authenticated() -> bool:
    return nicegui.app.storage.user.get('authenticated', False)


async def login_user(user_id: int, tenant_id: int, display_name: str, email: str,
                     roles: list[str], tenant_name: str = '', scopes: list[dict] | None = None):
    nicegui.app.storage.user['authenticated'] = True
    nicegui.app.storage.user['user_id'] = user_id
    nicegui.app.storage.user['tenant_id'] = tenant_id
    nicegui.app.storage.user['display_name'] = display_name
    nicegui.app.storage.user['email'] = email
    nicegui.app.storage.user['roles'] = roles
    nicegui.app.storage.user['tenant_name'] = tenant_name
    nicegui.app.storage.user['scopes'] = scopes or []


def current_scopes() -> list[dict]:
    """Return list of scope dicts: [{'role': ..., 'scope_type': ..., 'scope_ref_id': ...}, ...]"""
    return nicegui.app.storage.user.get('scopes', [])


def has_scope_access(scope_type: str, scope_ref_id: int) -> bool:
    """Check if user has any scoped role for the given entity (or is admin)."""
    if 'admin' in current_roles():
        return True
    for s in current_scopes():
        if s.get('scope_type') == 'tenant':
            return True
        if s.get('scope_type') == scope_type and s.get('scope_ref_id') == scope_ref_id:
            return True
    return False


def logout_user():
    nicegui.app.storage.user.clear()
