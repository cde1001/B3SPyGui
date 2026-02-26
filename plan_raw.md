I now have a comprehensive understanding of the B3S GKV-PV V1.4 document structure, all its data entities, NiceGUI capabilities, and the requirements. Let me now produce the detailed implementation plan.

---

# Comprehensive Implementation Plan: B3S GKV-PV V1.4 ISMS Tool

## Overview

This plan designs a full ISMS management tool built with NiceGUI (Python 3.13) and SQLite (via SQLAlchemy) for the B3S GKV-PV V1.4 standard. The application supports multi-tenant operations, role-based access control, complete compliance tracking across all B3S entities, and audit preparation workflows.

---

## 1. Project Structure

The project follows a modular package layout that separates concerns cleanly and allows NiceGUI's page-based routing to discover pages from individual modules.

```
D:\B3SPyGui\
|-- main.py                          # Entry point: ui.run(), middleware registration
|-- config.py                        # Settings, DB path, secrets, environment config
|-- requirements.txt                 # Dependencies
|-- alembic.ini                      # Alembic config for DB migrations
|-- alembic/                         # Migration scripts
|   |-- env.py
|   |-- versions/
|
|-- app/
|   |-- __init__.py
|   |-- auth/
|   |   |-- __init__.py
|   |   |-- middleware.py            # AuthMiddleware (Starlette BaseHTTPMiddleware)
|   |   |-- session.py              # Session helpers, current_user(), require_role()
|   |   |-- permissions.py          # RBAC permission checks
|   |
|   |-- db/
|   |   |-- __init__.py
|   |   |-- engine.py               # SQLAlchemy engine, async session factory
|   |   |-- base.py                 # Base = declarative_base(), TenantMixin
|   |   |-- models/
|   |   |   |-- __init__.py         # Re-export all models
|   |   |   |-- tenant.py           # Tenant model
|   |   |   |-- user.py             # User, Role, UserRole, Permission models
|   |   |   |-- gefaehrdung.py      # Gefaehrdung (threats) model
|   |   |   |-- massnahme.py        # Massnahme (ISO 27001 Annex A controls)
|   |   |   |-- risiko.py           # Risk register, RiskAssessment, RiskTreatment
|   |   |   |-- asset.py            # Asset, AssetCategory, AssetKdlMapping
|   |   |   |-- kdl_prozess.py      # KDL critical processes
|   |   |   |-- sza.py              # SzA requirements (Protokollierung/Detektion/Reaktion)
|   |   |   |-- b3s_kapitel.py      # B3S chapter requirements (4.1-4.19)
|   |   |   |-- evidence.py         # Evidence (file + link), EvidenceLink
|   |   |   |-- audit.py            # Audit, AuditFinding, CorrectiveAction
|   |   |   |-- schutzziel.py       # Schutzziele mapping
|   |   |   |-- grundschutz.py      # IT-Grundschutz mapping table
|   |   |   |-- audit_trail.py      # AuditLog (change history)
|   |   |   |-- implementation.py   # ImplementationStatus for controls
|   |   |
|   |   |-- crud/                   # CRUD operations per entity
|   |   |   |-- __init__.py
|   |   |   |-- base_crud.py        # Generic CRUD with tenant filtering
|   |   |   |-- users.py
|   |   |   |-- gefaehrdungen.py
|   |   |   |-- massnahmen.py
|   |   |   |-- risiken.py
|   |   |   |-- assets.py
|   |   |   |-- sza.py
|   |   |   |-- evidence.py
|   |   |   |-- audits.py
|   |   |
|   |   |-- seed/
|   |       |-- __init__.py
|   |       |-- seed_runner.py      # Check if seed needed, run on first start
|   |       |-- gefaehrdungen.py    # 50 threats from B3S Kap 6.3
|   |       |-- massnahmen.py       # 93 ISO 27001 Annex A controls
|   |       |-- sza.py              # SzA-P, SzA-D, SzA-R requirements
|   |       |-- kdl_prozesse.py     # 13 kDL processes with availability
|   |       |-- b3s_kapitel.py      # Chapter 4.1-4.19 requirements
|   |       |-- grundschutz.py      # G 0.1-G 0.47 mapping
|   |       |-- schutzziele.py      # Verfuegbarkeit, Vertraulichkeit, Integritaet
|   |       |-- risk_matrix.py      # 4x4 risk matrix configuration
|   |
|   |-- pages/
|   |   |-- __init__.py             # Import all pages (auto-registers with NiceGUI)
|   |   |-- login.py                # /login
|   |   |-- dashboard.py            # / (main dashboard)
|   |   |-- gefaehrdungen.py        # /gefaehrdungen
|   |   |-- massnahmen.py           # /massnahmen
|   |   |-- risikomanagement.py     # /risiken
|   |   |-- assets.py               # /assets
|   |   |-- kdl_prozesse.py         # /kdl-prozesse
|   |   |-- sza.py                  # /sza
|   |   |-- b3s_anforderungen.py    # /b3s-anforderungen
|   |   |-- evidence.py             # /nachweise
|   |   |-- audit.py                # /audit
|   |   |-- reporting.py            # /reporting
|   |   |-- admin/
|   |       |-- __init__.py
|   |       |-- users.py            # /admin/users
|   |       |-- tenants.py          # /admin/tenants
|   |       |-- settings.py         # /admin/settings
|   |       |-- audit_log.py        # /admin/audit-log
|   |
|   |-- components/
|   |   |-- __init__.py
|   |   |-- layout.py               # Shared page layout (sidebar, header, footer)
|   |   |-- sidebar.py              # Navigation sidebar with role-based menu items
|   |   |-- header.py               # Top bar with user info, tenant selector, notifications
|   |   |-- ag_grid_helpers.py      # Reusable ag-grid configurations with sort/filter
|   |   |-- risk_heatmap.py         # 4x4 risk matrix EChart component
|   |   |-- traffic_light.py        # Ampel (traffic light) status badges
|   |   |-- evidence_widget.py      # File upload + link reference widget
|   |   |-- filter_panel.py         # Advanced filter/search panel component
|   |   |-- context_menu.py         # Reusable context menu builder
|   |   |-- status_badge.py         # Implementation status badges
|   |   |-- kpi_card.py             # Dashboard KPI card component
|   |   |-- dialogs.py              # Reusable confirmation/edit dialogs
|   |
|   |-- services/
|   |   |-- __init__.py
|   |   |-- export_service.py       # PDF generation (ReportLab/WeasyPrint), Excel export
|   |   |-- import_service.py       # B3S data import from structured files
|   |   |-- notification_service.py # In-app notifications for pending actions
|   |   |-- statistics_service.py   # KPI calculations, compliance percentages
|   |
|   |-- utils/
|       |-- __init__.py
|       |-- helpers.py              # Date formatting, German locale helpers
|       |-- constants.py            # Enums, status values, role names
|       |-- validators.py           # Input validation helpers
|
|-- uploads/                        # Uploaded evidence files (per tenant subdirectory)
|-- static/                         # Static assets (logo, custom CSS)
|-- tests/                          # Test suite
|   |-- conftest.py
|   |-- test_models.py
|   |-- test_crud.py
|   |-- test_pages.py
|
|-- docs/                           # Reference documents
|   |-- B3S_GKV-PV_V.1.4_final.pdf
|   |-- b3s_extracted.txt
```

