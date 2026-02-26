"""Enums and constants used across the application."""

# Implementation Status
STATUS_NICHT_BEGONNEN = 'nicht_begonnen'
STATUS_IN_BEARBEITUNG = 'in_bearbeitung'
STATUS_TEILWEISE = 'teilweise_umgesetzt'
STATUS_UMGESETZT = 'umgesetzt'
STATUS_NICHT_ANWENDBAR = 'nicht_anwendbar'

IMPLEMENTATION_STATUSES = {
    STATUS_NICHT_BEGONNEN: 'Nicht begonnen',
    STATUS_IN_BEARBEITUNG: 'In Bearbeitung',
    STATUS_TEILWEISE: 'Teilweise umgesetzt',
    STATUS_UMGESETZT: 'Umgesetzt',
    STATUS_NICHT_ANWENDBAR: 'Nicht anwendbar',
}

STATUS_COLORS = {
    STATUS_NICHT_BEGONNEN: 'red',
    STATUS_IN_BEARBEITUNG: 'orange',
    STATUS_TEILWEISE: 'yellow',
    STATUS_UMGESETZT: 'green',
    STATUS_NICHT_ANWENDBAR: 'grey',
}

# Relevanzklassen
RELEVANZ_A = 'A'
RELEVANZ_B = 'B'
RELEVANZ_C = 'C'
RELEVANZ_D = 'D'

RELEVANZ_LABELS = {
    RELEVANZ_A: 'Sehr hoch (ROT)',
    RELEVANZ_B: 'Hoch (ORANGE)',
    RELEVANZ_C: 'Mittel (GELB)',
    RELEVANZ_D: 'Gering (GRÜN)',
}

RELEVANZ_COLORS = {
    RELEVANZ_A: 'red',
    RELEVANZ_B: 'orange',
    RELEVANZ_C: 'yellow',
    RELEVANZ_D: 'green',
}

# 4x4 Risk Matrix: (auswirkung, eintrittswahrscheinlichkeit) -> Relevanzklasse
RISK_MATRIX = {
    (4, 4): 'A', (4, 3): 'A', (4, 2): 'A', (4, 1): 'B',
    (3, 4): 'A', (3, 3): 'B', (3, 2): 'B', (3, 1): 'C',
    (2, 4): 'B', (2, 3): 'C', (2, 2): 'C', (2, 1): 'D',
    (1, 4): 'D', (1, 3): 'D', (1, 2): 'D', (1, 1): 'D',
}

AUSWIRKUNG_LABELS = {
    1: 'Gering',
    2: 'Mittel',
    3: 'Hoch',
    4: 'Kritisch',
}

EINTRITTSWAHRSCHEINLICHKEIT_LABELS = {
    1: 'Unwahrscheinlich',
    2: 'Wenig wahrscheinlich',
    3: 'Wahrscheinlich',
    4: 'Sehr wahrscheinlich',
}

# Verfügbarkeitsanforderungen
VERFUEGBARKEIT_LEVELS = {
    'sehr_hoch': 'Sehr hoch',
    'hoch': 'Hoch',
    'normal': 'Normal',
}

# Gefährdungs-Typen (B3S Medizinische Versorgung)
GEFAEHRDUNG_TYPEN = {
    'Bedrohung': ('Bedrohungen (BED)', 'red'),
    'Schwachstelle': ('Schwachstellen (SWS)', 'orange'),
    'Gefaehrdung': ('Branchenspez. Gefährdungen (GEF)', 'purple'),
}

# Schutzziele (B3S Medizinische Versorgung - 6 Stück)
SCHUTZZIEL_CODES = {
    'PS': 'Patientensicherheit',
    'BE': 'Behandlungseffektivität',
    'V': 'Verfügbarkeit',
    'I': 'Integrität',
    'AU': 'Authentizität',
    'A': 'Vertraulichkeit',
}

# Deklaration
DEKLARATION_LABELS = {
    'MUSS': ('MUSS', 'red'),
    'SOLL': ('SOLL', 'orange'),
    'KANN': ('KANN', 'blue'),
}

