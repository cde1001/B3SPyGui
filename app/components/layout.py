import nicegui
from nicegui import ui
from app.auth.session import current_display_name, logout_user, has_any_role
from app.components.theme import apply_diakonissenhaus_theme

NAV_ITEMS = [
    {'label': 'Dashboard', 'icon': 'dashboard', 'path': '/', 'roles': None},
    {'divider': True},
    {'label': 'B3S Anforderungen', 'icon': 'menu_book', 'path': '/anforderungen', 'roles': None},
    {'label': 'Controls', 'icon': 'checklist', 'path': '/controls', 'roles': None},
    {'label': 'Gefährdungskatalog', 'icon': 'warning', 'path': '/gefaehrdungen', 'roles': None},
    {'label': 'Risikomanagement', 'icon': 'assessment', 'path': '/risiken', 'roles': None},
    {'divider': True},
    {'label': 'Standorte', 'icon': 'apartment', 'path': '/sites', 'roles': ['admin', 'isb']},
    {'label': 'Service-Map', 'icon': 'hub', 'path': '/services', 'roles': None},
    {'label': 'Assets', 'icon': 'devices', 'path': '/assets', 'roles': None},
    {'label': 'kDL-Prozesse', 'icon': 'account_tree', 'path': '/kdl-prozesse', 'roles': None},
    {'divider': True},
    {'label': 'Aufgaben', 'icon': 'task_alt', 'path': '/tasks', 'roles': None},
    {'label': 'Findings', 'icon': 'bug_report', 'path': '/findings', 'roles': None},
    {'label': 'Nachweise', 'icon': 'attach_file', 'path': '/nachweise', 'roles': None},
    {'label': 'Lieferanten', 'icon': 'business', 'path': '/vendors', 'roles': None},
    {'label': 'Audit', 'icon': 'fact_check', 'path': '/audit', 'roles': ['admin', 'isb', 'auditor']},
    {'label': 'Audit Readiness', 'icon': 'shield', 'path': '/audit-readiness', 'roles': ['admin', 'isb', 'auditor']},
    {'label': 'Reporting', 'icon': 'summarize', 'path': '/reporting', 'roles': ['admin', 'isb', 'auditor', 'management']},
    {'divider': True},
    {'label': 'Administration', 'icon': 'admin_panel_settings', 'path': '/admin/users', 'roles': ['admin']},
]


def page_layout(title: str, current_path: str | None = None) -> ui.column:
    """Creates the shared page layout with header, sidebar and title.

    Returns a ui.column container for the page content.
    Use with ``with page_layout(...) as content:`` or place content after calling.
    """
    apply_diakonissenhaus_theme()

    # Header
    with ui.header().classes('items-center h-16 px-4'):
        ui.button(icon='menu', on_click=lambda: sidebar.toggle()).props('flat color=dark dense')
        ui.label('B3S ISMS Tool').classes('app-title ml-2')
        ui.space()
        tenant_name = nicegui.app.storage.user.get('tenant_name', '')
        if tenant_name:
            ui.badge(tenant_name, color='secondary').classes('mr-4')
        ui.label(current_display_name()).classes('mr-2 text-sm')
        ui.button(icon='logout', on_click=do_logout).props('flat color=dark dense').tooltip('Abmelden')

    # Sidebar
    with ui.left_drawer(value=True, top_corner=True, bottom_corner=True).classes('app-main-nav w-64') as sidebar:
        ui.label('Navigation').classes('app-section-label px-4 pt-4 pb-2')
        for item in NAV_ITEMS:
            if 'divider' in item:
                ui.separator().classes('my-2')
                continue
            if item['roles'] and not has_any_role(*item['roles']):
                continue
            is_active = current_path == item['path'] if current_path else False
            btn = ui.button(
                item['label'],
                icon=item['icon'],
                on_click=lambda p=item['path']: ui.navigate.to(p),
            ).props('flat align=left no-caps color=dark').classes('w-full text-left')
            if is_active:
                btn.classes('nav-active')

    # Content area: title + container for page content
    with ui.column().classes('w-full max-w-[1600px] mx-auto px-6 pt-6 pb-6 gap-4') as content:
        ui.label(title).classes('app-page-title')

    return content


def do_logout():
    logout_user()
    ui.navigate.to('/login')