**Key dependencies** (`requirements.txt`):
```
nicegui>=3.6.0
sqlalchemy>=2.0.36
alembic>=1.14.0
aiosqlite>=0.20.0
bcrypt>=4.2.0
python-jose[cryptography]>=3.3.0
reportlab>=4.2.0
openpyxl>=3.1.0
python-multipart>=0.0.9
```

**Configuration** (`config.py`):
```python
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "data" / "b3s_isms.db"
UPLOAD_DIR = BASE_DIR / "uploads"
SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
DB_URL = f"sqlite+aiosqlite:///{DB_PATH}"
STORAGE_SECRET = os.getenv("STORAGE_SECRET", "change-me-in-production")
```

---

## 2. Database Schema (SQLAlchemy ORM)

### 2.1 Base Mixins and Core Patterns

Every tenant-scoped table uses a `TenantMixin` that automatically adds `tenant_id` as a foreign key. An `AuditMixin` adds `created_at`, `updated_at`, `created_by`, `updated_by` to all tables.

```python
# app/db/base.py
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import DeclarativeBase, declared_attr

class Base(DeclarativeBase):
    pass

class TenantMixin:
    @declared_attr
    def tenant_id(cls):
        return Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

class AuditMixin:
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
```

### 2.2 Full Table Definitions

**Tenant**
```sql
tenants:
  id              INTEGER PK AUTOINCREMENT
  name            VARCHAR(200) NOT NULL        -- Organization name
  slug            VARCHAR(100) UNIQUE NOT NULL  -- URL-safe identifier
  description     TEXT
  is_active       BOOLEAN DEFAULT TRUE
  created_at      DATETIME
  updated_at      DATETIME
```

**User / RBAC**
```sql
users:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id) NOT NULL
  email           VARCHAR(255) UNIQUE NOT NULL
  password_hash   VARCHAR(255) NOT NULL
  display_name    VARCHAR(200) NOT NULL
  is_active       BOOLEAN DEFAULT TRUE
  last_login      DATETIME
  created_at      DATETIME
  updated_at      DATETIME

roles:
  id              INTEGER PK AUTOINCREMENT
  name            VARCHAR(50) UNIQUE NOT NULL   -- admin, isb, auditor, fachabteilung, management, readonly
  display_name    VARCHAR(100)                  -- German display name
  description     TEXT

permissions:
  id              INTEGER PK AUTOINCREMENT
  codename        VARCHAR(100) UNIQUE NOT NULL  -- e.g. "risk.create", "evidence.upload", "audit.view"
  description     TEXT

role_permissions:
  role_id         INTEGER FK(roles.id)
  permission_id   INTEGER FK(permissions.id)
  PRIMARY KEY (role_id, permission_id)

user_roles:
  user_id         INTEGER FK(users.id)
  role_id         INTEGER FK(roles.id)
  PRIMARY KEY (user_id, role_id)
```

**Schutzziele**
```sql
schutzziele:
  id              INTEGER PK AUTOINCREMENT
  code            VARCHAR(10) NOT NULL          -- "V", "I", "A" (Verfuegbarkeit, Integritaet, Vertraulichkeit)
  name            VARCHAR(100) NOT NULL
  description     TEXT
```

**Gefaehrdungen (Threats)** -- Reference table, seeded from B3S
```sql
gefaehrdungen:
  id              INTEGER PK AUTOINCREMENT
  kennung         VARCHAR(10) UNIQUE NOT NULL   -- E01, P02, V03, U01, O01, T01, etc.
  kategorie       VARCHAR(50) NOT NULL          -- Elementar, Physisch, Vorsaetzlich, Unbeabsichtigt, Organisatorisch, Technisch
  beschreibung    TEXT NOT NULL
  vertraulichkeit BOOLEAN DEFAULT FALSE
  integritaet     BOOLEAN DEFAULT FALSE
  verfuegbarkeit  BOOLEAN DEFAULT FALSE
  iso_controls    TEXT                          -- Comma-separated: "5.7, 5.29, 7.5, ..."
  -- reference data, not tenant-scoped
```

**Grundschutz Mapping**
```sql
grundschutz_mapping:
  id              INTEGER PK AUTOINCREMENT
  grundschutz_id  VARCHAR(10) NOT NULL          -- G 0.1 through G 0.47
  beschreibung    TEXT NOT NULL
  gefaehrdung_ids TEXT NOT NULL                 -- Comma-separated GKV/PV IDs: "E01, E02"
```

**Massnahmen (ISO 27001 Annex A Controls)** -- Reference table, seeded
```sql
massnahmen:
  id              INTEGER PK AUTOINCREMENT
  control_id      VARCHAR(10) UNIQUE NOT NULL   -- 5.1, 5.2, ..., 8.34
  name            VARCHAR(300) NOT NULL
  verfuegbarkeit  BOOLEAN DEFAULT FALSE
  integritaet     BOOLEAN DEFAULT FALSE
  vertraulichkeit BOOLEAN DEFAULT FALSE
  rra             BOOLEAN DEFAULT FALSE         -- Rechtlich-regulatorische Anforderung
  ga              BOOLEAN DEFAULT FALSE         -- Geschaeftsanforderung
  bp              BOOLEAN DEFAULT FALSE         -- Best Practice
  anwendbar_gkv   VARCHAR(50) DEFAULT 'Ja'      -- Ja / Betreiberspezifisch
```

**B3S Kapitel Anforderungen**
```sql
b3s_kapitel:
  id              INTEGER PK AUTOINCREMENT
  kapitel_nr      VARCHAR(10) NOT NULL          -- 4.1, 4.2, ..., 4.19
  titel           VARCHAR(300) NOT NULL
  beschreibung    TEXT
  gkv_hinweise    TEXT                          -- GKV/PV-specific notes

b3s_kapitel_massnahmen:                         -- Which controls belong to which chapter
  kapitel_id      INTEGER FK(b3s_kapitel.id)
  massnahme_id    INTEGER FK(massnahmen.id)
  PRIMARY KEY (kapitel_id, massnahme_id)
```

**Gefaehrdung-Massnahme Mapping**
```sql
gefaehrdung_massnahmen:
  gefaehrdung_id  INTEGER FK(gefaehrdungen.id)
  massnahme_id    INTEGER FK(massnahmen.id)
  PRIMARY KEY (gefaehrdung_id, massnahme_id)
```

**kDL Prozesse (Critical Processes)**
```sql
kdl_prozesse:
  id                    INTEGER PK AUTOINCREMENT
  name                  VARCHAR(200) NOT NULL
  beschreibung          TEXT
  verfuegbarkeitsanforderung  VARCHAR(20) NOT NULL  -- "sehr hoch", "hoch", "normal"
  begruendung           TEXT
```