# Systemklassen (tolerierbare Ausfallzeit)
SYSTEMKLASSEN = {
    1: 'Klasse 1 (> 72h)',
    2: 'Klasse 2 (24-72h)',
    3: 'Klasse 3 (< 24h)',
}

# Rollen
ROLE_ADMIN = 'admin'
ROLE_ISB = 'isb'
ROLE_AUDITOR = 'auditor'
ROLE_FACHABTEILUNG = 'fachabteilung'
ROLE_MANAGEMENT = 'management'
ROLE_READONLY = 'readonly'

ROLES = {
    ROLE_ADMIN: 'Administrator',
    ROLE_ISB: 'Informationssicherheitsbeauftragter',
    ROLE_AUDITOR: 'Auditor',
    ROLE_FACHABTEILUNG: 'Fachabteilung',
    ROLE_MANAGEMENT: 'Management',
    ROLE_READONLY: 'Nur Lesen',
}

# Audit Types
AUDIT_TYPES = {
    'intern': 'Internes Audit',
    'extern': 'Externes Audit',
    'bsi_8a': 'BSI §8a Nachweis',
    'rezertifizierung': 'Rezertifizierung',
}

# Finding Severity
FINDING_SEVERITY = {
    'kritisch': 'Kritisch',
    'hoch': 'Hoch',
    'mittel': 'Mittel',
    'gering': 'Gering',
    'hinweis': 'Hinweis',
}

FINDING_SEVERITY_COLORS = {
    'kritisch': 'red',
    'hoch': 'orange',
    'mittel': 'yellow',
    'gering': 'green',
    'hinweis': 'blue',
}

# --- Phase 1: Verbund-Erweiterung ---

# Site Types
SITE_TYPES = {
    'holding': 'Holding / Verbund',
    'klinik': 'Klinik',
    'standort': 'Standort',
    'funktionsbereich': 'Funktionsbereich',
}

# Service Type Categories
SERVICE_TYPE_CATEGORIES = {
    'clinical': 'Klinisch',
    'infrastructure': 'Infrastruktur',
    'admin': 'Verwaltung',
}

# Service Instance Criticality
CRITICALITY_LEVELS = {
    'critical': 'Kritisch',
    'high': 'Hoch',
    'medium': 'Mittel',
    'low': 'Gering',
}

CRITICALITY_COLORS = {
    'critical': 'red',
    'high': 'orange',
    'medium': 'yellow',
    'low': 'green',
}

# Service Instance Status
SERVICE_INSTANCE_STATUSES = {
    'active': 'Aktiv',
    'planned': 'Geplant',
    'decommissioned': 'Abgeschaltet',
}

# Scope Types (for ControlInstance)
SCOPE_TYPES = {
    'tenant': 'Mandant',
    'site': 'Standort',
    'service_instance': 'Service-Instanz',
    'ci': 'Configuration Item',
}

# Control Instance Status (B3S workflow)
CONTROL_STATUSES = {
    'not_started': 'Nicht begonnen',
    'in_progress': 'In Bearbeitung',
    'implemented': 'Implementiert',
    'evidence_complete': 'Nachweis vollständig',
    'verified': 'Verifiziert',
    'exception': 'Ausnahme',
}

CONTROL_STATUS_COLORS = {
    'not_started': 'red',
    'in_progress': 'orange',
    'implemented': 'blue',
    'evidence_complete': 'teal',
    'verified': 'green',
    'exception': 'purple',
}

# CI Link Types (ServiceInstance <-> CI)
CI_LINK_TYPES = {
    'runs_on': 'Läuft auf',
    'depends_on': 'Abhängig von',
    'interfaces_with': 'Schnittstelle zu',
}

# --- Phase 2: Tasks, Findings, Remediation ---

# Task statuses
TASK_STATUSES = {
    'open': 'Offen',
    'in_work': 'In Bearbeitung',
    'ready_for_review': 'Review ausstehend',
    'done': 'Erledigt',
    'blocked': 'Blockiert',
}

TASK_STATUS_COLORS = {
    'open': 'red',
    'in_work': 'orange',
    'ready_for_review': 'blue',
    'done': 'green',
    'blocked': 'grey',
}

