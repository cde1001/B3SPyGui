import bcrypt
from app.db.models.tenant import Tenant
from app.db.models.user import User, Role, UserRole

ROLES_DATA = [
    {'name': 'admin', 'display_name': 'Administrator', 'description': 'Vollzugriff auf alle Funktionen'},
    {'name': 'isb', 'display_name': 'ISB', 'description': 'Informationssicherheitsbeauftragter'},
    {'name': 'auditor', 'display_name': 'Auditor', 'description': 'Audit-Durchführung und -Bewertung'},
    {'name': 'fachabteilung', 'display_name': 'Fachabteilung', 'description': 'Fachbereichs-Mitarbeiter'},
    {'name': 'management', 'display_name': 'Management', 'description': 'Management-Ebene, Reporting-Zugriff'},
    {'name': 'readonly', 'display_name': 'Nur Lesen', 'description': 'Lesezugriff auf freigegebene Bereiche'},
]


async def seed(session):
    # Default tenant
    tenant = Tenant(
        name='Demo-Organisation',
        slug='demo',
        description='Standard-Mandant für die Demo-Umgebung',
    )
    session.add(tenant)
    await session.flush()

    # Roles
    role_map = {}
    for role_data in ROLES_DATA:
        role = Role(**role_data)
        session.add(role)
        role_map[role_data['name']] = role
    await session.flush()

    # Default admin user
    password_hash = bcrypt.hashpw('admin'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    admin_user = User(
        tenant_id=tenant.id,
        email='admin@b3s.local',
        password_hash=password_hash,
        display_name='Administrator',
        is_active=True,
    )
    session.add(admin_user)
    await session.flush()

    # Assign admin role
    session.add(UserRole(user_id=admin_user.id, role_id=role_map['admin'].id))