**Implementation Status** -- Tenant-scoped: tracks how each org implements each control
```sql
implementation_status:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  massnahme_id    INTEGER FK(massnahmen.id)
  status          VARCHAR(30) NOT NULL DEFAULT 'nicht_begonnen'
                  -- nicht_begonnen, in_bearbeitung, teilweise_umgesetzt, umgesetzt, nicht_anwendbar
  verantwortlicher_id  INTEGER FK(users.id) NULL
  bemerkung       TEXT
  ziel_datum      DATE
  created_at      DATETIME
  updated_at      DATETIME
  created_by      INTEGER FK(users.id)
  updated_by      INTEGER FK(users.id)
  UNIQUE(tenant_id, massnahme_id)
```

**Risk Register**
```sql
risk_assessments:
  id                    INTEGER PK AUTOINCREMENT
  tenant_id             INTEGER FK(tenants.id)
  titel                 VARCHAR(300) NOT NULL
  beschreibung          TEXT
  gefaehrdung_id        INTEGER FK(gefaehrdungen.id) NULL
  asset_id              INTEGER FK(assets.id) NULL
  kdl_prozess_id        INTEGER FK(kdl_prozesse.id) NULL
  auswirkung            INTEGER NOT NULL CHECK(1..4)      -- 1=gering, 2=mittel, 3=hoch, 4=kritisch
  eintrittswahrscheinlichkeit INTEGER NOT NULL CHECK(1..4) -- 1-4
  relevanzklasse        VARCHAR(1) GENERATED              -- A/B/C/D computed from matrix
  risiko_behandlung     VARCHAR(50) DEFAULT 'offen'       -- offen, mindern, vermeiden, akzeptieren, transferieren
  behandlung_beschreibung TEXT
  status                VARCHAR(30) DEFAULT 'offen'       -- offen, in_behandlung, behandelt, akzeptiert
  risiko_eigentuemer_id INTEGER FK(users.id) NULL
  created_at            DATETIME
  updated_at            DATETIME
  created_by            INTEGER FK(users.id)
  updated_by            INTEGER FK(users.id)

risk_massnahmen:                                          -- Which controls treat this risk
  risk_id         INTEGER FK(risk_assessments.id)
  massnahme_id    INTEGER FK(massnahmen.id)
  PRIMARY KEY (risk_id, massnahme_id)
```

**Assets**
```sql
assets:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  name            VARCHAR(300) NOT NULL
  asset_type      VARCHAR(50) NOT NULL          -- application, server, network, database, service, process
  beschreibung    TEXT
  eigentuemer_id  INTEGER FK(users.id) NULL
  schutzbedarf_v  INTEGER DEFAULT 0             -- 0=nicht bewertet, 1=normal, 2=hoch, 3=sehr hoch
  schutzbedarf_i  INTEGER DEFAULT 0
  schutzbedarf_a  INTEGER DEFAULT 0
  standort        VARCHAR(200)
  is_active       BOOLEAN DEFAULT TRUE
  created_at      DATETIME
  updated_at      DATETIME

asset_kdl_mapping:
  asset_id        INTEGER FK(assets.id)
  kdl_prozess_id  INTEGER FK(kdl_prozesse.id)
  PRIMARY KEY (asset_id, kdl_prozess_id)
```

**SzA (Systeme zur Angriffserkennung)**
```sql
sza_anforderungen:                              -- Reference table, seeded
  id              INTEGER PK AUTOINCREMENT
  kennung         VARCHAR(20) UNIQUE NOT NULL    -- SzA-P-1a, SzA-D-2a.A1, SzA-R-1.A1, etc.
  kategorie       VARCHAR(20) NOT NULL           -- Protokollierung, Detektion, Reaktion
  phase           VARCHAR(20) NOT NULL           -- Planung, Umsetzung, (Reaktion has no phase sub)
  beschreibung    TEXT NOT NULL

sza_implementation:                             -- Tenant-scoped implementation tracking
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  sza_id          INTEGER FK(sza_anforderungen.id)
  status          VARCHAR(30) DEFAULT 'nicht_begonnen'
  verantwortlicher_id  INTEGER FK(users.id) NULL
  bemerkung       TEXT
  ziel_datum      DATE
  created_at      DATETIME
  updated_at      DATETIME
  UNIQUE(tenant_id, sza_id)
```

**Evidence / Nachweise**
```sql
evidence:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  titel           VARCHAR(300) NOT NULL
  beschreibung    TEXT
  evidence_type   VARCHAR(10) NOT NULL          -- 'file' or 'link'
  -- For file uploads:
  file_path       VARCHAR(500) NULL             -- Relative path in uploads/
  file_name       VARCHAR(300) NULL
  file_size       INTEGER NULL
  mime_type       VARCHAR(100) NULL
  -- For link references:
  url             VARCHAR(1000) NULL
  -- Metadata:
  gueltig_ab      DATE NULL
  gueltig_bis     DATE NULL
  created_at      DATETIME
  created_by      INTEGER FK(users.id)
  updated_at      DATETIME

evidence_massnahme:                             -- Evidence linked to controls
  evidence_id     INTEGER FK(evidence.id)
  massnahme_id    INTEGER FK(massnahmen.id)
  PRIMARY KEY (evidence_id, massnahme_id)

evidence_sza:                                   -- Evidence linked to SzA requirements
  evidence_id     INTEGER FK(evidence.id)
  sza_id          INTEGER FK(sza_anforderungen.id)
  PRIMARY KEY (evidence_id, sza_id)

evidence_risk:                                  -- Evidence linked to risk assessments
  evidence_id     INTEGER FK(evidence.id)
  risk_id         INTEGER FK(risk_assessments.id)
  PRIMARY KEY (evidence_id, risk_id)

evidence_audit_finding:                         -- Evidence linked to audit findings
  evidence_id     INTEGER FK(evidence.id)
  finding_id      INTEGER FK(audit_findings.id)
  PRIMARY KEY (evidence_id, finding_id)
```

**Audit Management**
```sql
audits:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  titel           VARCHAR(300) NOT NULL
  audit_type      VARCHAR(50) NOT NULL          -- intern, extern, bsi_8a, rezertifizierung
  geplant_datum   DATE
  durchfuehrungs_datum DATE NULL
  status          VARCHAR(30) DEFAULT 'geplant' -- geplant, in_durchfuehrung, abgeschlossen, nachbereitung
  auditor         VARCHAR(200)
  bemerkung       TEXT
  created_at      DATETIME
  updated_at      DATETIME

audit_findings:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  audit_id        INTEGER FK(audits.id)
  finding_nr      VARCHAR(20)
  schweregrad     VARCHAR(20) NOT NULL          -- kritisch, hoch, mittel, gering, hinweis
  titel           VARCHAR(300) NOT NULL
  beschreibung    TEXT
  betroffene_massnahme_id INTEGER FK(massnahmen.id) NULL
  betroffene_kapitel_id   INTEGER FK(b3s_kapitel.id) NULL
  status          VARCHAR(30) DEFAULT 'offen'   -- offen, in_bearbeitung, umgesetzt, verifiziert, abgelehnt
  faellig_datum   DATE NULL
  verantwortlicher_id INTEGER FK(users.id) NULL
  created_at      DATETIME
  updated_at      DATETIME

corrective_actions:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  finding_id      INTEGER FK(audit_findings.id)
  titel           VARCHAR(300) NOT NULL
  beschreibung    TEXT
  verantwortlicher_id INTEGER FK(users.id) NULL
  status          VARCHAR(30) DEFAULT 'offen'   -- offen, in_bearbeitung, umgesetzt, verifiziert
  faellig_datum   DATE NULL
  abschluss_datum DATE NULL
  created_at      DATETIME
  updated_at      DATETIME
```

