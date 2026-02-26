from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import inspect, text
from app.db.base import Base
import config

engine = create_async_engine(config.DB_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Create all tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_apply_sqlite_schema_updates)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


def _apply_sqlite_schema_updates(sync_conn):
    """Idempotent schema updates for existing SQLite databases."""
    inspector = inspect(sync_conn)
    if "assets" not in inspector.get_table_names():
        return

    existing_columns = {col["name"] for col in inspector.get_columns("assets")}
    required_columns = {
        "asset_tag": "TEXT",
        "asset_type_id": "INTEGER",
        "status": "TEXT",
        "serial_number": "TEXT",
        "owner_org_unit_id": "INTEGER",
        "custodian_person_id": "INTEGER",
        "supplier_name": "TEXT",
        "purchase_date": "DATE",
        "warranty_end": "DATE",
        "location_id": "INTEGER",
    }

    for name, ddl in required_columns.items():
        if name not in existing_columns:
            sync_conn.execute(text(f"ALTER TABLE assets ADD COLUMN {name} {ddl}"))

    sync_conn.execute(text(
        """
        UPDATE assets
        SET
            asset_tag = COALESCE(asset_tag, 'AST-' || id),
            status = COALESCE(
                status,
                CASE
                    WHEN is_active = 1 THEN 'in_use'
                    ELSE 'retired'
                END
            )
        """
    ))

    # Evidence quality columns (Phase 3)
    if "evidence" in inspector.get_table_names():
        ev_cols = {col["name"] for col in inspector.get_columns("evidence")}
        ev_new = {
            "quality_status": "TEXT DEFAULT 'pending'",
            "quality_reviewer_id": "INTEGER",
            "quality_reviewed_at": "DATETIME",
            "quality_notes": "TEXT",
        }
        for name, ddl in ev_new.items():
            if name not in ev_cols:
                sync_conn.execute(text(f"ALTER TABLE evidence ADD COLUMN {name} {ddl}"))
