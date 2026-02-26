"""Seed default ServiceType catalog."""

from sqlalchemy import select
from app.db.models.scope import ServiceType

SERVICE_TYPE_DATA = [
    {"code": "KIS", "name": "Krankenhausinformationssystem", "category": "clinical",
     "description": "Zentrales klinisches Informationssystem für Patientenverwaltung, Dokumentation und Abrechnung."},
    {"code": "LIS", "name": "Laborinformationssystem", "category": "clinical",
     "description": "System zur Verwaltung von Laboraufträgen, Proben und Befunden."},
    {"code": "RIS", "name": "Radiologieinformationssystem", "category": "clinical",
     "description": "System zur Verwaltung radiologischer Untersuchungen und Befunde."},
    {"code": "PACS", "name": "Picture Archiving and Communication System", "category": "clinical",
     "description": "Bildarchivierungs- und Kommunikationssystem für medizinische Bilddaten (DICOM)."},
    {"code": "PFLEGE", "name": "Pflegeinformationssystem", "category": "clinical",
     "description": "System zur Pflegedokumentation, Pflegeplanung und Medikamentenverwaltung."},
    {"code": "MEDTECH", "name": "Medizintechnik-Plattform", "category": "clinical",
     "description": "Verwaltung und Überwachung medizintechnischer Geräte und deren Schnittstellen."},
    {"code": "IAM", "name": "Identity & Access Management", "category": "infrastructure",
     "description": "Zentrale Identitäts- und Zugriffsverwaltung (AD/Azure AD, MFA, PAM)."},
    {"code": "NETZWERK", "name": "Netzwerk-Infrastruktur", "category": "infrastructure",
     "description": "Core-Netzwerk, Segmentierung, Firewalls, VPN-Gateways."},
    {"code": "BACKUP", "name": "Backup & Recovery", "category": "infrastructure",
     "description": "Datensicherung, Replikation und Wiederherstellungssysteme."},
    {"code": "SIEM", "name": "Security Monitoring / SIEM", "category": "infrastructure",
     "description": "Security Information and Event Management, Log-Aggregation, Alerting."},
    {"code": "CLOUD", "name": "Cloud-Plattform", "category": "infrastructure",
     "description": "Cloud Landing Zone, IaaS/PaaS/SaaS-Umgebungen (Azure, AWS, GCP)."},
    {"code": "ERP", "name": "ERP / Verwaltungssystem", "category": "admin",
     "description": "Enterprise Resource Planning für Finanzen, Personal, Einkauf."},
]


async def seed(session):
    """Create default service types if none exist."""
    result = await session.execute(select(ServiceType).limit(1))
    if result.scalar_one_or_none() is not None:
        return

    for data in SERVICE_TYPE_DATA:
        session.add(ServiceType(**data))