**Audit Trail (Change History)**
```sql
audit_log:
  id              INTEGER PK AUTOINCREMENT
  tenant_id       INTEGER FK(tenants.id)
  user_id         INTEGER FK(users.id)
  action          VARCHAR(50) NOT NULL          -- create, update, delete, login, logout
  entity_type     VARCHAR(100) NOT NULL         -- e.g. "risk_assessment", "implementation_status"
  entity_id       INTEGER NULL
  old_values      TEXT NULL                     -- JSON of previous values
  new_values      TEXT NULL                     -- JSON of new values
  ip_address      VARCHAR(45) NULL
  timestamp       DATETIME DEFAULT CURRENT_TIMESTAMP
```

### 2.3 Relevanzklasse Computation

The 4x4 risk matrix is deterministic and can be computed as a Python property or a SQLAlchemy hybrid_property:

```python
RISK_MATRIX = {
    (4, 4): 'A', (4, 3): 'A', (4, 2): 'A', (4, 1): 'B',
    (3, 4): 'A', (3, 3): 'B', (3, 2): 'B', (3, 1): 'C',
    (2, 4): 'B', (2, 3): 'C', (2, 2): 'C', (2, 1): 'D',
    (1, 4): 'D', (1, 3): 'D', (1, 2): 'D', (1, 1): 'D',
}
# Key: (auswirkung, eintrittswahrscheinlichkeit) => Relevanzklasse
```

---

## 3. Application Architecture

### 3.1 Entry Point (`main.py`)

```python
from nicegui import app, ui
from app.auth.middleware import AuthMiddleware
from app.db.engine import init_db
from app.db.seed.seed_runner import run_seed_if_needed
import app.pages  # Import triggers @ui.page registration

app.add_middleware(AuthMiddleware)

@app.on_startup
async def startup():
    await init_db()        # Create tables
    await run_seed_if_needed()  # Seed reference data

ui.run(
    title='B3S ISMS Tool',
    storage_secret=config.STORAGE_SECRET,
    favicon='static/favicon.ico',
    port=8080,
)
```

### 3.2 Authentication Middleware

Following NiceGUI's official authentication pattern, using Starlette's `BaseHTTPMiddleware`:

```python
# app/auth/middleware.py
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse
from nicegui import app

UNRESTRICTED_ROUTES = {'/login', '/api/health'}

class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if request.url.path.startswith('/_nicegui'):
            return await call_next(request)
        if request.url.path in UNRESTRICTED_ROUTES:
            return await call_next(request)
        if not app.storage.user.get('authenticated', False):
            app.storage.user['redirect_to'] = request.url.path
            return RedirectResponse('/login')
        return await call_next(request)
```

### 3.3 Session / State Management

- **`app.storage.user`**: Stores authenticated state, user_id, tenant_id, display_name, roles. Persisted across tabs for the same browser session.
- **`app.storage.browser`**: For ephemeral UI state like current filters, selected tab, sidebar collapse state.
- **Per-page state**: NiceGUI's `@ui.refreshable` pattern is used for data that needs to refresh when entities change. Each page function instantiates its own local state.

```python
# app/auth/session.py
from nicegui import app

def current_user_id() -> int:
    return app.storage.user.get('user_id')

def current_tenant_id() -> int:
    return app.storage.user.get('tenant_id')

def current_roles() -> list[str]:
    return app.storage.user.get('roles', [])

def has_role(role: str) -> bool:
    return role in current_roles()

def has_permission(permission: str) -> bool:
    # Look up permission from cached role->permissions in session
    perms = app.storage.user.get('permissions', [])
    return permission in perms
```

### 3.4 RBAC Permission Matrix

| Permission | Admin | ISB | Auditor | Fachabteilung | Management | ReadOnly |
|---|---|---|---|---|---|---|
| `*.view` | x | x | x | x | x | x |
| `risk.*` | x | x | | limited | | |
| `massnahme.edit` | x | x | | x | | |
| `evidence.*` | x | x | | x | | |
| `audit.*` | x | x | x | | | |
| `user.manage` | x | | | | | |
| `tenant.manage` | x | | | | | |
| `report.generate` | x | x | x | | x | |
| `sza.*` | x | x | | x | | |
| `dashboard.kpi` | x | x | x | | x | |

### 3.5 CRUD Base with Tenant Filtering

```python
# app/db/crud/base_crud.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

class BaseCRUD:
    def __init__(self, model, session: AsyncSession, tenant_id: int):
        self.model = model
        self.session = session
        self.tenant_id = tenant_id

    async def get_all(self, **filters):
        stmt = select(self.model).where(self.model.tenant_id == self.tenant_id)
        for key, value in filters.items():
            stmt = stmt.where(getattr(self.model, key) == value)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_by_id(self, id: int):
        stmt = select(self.model).where(
            self.model.id == id,
            self.model.tenant_id == self.tenant_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, **kwargs):
        obj = self.model(tenant_id=self.tenant_id, **kwargs)
        self.session.add(obj)
        await self.session.commit()
        await self.session.refresh(obj)
        return obj

    async def update(self, id: int, **kwargs):
        obj = await self.get_by_id(id)
        if obj:
            for key, value in kwargs.items():
                setattr(obj, key, value)
            await self.session.commit()
        return obj

    async def delete(self, id: int):
        obj = await self.get_by_id(id)
        if obj:
            await self.session.delete(obj)
            await self.session.commit()
        return obj
```

---

## 4. UI/UX Design (Modules/Pages)

### 4.1 Shared Layout

Every page uses a consistent layout built in `app/components/layout.py`:

```python
# app/components/layout.py
from nicegui import ui, app
from app.auth.session import current_user_id, has_role

def page_layout(title: str):
    """Context manager / wrapper for consistent page chrome."""
    # Dark header bar
    with ui.header().classes('bg-blue-900 text-white items-center'):
        ui.button(icon='menu', on_click=lambda: sidebar.toggle()).props('flat color=white')
        ui.label('B3S ISMS Tool').classes('text-h6 ml-2')
        ui.space()
        # Tenant selector (if admin has multiple)
        tenant_name = app.storage.user.get('tenant_name', '')
        ui.label(tenant_name).classes('text-subtitle2')
        ui.space()
        ui.label(app.storage.user.get('display_name', '')).classes('mr-2')
        ui.button('Abmelden', on_click=logout).props('flat color=white')

    # Left sidebar navigation
    with ui.left_drawer(value=True).classes('bg-gray-100') as sidebar:
        build_nav_menu()

    # Page title
    ui.label(title).classes('text-h5 q-pa-md')
```

