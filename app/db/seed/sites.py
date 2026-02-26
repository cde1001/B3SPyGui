"""Seed default Site hierarchy for the demo tenant."""

from sqlalchemy import select
from app.db.models.scope import Site
from app.db.models.tenant import Tenant


async def seed(session):
    """Create a demo site hierarchy if none exist."""
    result = await session.execute(select(Site).limit(1))
    if result.scalar_one_or_none() is not None:
        return

    # Get the demo tenant
    tenant = (await session.execute(select(Tenant).limit(1))).scalar_one_or_none()
    if not tenant:
        return

    tid = tenant.id

    holding = Site(
        tenant_id=tid,
        code="HOLDING",
        name="Demo-Verbund",
        site_type="holding",
        is_b3s_scope=True,
        description="Übergeordneter Krankenhausverbund (Demo)",
    )
    session.add(holding)
    await session.flush()

    klinik_a = Site(
        tenant_id=tid,
        code="KLINIK-A",
        name="Klinik Hauptstandort",
        site_type="klinik",
        parent_site_id=holding.id,
        is_b3s_scope=True,
        description="Zentralklinik mit allen Fachabteilungen",
    )
    session.add(klinik_a)
    await session.flush()

    # Funktionsbereiche
    for code, name in [
        ("LABOR", "Labor"),
        ("RADIOLOGIE", "Radiologie"),
        ("PFLEGE-A", "Pflege"),
        ("OP", "OP-Bereich"),
        ("NOTAUFNAHME", "Notaufnahme"),
    ]:
        session.add(Site(
            tenant_id=tid,
            code=code,
            name=name,
            site_type="funktionsbereich",
            parent_site_id=klinik_a.id,
            is_b3s_scope=True,
        ))
