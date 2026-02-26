from sqlalchemy import select
from app.db.models.tenant import Tenant
from app.db.seed import (
    default_data, schutzziele, gefaehrdungen, anforderungen,
    kdl_prozesse, b3s_kapitel, service_types, sites, demo_verbund,
)


async def run_seed(session):
    """Run all seed functions if the database is empty."""
    # Check if already seeded (look for any tenant)
    result = await session.execute(select(Tenant).limit(1))
    if result.scalar_one_or_none() is not None:
        # Tenant exists, but run incremental seeds for new tables
        await service_types.seed(session)
        await sites.seed(session)
        await demo_verbund.seed(session)
        await session.commit()
        return False

    # Order matters: default_data first (creates tenant, roles, admin user)
    await default_data.seed(session)
    await schutzziele.seed(session)
    await gefaehrdungen.seed(session)
    await anforderungen.seed(session)
    await kdl_prozesse.seed(session)
    await b3s_kapitel.seed(session)
    await service_types.seed(session)
    await sites.seed(session)
    await demo_verbund.seed(session)

    await session.commit()
    return True