The sidebar navigation is role-aware -- menu items are shown/hidden based on the user's permissions.

### 4.2 Dashboard (`/`)

**Layout**: Full-width page with a grid of KPI cards at top, followed by a two-column layout.

**Key components**:
- **KPI Cards** (top row, 4-6 cards):
  - Compliance percentage (implemented controls / total applicable controls)
  - Open risks count (color-coded by severity)
  - Open audit findings count
  - SzA implementation progress percentage
  - Pending corrective actions count
  - Next audit date

- **Risk Heatmap** (left column): A 4x4 EChart heatmap visualization using `ui.echart()` showing the count of risks in each cell of the auswirkung x eintrittswahrscheinlichkeit matrix. Color-coded: ROT (A), ORANGE (B), GELB (C), GRUEN (D).

- **Recent Activity** (right column): Timeline of recent changes from audit_log, showing who changed what and when.

- **Compliance by B3S Chapter** (bottom): Horizontal bar chart showing implementation progress per chapter 4.1-4.19, each bar colored by completion percentage.

**EChart risk heatmap configuration**:
```python
def risk_heatmap_config(risk_data):
    """risk_data: list of [auswirkung-1, eintritts-1, count]"""
    return {
        'tooltip': {'position': 'top'},
        'xAxis': {
            'type': 'category',
            'data': ['Unwahrscheinlich', 'Wenig wahrsch.', 'Wahrscheinlich', 'Sehr wahrsch.'],
        },
        'yAxis': {
            'type': 'category',
            'data': ['Gering', 'Mittel', 'Hoch', 'Kritisch'],
        },
        'visualMap': {
            'min': 0, 'max': 10,
            'inRange': {'color': ['#22c55e', '#eab308', '#f97316', '#ef4444']},
        },
        'series': [{
            'type': 'heatmap',
            'data': risk_data,
            'label': {'show': True},
        }],
    }
```

### 4.3 Gefaehrdungskatalog (`/gefaehrdungen`)

**Layout**: Full-width ag-grid table with filter panel on top.

**Filter Panel** (collapsible):
- Category dropdown (Elementar, Physisch, Vorsaetzlich, etc.)
- Schutzziel checkboxes (Verfuegbarkeit, Integritaet, Vertraulichkeit)
- Free-text search across Kennung and Beschreibung

**AG-Grid columns**:
- Kennung (sortable)
- Kategorie (sortable, with color badge: E=blue, P=gray, V=red, U=yellow, O=orange, T=purple)
- Beschreibung
- Schutzziele (icon badges: shield-lock for V, shield-check for I, shield-clock for A)
- ISO Controls (expandable list)

**Interactions**:
- Click row to open detail drawer on the right showing full description, linked ISO controls, linked Grundschutz IDs, and (for tenant-scoped view) linked risk assessments
- Context menu (right-click): "Neues Risiko erstellen" (pre-fills gefaehrdung), "Zugehoerige Massnahmen anzeigen"

This page shows reference data and is read-only for the catalog itself, but allows creating risk assessments linked to threats.

### 4.4 Massnahmenkatalog (`/massnahmen`)

**Layout**: ag-grid with implementation status column that is tenant-editable.

**Filter Panel**:
- Control group (5.x, 6.x, 7.x, 8.x)
- Schutzziel filter
- Branchenspezifische Notwendigkeit (rRA, GA, BP)
- Implementation status filter (traffic light)
- B3S Kapitel filter (4.1-4.19)

**AG-Grid columns**:
- Control ID (sortable)
- Name
- Schutzziele (icon badges)
- rRA/GA/BP (checkmarks)
- Anwendbar (Ja / Betreiberspezifisch)
- **Status** (editable dropdown with traffic light: rot=nicht begonnen, gelb=in Bearbeitung, gruen=umgesetzt, grau=nicht anwendbar)
- Verantwortlicher (editable, user select)
- Zieldatum
- Nachweise (count badge, clickable)

**Detail View** (slide-out panel on row click):
- Full control description
- Implementation notes (rich text area)
- Evidence widget (upload file or add link)
- Linked Gefaehrdungen
- Linked B3S chapters
- Risk assessments that reference this control
- Change history from audit_log

### 4.5 Risikomanagement (`/risiken`)

**Layout**: Two tabs -- "Risikoregister" (table) and "Risikomatrix" (4x4 heatmap).

**Risikoregister tab**:
- AG-Grid with columns: ID, Titel, Gefaehrdung, Asset, kDL-Prozess, Auswirkung (1-4), Eintrittswahrscheinlichkeit (1-4), Relevanzklasse (color badge A/B/C/D), Behandlung, Status, Risikoeigentuemer
- Inline editing for status and behandlung
- "Neues Risiko" button opens a dialog/form
- Context menu: "Risiko bearbeiten", "Massnahmen zuordnen", "Nachweise verlinken"

**Risikomatrix tab**:
- Interactive 4x4 heatmap using `ui.echart()`
- Click on a cell to filter the register to risks in that cell
- Each cell shows the count of risks
- Color coding: D=green, C=yellow, B=orange, A=red
- Legend showing Relevanzklassen

**Risk Create/Edit Dialog**:
- Titel, Beschreibung (multiline)
- Gefaehrdung selector (searchable dropdown from catalog)
- Asset selector
- kDL-Prozess selector
- Auswirkung slider/select (1-4 with labels)
- Eintrittswahrscheinlichkeit slider/select (1-4 with labels)
- Computed Relevanzklasse shown in real-time
- Behandlung options (Mindern/Vermeiden/Akzeptieren/Transferieren)
- Behandlungsbeschreibung
- Linked Massnahmen multi-select
- Risikoeigentuemer select

### 4.6 Asset Management (`/assets`)

**Layout**: AG-Grid with asset inventory, linkable to kDL processes.

**Columns**: Name, Type, Beschreibung, Eigentuemer, Schutzbedarf (V/I/A as three small colored indicators), Standort, Verlinkte kDL-Prozesse, Status

**Create/Edit Dialog**:
- Name, Type (dropdown), Beschreibung
- Schutzbedarf assessment per Schutzziel (normal/hoch/sehr hoch)
- kDL-Prozess multi-select checkboxes
- Eigentuemer (user select)

### 4.7 kDL-Prozesse (`/kdl-prozesse`)

**Layout**: Card-based or table view of the 13 critical processes.

**Each card shows**: Name, Verfuegbarkeitsanforderung (traffic light badge: rot=sehr hoch, orange=hoch, gelb=normal), Begruendung, linked Assets (count), linked Risks (count).