TASK_PRIORITIES = {
    'critical': 'Kritisch',
    'high': 'Hoch',
    'medium': 'Mittel',
    'low': 'Niedrig',
}

TASK_PRIORITY_COLORS = {
    'critical': 'red',
    'high': 'orange',
    'medium': 'blue',
    'low': 'green',
}

TASK_TYPES = {
    'restore_test': 'Restore-Test',
    'iam_review': 'IAM Review',
    'patch_review': 'Patch/Vuln Review',
    'segmentation_check': 'Segmentierungscheck',
    'vendor_access_review': 'Lieferantenzugang Review',
    'policy_update': 'Policy-Aktualisierung',
    'evidence_collection': 'Nachweissammlung',
    'risk_assessment': 'Risikobewertung',
    'training': 'Schulung',
    'other': 'Sonstiges',
}

# Finding sources
FINDING_SOURCES = {
    'audit': 'Audit',
    'control_gap': 'Control Gap',
    'cloud_guardrail': 'Cloud Guardrail',
    'scanner': 'Scanner',
    'drift': 'Konfigurationsdrift',
    'tabletop': 'Tabletop-Übung',
    'manual': 'Manuell erfasst',
}

# Finding statuses
FINDING_STATUSES = {
    'open': 'Offen',
    'triaged': 'Triagiert',
    'remediation_in_work': 'Maßnahme läuft',
    'fixed_pending_verify': 'Behoben (Prüfung)',
    'closed': 'Geschlossen',
}

FINDING_STATUS_COLORS = {
    'open': 'red',
    'triaged': 'orange',
    'remediation_in_work': 'blue',
    'fixed_pending_verify': 'teal',
    'closed': 'green',
}

# Remediation statuses
REMEDIATION_STATUSES = {
    'planned': 'Geplant',
    'in_work': 'In Bearbeitung',
    'implemented': 'Implementiert',
    'verified': 'Verifiziert',
}

REMEDIATION_STATUS_COLORS = {
    'planned': 'grey',
    'in_work': 'orange',
    'implemented': 'blue',
    'verified': 'green',
}

# --- Phase 3: Vendor, Exceptions, Evidence Quality ---

# Vendor Types
VENDOR_TYPES = {
    'dienstleister': 'Dienstleister',
    'hersteller': 'Hersteller',
    'cloud_provider': 'Cloud Provider',
    'berater': 'Berater',
}

# Vendor Risk Classification
VENDOR_RISK_CLASSIFICATIONS = {
    'critical': 'Kritisch',
    'high': 'Hoch',
    'medium': 'Mittel',
    'low': 'Gering',
}

VENDOR_RISK_COLORS = {
    'critical': 'red',
    'high': 'orange',
    'medium': 'yellow',
    'low': 'green',
}

# Remote Access Types
REMOTE_ACCESS_TYPES = {
    'vpn': 'VPN',
    'jumphost': 'Jumphost',
    'gateway': 'Gateway',
    'direct': 'Direktzugriff',
}

# Remote Access Status
REMOTE_ACCESS_STATUSES = {
    'active': 'Aktiv',
    'suspended': 'Ausgesetzt',
    'revoked': 'Widerrufen',
}

REMOTE_ACCESS_STATUS_COLORS = {
    'active': 'green',
    'suspended': 'orange',
    'revoked': 'red',
}

# Exception Statuses
EXCEPTION_STATUSES = {
    'pending': 'Ausstehend',
    'approved': 'Genehmigt',
    'expired': 'Abgelaufen',
    'revoked': 'Widerrufen',
}

EXCEPTION_STATUS_COLORS = {
    'pending': 'orange',
    'approved': 'green',
    'expired': 'red',
    'revoked': 'grey',
}

# Evidence Quality Statuses
EVIDENCE_QUALITY_STATUSES = {
    'pending': 'Ausstehend',
    'in_review': 'In Prüfung',
    'accepted': 'Akzeptiert',
    'rejected': 'Abgelehnt',
}

EVIDENCE_QUALITY_COLORS = {
    'pending': 'grey',
    'in_review': 'orange',
    'accepted': 'green',
    'rejected': 'red',
}
