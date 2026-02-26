import nicegui
from nicegui import ui
import config
from app.auth.middleware import AuthMiddleware
from app.db.engine import init_db, async_session
from app.db.seed.seed_runner import run_seed

# Import all pages so they register their routes
import app.pages.login  # noqa: F401
import app.pages.dashboard  # noqa: F401
import app.pages.gefaehrdungen  # noqa: F401
import app.pages.anforderungen  # noqa: F401
import app.pages.risikomanagement  # noqa: F401
import app.pages.assets  # noqa: F401
import app.pages.kdl_prozesse  # noqa: F401
import app.pages.nachweise  # noqa: F401
import app.pages.audit  # noqa: F401
import app.pages.reporting  # noqa: F401
import app.pages.admin.users  # noqa: F401
import app.pages.sites  # noqa: F401
import app.pages.services  # noqa: F401
import app.pages.controls  # noqa: F401
import app.pages.tasks  # noqa: F401
import app.pages.findings  # noqa: F401
import app.pages.vendors  # noqa: F401
import app.pages.audit_readiness  # noqa: F401


async def startup():
    """Initialize database and seed reference data."""
    await init_db()
    async with async_session() as session:
        seeded = await run_seed(session)
        if seeded:
            print("Database seeded with reference data.")
        else:
            print("Database already contains data, skipping seed.")


nicegui.app.on_startup(startup)
nicegui.app.add_middleware(AuthMiddleware)

ui.run(
    title='B3S ISMS Tool',
    port=8080,
    storage_secret=config.STORAGE_SECRET,
    favicon='🛡️',
    dark=False,
)