Click to open detail view with full description, linked assets, and risk overview.

### 4.8 SzA Management (`/sza`)

**Layout**: Three-tab view organized by SzA category.

**Tabs**: Protokollierung | Detektion | Reaktion

Each tab has an ag-grid with:
- Kennung (sortable)
- Phase (Planung/Umsetzung) -- for Protokollierung and Detektion
- Beschreibung (truncated, full on hover/expand)
- **Status** (editable traffic light dropdown)
- Verantwortlicher
- Zieldatum
- Nachweise (count)

**Progress Bar** at top of each tab showing implementation percentage.

**Detail Drawer** on row click: full requirement text, implementation notes, evidence upload widget, change history.

### 4.9 Audit Management (`/audit`)

**Layout**: Two sub-pages -- Audit list and Findings tracker.

**Audit List**:
- AG-Grid: Titel, Type, Geplant Datum, Status (badge), Auditor, Findings Count
- "Neues Audit" button
- Click row to open audit detail

**Audit Detail Page** (`/audit/{id}`):
- Header with audit metadata
- Findings table below with: Finding Nr, Schweregrad (color badge), Titel, Betroffene Massnahme, Status, Faellig Datum, Verantwortlicher
- "Neues Finding" button
- Each finding expandable to show corrective actions

**Corrective Actions** (nested under findings):
- Table: Titel, Verantwortlicher, Status, Faellig Datum, Abschluss Datum
- Linked evidence

### 4.10 Evidence / Nachweise (`/nachweise`)

**Layout**: AG-Grid with all evidence items, plus an upload area.

**Upload Section** at top:
- `ui.upload()` component with drag-and-drop support
- OR text fields for link reference (URL + title)
- Tags/links: multi-select to link to Massnahmen, SzA, Risks, Findings

**AG-Grid Columns**: Titel, Type (file/link icon), File/URL, Gueltig ab, Gueltig bis, Verlinkte Massnahmen (tags), Upload-Datum, Erstellt von

**Context Menu**: "Herunterladen", "Bearbeiten", "Verknuepfungen bearbeiten", "Loeschen"

### 4.11 B3S Anforderungen (`/b3s-anforderungen`)

**Layout**: Accordion/expandable sections for each chapter 4.1-4.19.

Each chapter section shows:
- Chapter title and description
- GKV/PV-specific hints
- Linked ISO 27001 Annex A controls as a mini-table with implementation status traffic lights
- Compliance percentage for this chapter

### 4.12 Reporting (`/reporting`)

**Layout**: Report selection page with cards for different report types.

**Report Types**:
1. **Management Summary** -- KPI overview, risk distribution, compliance status
2. **Compliance Report** -- Full table of controls with status, per B3S chapter
3. **Risk Report** -- All risks with matrix, treatment status
4. **SzA Status Report** -- SzA implementation progress
5. **Audit Report** -- Findings, corrective actions, status
6. **Evidence List** -- All evidence with linkages

Each has "Generate PDF" and "Export Excel" buttons. PDF generation uses ReportLab or WeasyPrint. Excel export uses openpyxl.

### 4.13 Admin Pages

**User Management** (`/admin/users`):
- AG-Grid: Email, Name, Roles, Last Login, Active
- Create/Edit user dialog with role assignment
- Password reset functionality

**Tenant Management** (`/admin/tenants`):
- List of tenants, create/edit
- Only visible to super-admin

**System Settings** (`/admin/settings`):
- Default risk matrix configuration
- Notification settings
- Backup/export entire tenant data

**Audit Log** (`/admin/audit-log`):
- Searchable/filterable log of all changes
- AG-Grid: Timestamp, User, Action, Entity, Details

---

## 5. UX Patterns with NiceGUI

### 5.1 Sortable Table Headers with AG-Grid

NiceGUI wraps AG-Grid via `ui.aggrid()`. All columns get sorting by setting `defaultColDef`:

```python
ui.aggrid({
    'defaultColDef': {
        'sortable': True,
        'filter': True,
        'resizable': True,
        'floatingFilter': True,  # Shows filter inputs below headers
    },
    'columnDefs': [
        {'headerName': 'Kennung', 'field': 'kennung', 'width': 100,
         'sort': 'asc'},  # Default sort
        {'headerName': 'Kategorie', 'field': 'kategorie', 'width': 150},
        {'headerName': 'Beschreibung', 'field': 'beschreibung', 'flex': 1},
        {'headerName': 'Status', 'field': 'status', 'width': 150,
         'cellRenderer': 'agCellRendererHtml',  # For traffic light HTML
         'filter': 'agSetColumnFilter'},
    ],
    'rowData': data,
    'rowSelection': 'single',
    ':getRowId': '(params) => params.data.id',
}).on('cellClicked', handle_cell_click).classes('w-full h-[600px]')
```

### 5.2 Context Menus

NiceGUI provides `ui.context_menu()` that can be attached to any element:

```python
with ui.aggrid({...}) as grid:
    with ui.context_menu() as menu:
        ui.menu_item('Bearbeiten', on_click=lambda: edit_selected())
        ui.menu_item('Risiko erstellen', on_click=lambda: create_risk_from_selected())
        ui.separator()
        ui.menu_item('Loeschen', on_click=lambda: confirm_delete())
```

For dynamic context menus based on the clicked row, use the `cellContextMenu` AG-Grid event and a NiceGUI dialog or menu.

### 5.3 Drag and Drop

For evidence upload, NiceGUI's `ui.upload()` natively supports drag and drop:

```python
ui.upload(
    label='Nachweis hochladen (Drag & Drop oder klicken)',
    on_upload=handle_upload,
    auto_upload=True,
    max_file_size=50_000_000,  # 50 MB
    multiple=True,
).classes('w-full').props('accept=".pdf,.docx,.xlsx,.png,.jpg"')
```

For drag-and-drop prioritization (e.g., risk ordering), use AG-Grid's built-in row dragging:

```python
'columnDefs': [
    {'rowDrag': True, 'width': 50, 'suppressMenu': True},
    # ... other columns
],
'rowDragManaged': True,
'animateRows': True,
```

### 5.4 Advanced Filter/Search Panel

Build a collapsible filter panel using NiceGUI's Quasar expansion item:

