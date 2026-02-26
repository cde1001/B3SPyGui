from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse
import nicegui

UNRESTRICTED_ROUTES = {'/login'}


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        # Always allow NiceGUI internal routes
        if request.url.path.startswith('/_nicegui'):
            return await call_next(request)
        # Allow static files
        if request.url.path.startswith('/static'):
            return await call_next(request)
        # Allow unrestricted pages
        if request.url.path in UNRESTRICTED_ROUTES:
            return await call_next(request)
        # Check authentication
        if not nicegui.app.storage.user.get('authenticated', False):
            nicegui.app.storage.user['redirect_to'] = request.url.path
            return RedirectResponse('/login')
        return await call_next(request)
