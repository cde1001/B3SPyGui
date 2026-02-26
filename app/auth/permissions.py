from functools import wraps
from nicegui import ui
from app.auth.session import has_role, has_any_role, is_authenticated


def require_auth(func):
    """Decorator to require authentication on a page."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        if not is_authenticated():
            ui.navigate.to('/login')
            return
        return await func(*args, **kwargs)
    return wrapper


def require_role(*roles):
    """Decorator to require specific roles."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            if not has_any_role(*roles):
                ui.notify('Keine Berechtigung für diese Seite', type='negative')
                ui.navigate.to('/')
                return
            return await func(*args, **kwargs)
        return wrapper
    return decorator