```python
# app/components/filter_panel.py
from nicegui import ui

class FilterPanel:
    def __init__(self, on_filter_change):
        self.on_filter_change = on_filter_change
        self.filters = {}

    def build(self, filter_configs):
        with ui.expansion('Filter', icon='filter_list').classes('w-full'):
            with ui.row().classes('w-full flex-wrap gap-4'):
                for config in filter_configs:
                    if config['type'] == 'select':
                        ui.select(
                            label=config['label'],
                            options=config['options'],
                            on_change=lambda e, k=config['key']: self._update(k, e.value),
                            clearable=True,
                        ).classes('w-48')
                    elif config['type'] == 'multiselect':
                        ui.select(
                            label=config['label'],
                            options=config['options'],
                            multiple=True,
                            on_change=lambda e, k=config['key']: self._update(k, e.value),
                        ).classes('w-48')
                    elif config['type'] == 'search':
                        ui.input(
                            label=config['label'],
                            on_change=lambda e, k=config['key']: self._update(k, e.value),
                        ).props('clearable').classes('w-64')
                    elif config['type'] == 'checkbox_group':
                        with ui.column():
                            ui.label(config['label']).classes('text-subtitle2')
                            for opt in config['options']:
                                ui.checkbox(
                                    opt['label'],
                                    on_change=lambda e, k=config['key'], v=opt['value']:
                                        self._toggle(k, v, e.value),
                                )
            ui.button('Filter zuruecksetzen', on_click=self._reset).props('flat')

    def _update(self, key, value):
        self.filters[key] = value
        self.on_filter_change(self.filters)

    def _toggle(self, key, value, checked):
        if key not in self.filters:
            self.filters[key] = []
        if checked:
            self.filters[key].append(value)
        else:
            self.filters[key].remove(value)
        self.on_filter_change(self.filters)

    def _reset(self):
        self.filters = {}
        self.on_filter_change(self.filters)
```

### 5.5 Traffic Light System (Ampel)

A reusable component for implementation status visualization:

```python
# app/components/traffic_light.py
from nicegui import ui

STATUS_COLORS = {
    'nicht_begonnen': ('red', 'Nicht begonnen'),
    'in_bearbeitung': ('orange', 'In Bearbeitung'),
    'teilweise_umgesetzt': ('yellow', 'Teilweise umgesetzt'),
    'umgesetzt': ('green', 'Umgesetzt'),
    'nicht_anwendbar': ('grey', 'Nicht anwendbar'),
}

RELEVANZ_COLORS = {
    'A': ('red', 'Sehr hoch (A)'),
    'B': ('orange', 'Hoch (B)'),
    'C': ('yellow', 'Mittel (C)'),
    'D': ('green', 'Gering (D)'),
}

def status_badge(status: str):
    color, label = STATUS_COLORS.get(status, ('grey', status))
    ui.badge(label, color=color).classes('text-xs')

def relevanz_badge(klasse: str):
    color, label = RELEVANZ_COLORS.get(klasse, ('grey', klasse))
    ui.badge(label, color=color).classes('text-sm font-bold')

def compliance_gauge(percentage: float, label: str = ''):
    """Circular progress indicator for compliance."""
    color = 'green' if percentage >= 80 else 'orange' if percentage >= 50 else 'red'
    ui.circular_progress(
        value=percentage,
        min=0, max=100,
        show_value=True,
        color=color,
    ).classes('w-24 h-24')
    if label:
        ui.label(label).classes('text-center text-caption')
```

For AG-Grid cells, render traffic lights as HTML:

```python
def status_cell_renderer(status):
    colors = {'umgesetzt': '#22c55e', 'in_bearbeitung': '#f97316', 'nicht_begonnen': '#ef4444'}
    color = colors.get(status, '#9ca3af')
    return f'<span style="display:inline-block;width:12px;height:12px;border-radius:50%;background:{color};margin-right:6px;"></span>{STATUS_COLORS.get(status, ("", status))[1]}'
```

### 5.6 Responsive Layout

NiceGUI leverages Quasar/Tailwind CSS classes for responsive design:

```python
# Responsive grid layout
with ui.grid(columns='1 md:2 lg:3').classes('w-full gap-4 p-4'):
    kpi_card('Compliance', '78%', 'green')
    kpi_card('Offene Risiken', '12', 'orange')
    kpi_card('Findings', '5', 'red')

# Responsive two-column layout
with ui.row().classes('w-full flex-wrap'):
    with ui.column().classes('w-full lg:w-1/2 p-2'):
        # Left content
        pass
    with ui.column().classes('w-full lg:w-1/2 p-2'):
        # Right content
        pass
```

---

## 6. Seed Data / Import Strategy

### 6.1 Seed Runner

On first startup (detected by checking if the `gefaehrdungen` table is empty), the seed runner populates all reference tables:

```python
# app/db/seed/seed_runner.py
from sqlalchemy import select, func
from app.db.engine import async_session
from app.db.models import Gefaehrdung

async def run_seed_if_needed():
    async with async_session() as session:
        count = await session.scalar(select(func.count()).select_from(Gefaehrdung))
        if count == 0:
            from app.db.seed import gefaehrdungen, massnahmen, sza, kdl_prozesse
            from app.db.seed import b3s_kapitel, grundschutz, schutzziele, risk_matrix
            await schutzziele.seed(session)
            await gefaehrdungen.seed(session)
            await massnahmen.seed(session)
            await sza.seed(session)
            await kdl_prozesse.seed(session)
            await b3s_kapitel.seed(session)
            await grundschutz.seed(session)
            await risk_matrix.seed(session)
            await session.commit()
```

### 6.2 Seed Data Encoding

Each seed module contains the data extracted from the B3S document as Python dicts/lists. For example:

```python
# app/db/seed/gefaehrdungen.py
GEFAEHRDUNGEN_DATA = [
    {
        'kennung': 'E01',
        'kategorie': 'Elementar',
        'beschreibung': 'Auswirkungen von klimatischen Bedingungen oder extremen Umweltereignissen (z.B. Hochwasser, Erdbeben, Vulkanausbruch, Orkan, Kaelte/Hitze)',
        'vertraulichkeit': False,
        'integritaet': False,
        'verfuegbarkeit': True,
        'iso_controls': '5.7, 5.29, 7.5, 7.8, 7.11, 8.13, 8.14',
    },
    # ... E02, E03, P01-P05, V01-V10, U01-U04, O01-O16, T01-T18
]
```

All 50 Gefaehrdungen, 93 Massnahmen (5.1-5.37, 6.1-6.8, 7.1-7.14, 8.1-8.34), the SzA requirements (SzA-P-1a through SzA-R-7), 13 kDL Prozesse, Grundschutz G 0.1-G 0.47 mapping, and the chapter-to-control mappings for 4.1-4.19 are encoded as Python data structures.

The first default tenant and admin user are also created during seeding.

### 6.3 Data Sources for Seed

The extracted data in `D:\B3SPyGui\b3s_extracted.txt` contains all table data in a structured format (Tables 39-49 for Gefaehrdungen and Massnahmen, Tables 25-32 for SzA, Tables 3-4/6-24 for kDL and chapter mappings, Tables 36-38 for Grundschutz mapping). The seed data Python modules should be hand-curated from this extraction to ensure accuracy.

---

## 7. Phased Implementation Plan

### Phase 1: Foundation and MVP (Weeks 1-3)

**Goal**: Working application skeleton with auth, basic navigation, and the two core reference catalogs viewable.

