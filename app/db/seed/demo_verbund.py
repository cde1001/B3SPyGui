"""Seed realistic demo data for the Verbund: ServiceInstances, Tasks, Findings, Vendors."""

from datetime import date, datetime
from sqlalchemy import select
from app.db.models.tenant import Tenant
from app.db.models.user import User
from app.db.models.scope import Site, ServiceType, ServiceInstance
from app.db.models.task import Task
from app.db.models.finding import Finding, Remediation
from app.db.models.vendor import Vendor, RemoteAccessProfile
from app.db.models.exception import Exception_


async def seed(session):
    """Create demo Verbund data if no ServiceInstances exist yet."""
    result = await session.execute(select(ServiceInstance).limit(1))
    if result.scalar_one_or_none() is not None:
        return

    # Get tenant, admin user, sites, service types
    tenant = (await session.execute(select(Tenant).limit(1))).scalar_one_or_none()
    if not tenant:
        return
    tid = tenant.id

    admin = (await session.execute(
        select(User).where(User.tenant_id == tid).limit(1)
    )).scalar_one_or_none()
    uid = admin.id if admin else None

    sites = (await session.execute(
        select(Site).where(Site.tenant_id == tid).order_by(Site.id)
    )).scalars().all()
    if not sites:
        return
    site_map = {s.code: s for s in sites}
    klinik_a = site_map.get('KLINIK-A', sites[0])
    holding = site_map.get('HOLDING', sites[0])

    st_list = (await session.execute(select(ServiceType))).scalars().all()
    st_map = {st.code: st for st in st_list}

    # --- Service Instances ---
    si_data = [
        ("PACS@KlinikA", "PACS Klinik Hauptstandort", "PACS", klinik_a.id, "critical", True, 3),
        ("KIS@KlinikA", "KIS Klinik Hauptstandort", "KIS", klinik_a.id, "critical", True, 3),
        ("LIS@KlinikA", "LIS Klinik Hauptstandort", "LIS", klinik_a.id, "high", True, 2),
        ("RIS@KlinikA", "RIS Klinik Hauptstandort", "RIS", klinik_a.id, "high", True, 2),
        ("PFLEGE@KlinikA", "Pflegedoku Klinik Hauptstandort", "PFLEGE", klinik_a.id, "high", True, 2),
        ("MEDTECH@KlinikA", "Medizintechnik Hauptstandort", "MEDTECH", klinik_a.id, "high", True, 2),
        ("IAM@Verbund", "Zentrales IAM (Azure AD)", "IAM", holding.id, "critical", False, 3),
        ("SIEM@Verbund", "Zentrales SIEM/SOC", "SIEM", holding.id, "high", False, 2),
        ("BACKUP@Verbund", "Zentrale Backup-Infrastruktur", "BACKUP", holding.id, "critical", False, 3),
        ("CLOUD@Verbund", "Azure Cloud-Plattform", "CLOUD", holding.id, "high", False, 2),
    ]
    service_instances = {}
    for code, name, st_code, site_id, crit, ps, sk in si_data:
        st = st_map.get(st_code)
        if not st:
            continue
        si = ServiceInstance(
            tenant_id=tid,
            service_type_id=st.id,
            site_id=site_id,
            code=code,
            name=name,
            owner_user_id=uid,
            criticality=crit,
            patient_safety_impact=ps,
            systemklasse=sk,
            status="active",
            created_by=uid,
        )
        session.add(si)
        service_instances[code] = si
    await session.flush()

    # --- Tasks ---
    pacs_si = service_instances.get("PACS@KlinikA")
    iam_si = service_instances.get("IAM@Verbund")
    backup_si = service_instances.get("BACKUP@Verbund")

    task_data = [
        ("Restore-Test PACS@KlinikA durchführen", "restore_test",
         "PACS-Datenbank und Bilddaten vollständig aus Backup wiederherstellen und Funktionstest durchführen.",
         "critical", "in_work", date(2026, 5, 15),
         "service_instance", pacs_si.id if pacs_si else None),
        ("MFA Policy Export + Admin-Gruppenliste prüfen", "iam_review",
         "MFA-Policy aus Azure AD exportieren und Admin-Gruppen auf Compliance prüfen.",
         "critical", "ready_for_review", date(2026, 3, 20),
         "service_instance", iam_si.id if iam_si else None),
        ("Backup-Konzept KIS überarbeiten", "policy_update",
         "RPO/RTO-Anforderungen für KIS dokumentieren und Backup-Schedule anpassen.",
         "high", "open", date(2026, 4, 30),
         "service_instance", service_instances.get("KIS@KlinikA").id if service_instances.get("KIS@KlinikA") else None),
        ("Netzwerksegmentierung MedTech prüfen", "segmentation_check",
         "VLANs und Firewall-Regeln für Medizintechnik-Geräte validieren.",
         "high", "open", date(2026, 4, 15),
         "service_instance", service_instances.get("MEDTECH@KlinikA").id if service_instances.get("MEDTECH@KlinikA") else None),
        ("SIEM Use Cases KIS/PACS anlegen", "other",
         "Detection Rules für kritische KIS/PACS Events im SIEM konfigurieren.",
         "medium", "open", date(2026, 6, 30),
         "service_instance", service_instances.get("SIEM@Verbund").id if service_instances.get("SIEM@Verbund") else None),
        ("Restore-Test Backup-Infrastruktur", "restore_test",
         "Vollständiger Restore der Backup-Infrastruktur inkl. Katalog-Recovery testen.",
         "high", "open", date(2026, 5, 31),
         "service_instance", backup_si.id if backup_si else None),
    ]
    for titel, ttype, beschr, prio, status, due, st, sref in task_data:
        session.add(Task(
            tenant_id=tid,
            titel=titel,
            task_type=ttype,
            beschreibung=beschr,
            priority=prio,
            status=status,
            due_date=due,
            scope_type=st,
            scope_ref_id=sref,
            assignee_user_id=uid,
            created_by=uid,
        ))

    # --- Findings ---
    finding_data = [
        ("FND-001", "Ungetaggte Cloud-Ressourcen im PACS-Account", "cloud_guardrail", "hoch", "open",
         "Mehrere Azure-Ressourcen fehlen Pflicht-Tags (service, site, owner, cost_center).",
         pacs_si.id if pacs_si else None, date(2026, 3, 31)),
        ("FND-002", "MedTech-Remotezugriff ohne MFA", "manual", "kritisch", "triaged",
         "Fernwartungszugang des MedTech-Dienstleisters nutzt kein MFA. Kompensation: IP-Whitelist + Zeitfenster.",
         service_instances.get("MEDTECH@KlinikA").id if service_instances.get("MEDTECH@KlinikA") else None, date(2026, 3, 15)),
        ("FND-003", "KIS Admin-Accounts ohne PAM", "control_gap", "hoch", "open",
         "Privilegierte KIS-Zugänge werden nicht über PAM verwaltet. Kein Session Recording.",
         service_instances.get("KIS@KlinikA").id if service_instances.get("KIS@KlinikA") else None, date(2026, 4, 30)),
        ("FND-004", "Backup-Restore-Test KIS nicht durchgeführt", "control_gap", "hoch", "open",
         "Letzter dokumentierter Restore-Test für KIS liegt über 14 Monate zurück.",
         service_instances.get("KIS@KlinikA").id if service_instances.get("KIS@KlinikA") else None, date(2026, 4, 15)),
        ("FND-005", "SIEM: Fehlende Log-Integration PACS", "scanner", "mittel", "open",
         "PACS-Applikationslogs werden nicht an das zentrale SIEM weitergeleitet.",
         pacs_si.id if pacs_si else None, date(2026, 6, 30)),
    ]
    findings = []
    for fnr, titel, source, sev, status, beschr, si_id, sla in finding_data:
        f = Finding(
            tenant_id=tid,
            finding_nr=fnr,
            titel=titel,
            source=source,
            severity=sev,
            status=status,
            beschreibung=beschr,
            service_instance_id=si_id,
            sla_due_date=sla,
            owner_user_id=uid,
            created_by=uid,
        )
        session.add(f)
        findings.append(f)
    await session.flush()

    # --- Remediations ---
    if findings:
        session.add(Remediation(
            tenant_id=tid,
            finding_id=findings[0].id,
            titel="Pflicht-Tags nachziehen + Guardrail-Policy enforced",
            beschreibung="Backfill per Azure Policy Remediation Task. Guardrail auf 'Deny' setzen.",
            status="planned",
            due_date=date(2026, 3, 20),
            owner_user_id=uid,
            created_by=uid,
        ))
        session.add(Remediation(
            tenant_id=tid,
            finding_id=findings[1].id,
            titel="MFA für MedTech-Remotezugriff einrichten",
            beschreibung="VPN-Gateway mit Azure MFA koppeln. Dienstleister-Accounts in Conditional Access aufnehmen.",
            status="in_work",
            due_date=date(2026, 3, 10),
            owner_user_id=uid,
            created_by=uid,
        ))

    # --- Vendors (Phase 3) ---
    vendor_data = [
        ("MedTech Service GmbH", "dienstleister", "Dr. Müller", "mueller@medtech-service.de",
         "VTR-2024-001", date(2024, 1, 1), date(2026, 12, 31), True, True, "critical",
         "Fernwartung MedTech-Geräte (Ultraschall, CT, MRT). §11 BDSG Vertrag vorhanden."),
        ("SAP Deutschland SE", "hersteller", "Support Team", "support@sap.com",
         "VTR-2023-012", date(2023, 6, 1), date(2027, 5, 31), True, True, "critical",
         "KIS (SAP ISH) Lizenz und Support. Remote-Support via SAP Passport."),
        ("Microsoft Ireland Operations", "cloud_provider", "Enterprise Support", "azure@microsoft.com",
         "EA-2024-AZURE", date(2024, 4, 1), date(2027, 3, 31), False, True, "high",
         "Azure Cloud Platform, M365, Azure AD. Enterprise Agreement."),
        ("Veeam Software", "hersteller", "Partner Support", "support@veeam.com",
         "VTR-2024-088", date(2024, 1, 1), date(2026, 12, 31), True, True, "high",
         "Backup & Replication Suite. Support über Partner."),
        ("IT-Sicherheitsberatung Schmidt", "berater", "K. Schmidt", "schmidt@itsec-beratung.de",
         "VTR-2025-003", date(2025, 1, 1), date(2025, 12, 31), False, True, "low",
         "Externer ISB-Berater, Audit-Vorbereitung, Pentest-Koordination."),
        ("Netzwerk Solutions AG", "dienstleister", "Technik", "technik@netzwerk-solutions.de",
         "VTR-2024-045", date(2024, 3, 1), date(2026, 2, 28), True, False, "medium",
         "Netzwerk-Infrastruktur, Firewall-Management. AVV fehlt noch!"),
    ]
    vendors_created = []
    for name, vtype, cn, ce, cref, cs, cend, ra, avv, risk, notes in vendor_data:
        v = Vendor(
            tenant_id=tid, name=name, vendor_type=vtype,
            contact_name=cn, contact_email=ce, contract_ref=cref,
            contract_start=cs, contract_end=cend,
            has_remote_access=ra, data_processing_agreement=avv,
            risk_classification=risk, notes=notes,
            created_by=uid,
        )
        session.add(v)
        vendors_created.append(v)
    await session.flush()

    # --- Remote Access Profiles ---
    rap_data = [
        (0, "vpn", "MedTech-Geräte (CT, MRT, Ultraschall) via Cisco AnyConnect VPN",
         False, True, True, False, "Mo-Fr 08:00-17:00 nach Anmeldung", date(2026, 6, 30), "active",
         "IP-Whitelist als Kompensation für fehlendes MFA. Finding FND-002 offen."),
        (1, "gateway", "SAP ISH Remote-Support via SAP Router",
         True, True, False, True, "Mo-Fr 09:00-18:00", date(2026, 9, 30), "active",
         "SAP Passport authentifiziert. Session Recording über SAP Router Log."),
        (3, "jumphost", "Veeam Backup Server Management via Jumphost",
         True, True, True, True, "Nach Genehmigung, max. 4h", date(2026, 4, 30), "active",
         "Zugang nur über dedizierten Jumphost mit MFA und Approval-Workflow."),
        (5, "vpn", "Firewall + Core-Switch Management via VPN",
         True, True, False, False, "Mo-Fr 08:00-20:00", date(2026, 3, 31), "active",
         "Netzwerk-Management VPN. Session Recording nicht implementiert."),
    ]
    for vidx, atype, target, mfa, log, appr, rec, hours, review, status, notes in rap_data:
        if vidx < len(vendors_created):
            session.add(RemoteAccessProfile(
                tenant_id=tid, vendor_id=vendors_created[vidx].id,
                access_type=atype, target_description=target,
                mfa_required=mfa, logging_enabled=log,
                approval_required=appr, session_recording=rec,
                allowed_hours=hours, next_review_date=review,
                status=status, notes=notes,
                created_by=uid,
            ))

    # --- Exceptions (Phase 3) ---
    session.add(Exception_(
        tenant_id=tid,
        titel="MedTech-Fernwartung ohne MFA",
        grund="MedTech-Dienstleister kann aktuell kein MFA nutzen (Legacy-VPN-Client). "
              "Kompensation: IP-Whitelist, Zeitfenster-Beschränkung, erhöhtes Logging.",
        compensating_controls="IP-Whitelist auf Firewall, Zeitfenster Mo-Fr 08-17, "
                              "Echtzeit-Alerting bei Zugriff, quartalsweises Review.",
        risk_accepted_by_user_id=uid,
        approved_at=datetime(2025, 12, 15),
        expiry_date=date(2026, 6, 30),
        status='approved',
        created_by=uid,
    ))
    session.add(Exception_(
        tenant_id=tid,
        titel="Netzwerk-Dienstleister ohne AVV",
        grund="Vertragsverhandlung für AVV läuft seit 3 Monaten. "
              "Dienstleister hat Datenschutzerklärung unterschrieben, formelle AVV steht aus.",
        compensating_controls="Datenschutzerklärung vorhanden, Zugriff nur auf Netzwerkgeräte "
                              "(kein Zugriff auf Patientendaten), VPN mit MFA.",
        expiry_date=date(2026, 3, 31),
        status='pending',
        created_by=uid,
    ))