**Tasks**:
1. Project scaffolding: create directory structure, `requirements.txt`, `config.py`, `main.py`
2. Database engine setup: SQLAlchemy async engine with aiosqlite, Base model, migrations with Alembic
3. Core models: `Tenant`, `User`, `Role`, `Permission`, `UserRole`, `RolePermission`
4. Authentication: Login page, AuthMiddleware, session management, password hashing with bcrypt
5. Shared layout: Sidebar, header, page wrapper component
6. Reference models: `Gefaehrdung`, `Massnahme`, `Schutzziel`
7. Seed data: Gefaehrdungen (50), Massnahmen (93), Schutzziele (3), default tenant + admin user
8. **Gefaehrdungskatalog page**: AG-Grid with sorting, filtering, category badges
9. **Massnahmenkatalog page**: AG-Grid with implementation status column (read-only in Phase 1)
10. Basic dashboard shell with placeholder KPIs

**Deliverable**: Users can log in, browse threats and controls, see the navigation structure.

### Phase 2: Risk Management and Implementation Tracking (Weeks 4-6)

**Goal**: Full risk register, 4x4 matrix visualization, and editable implementation status.

**Tasks**:
1. Models: `RiskAssessment`, `ImplementationStatus`, `KdlProzess`
2. Seed: kDL Prozesse (13), risk matrix configuration
3. **Implementation status editing**: Inline status changes on Massnahmen page with traffic lights
4. **Risk register page**: CRUD for risks, AG-Grid with all columns
5. **Risk matrix visualization**: Interactive 4x4 EChart heatmap
6. **kDL-Prozesse page**: Card-based view
7. Risk-to-Gefaehrdung and Risk-to-Massnahme linking
8. Dashboard KPIs: compliance percentage, risk distribution
9. Audit trail: Create `AuditLog` model, log all status changes

**Deliverable**: Complete risk management workflow, compliance tracking per control.

### Phase 3: SzA, B3S Chapters, and Evidence (Weeks 7-9)

**Goal**: SzA tracking, B3S chapter compliance view, and evidence management.

**Tasks**:
1. Models: `SzaAnforderung`, `SzaImplementation`, `B3sKapitel`, `Evidence`, linking tables
2. Seed: SzA requirements (~40+), B3S chapters (19) with control mappings
3. **SzA Management page**: Three-tab layout, implementation tracking
4. **B3S Anforderungen page**: Accordion view per chapter with linked controls
5. **Evidence page**: File upload with `ui.upload()`, link references, linking to controls/SzA/risks
6. Evidence widget component: Reusable for embedding in detail views
7. Gefaehrdung/Massnahme detail views with linked evidence
8. IT-Grundschutz mapping: Display Grundschutz-to-GKV/PV mapping in Gefaehrdungskatalog

**Deliverable**: Full B3S coverage, evidence management, SzA compliance tracking.

### Phase 4: Audit Management and Reporting (Weeks 10-12)

**Goal**: Audit workflow, findings tracking, PDF/Excel export.

**Tasks**:
1. Models: `Audit`, `AuditFinding`, `CorrectiveAction`
2. **Audit Management pages**: Audit list, audit detail, findings CRUD
3. Corrective actions workflow with status tracking
4. Findings linked to controls, B3S chapters, and evidence
5. **Reporting page**: Report type selection with PDF generation
6. PDF generation service (ReportLab): Management summary, compliance report, risk report
7. Excel export service (openpyxl): Tabular data export for all entities
8. Dashboard completion: All KPIs live, recent activity feed, compliance-by-chapter chart

**Deliverable**: Audit preparation ready, exportable reports for management and BSI.

### Phase 5: Advanced UX, Multi-Tenant, and Polish (Weeks 13-15)

**Goal**: Full multi-tenant support, advanced UX features, RBAC completion.

**Tasks**:
1. **Multi-tenant**: Tenant switcher in header (for admin), tenant-scoped data isolation verified
2. **RBAC completion**: All permission checks on every page/action, role-based menu visibility
3. **Admin pages**: User management CRUD, role assignment, tenant management
4. **Audit log viewer**: Searchable/filterable change history
5. Context menus on all major grids
6. Advanced filter panels on all pages
7. Drag-and-drop for risk prioritization
8. Notification service: Pending actions, overdue items, upcoming audit dates
9. Performance optimization: Pagination for large datasets, lazy loading
10. Error handling, validation, user feedback (toasts, confirmations)
11. Asset Management page: Full CRUD, kDL linkage, Schutzbedarf assessment

**Deliverable**: Production-ready ISMS tool with full feature set.

### Phase 6: Hardening and Deployment (Week 16)

**Goal**: Security review, deployment configuration, documentation.

**Tasks**:
1. Security audit: Input validation, SQL injection prevention (handled by SQLAlchemy), XSS
2. Password policy enforcement
3. Backup/restore functionality for SQLite database
4. Deployment: Dockerfile, docker-compose for production
5. User documentation / help pages
6. Test suite: Unit tests for CRUD, integration tests for pages

---

## Key Architectural Decisions

1. **SQLAlchemy (not Tortoise ORM)**: Although NiceGUI's official SQLite example uses Tortoise, the user requested SQLAlchemy, which is more widely adopted, has better documentation, and supports Alembic migrations. Use `aiosqlite` for async SQLite support.

2. **AG-Grid over ui.table**: AG-Grid (`ui.aggrid()`) is the right choice for this application because it provides built-in sorting, filtering, column resizing, row selection, cell editing, and can handle hundreds of rows efficiently. NiceGUI's `ui.table()` (Quasar table) is simpler but lacks the advanced features needed here.

3. **EChart for visualizations**: NiceGUI's `ui.echart()` provides rich interactive charts via Apache ECharts, ideal for the risk heatmap and compliance bar charts. It performs better than Plotly for the specific chart types needed.

4. **Single SQLite database**: Adequate for the expected user count (ISMS team of 10-50 people). Multi-tenant isolation is achieved through `tenant_id` filtering, not separate databases. If scaling becomes needed, the SQLAlchemy layer can be switched to PostgreSQL without code changes.

5. **Alembic for migrations**: Essential for a production application where the schema will evolve. Alembic works with SQLAlchemy's models to generate migration scripts automatically.

6. **File-based evidence storage**: Evidence files are stored on the filesystem under `uploads/{tenant_id}/` with metadata in the database. This is simpler and more performant than storing blobs in SQLite.

---

### Critical Files for Implementation
- `D:\B3SPyGui\main.py` - Entry point: NiceGUI app initialization, middleware registration, startup hook for DB init and seeding
- `D:\B3SPyGui\app\db\base.py` - SQLAlchemy declarative base, TenantMixin, AuditMixin -- foundation for all 20+ models
- `D:\B3SPyGui\app\components\layout.py` - Shared page layout (sidebar, header) used by every page -- defines the entire navigation structure
- `D:\B3SPyGui\app\auth\middleware.py` - AuthMiddleware implementing Starlette BaseHTTPMiddleware for NiceGUI session-based authentication
- `D:\B3SPyGui\b3s_extracted.txt` - Source data containing all B3S reference tables (50 threats, 93 controls, 40+ SzA requirements, 13 kDL processes, Grundschutz mappings) to be encoded into seed modules