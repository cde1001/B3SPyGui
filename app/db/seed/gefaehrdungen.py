from app.db.models.gefaehrdung import Gefaehrdung

GEFAEHRDUNGEN_DATA = [
    # === Bedrohungen (BED 1 - BED 14) ===
    {'kennung': 'BED 1', 'typ': 'Bedrohung', 'beschreibung': 'Höhere Gewalt und Elementarschadensereignisse'},
    {'kennung': 'BED 2', 'typ': 'Bedrohung', 'beschreibung': 'Abhängigkeiten von Dienstleistern und Herstellern (Ausfall externer Dienstleister, unberechtigter Zugriff, versteckte Funktionen in Hard- und Software)'},
    {'kennung': 'BED 3', 'typ': 'Bedrohung', 'beschreibung': 'Ausfall von Basisinfrastrukturen mit direktem Bezug zur IT (Sekundäreffekte, z. B. Strom und TK)'},
    {'kennung': 'BED 4', 'typ': 'Bedrohung', 'beschreibung': 'Manipulation, Diebstahl, Verlust, Zerstörung von IT oder IT-relevanten Anlagen und Anlagenteilen'},
    {'kennung': 'BED 5', 'typ': 'Bedrohung', 'beschreibung': 'Beschädigung oder Zerstörung verfahrenstechnischer Komponenten, Ausrüstungen und Systeme'},
    {'kennung': 'BED 6', 'typ': 'Bedrohung', 'beschreibung': 'Terroristische Akte (physisch mit Wirkung auf die IT oder direkt IT-bezogen)'},
    {'kennung': 'BED 7', 'typ': 'Bedrohung', 'beschreibung': 'Hacking und Manipulation'},
    {'kennung': 'BED 8', 'typ': 'Bedrohung', 'beschreibung': 'Schadprogramme / Ransomware'},
    {'kennung': 'BED 9', 'typ': 'Bedrohung', 'beschreibung': 'Systemmissbrauch (Innentäter) und unbefugter Zugriff'},
    {'kennung': 'BED 10', 'typ': 'Bedrohung', 'beschreibung': 'Gezielte Störung / Verhinderung von Diensten, z. B. distributed denial of service (DDoS), gezielte Systemabstürze'},
    {'kennung': 'BED 11', 'typ': 'Bedrohung', 'beschreibung': 'Social Engineering'},
    {'kennung': 'BED 12', 'typ': 'Bedrohung', 'beschreibung': 'Identitätsmissbrauch (Phishing, Skimming, Zertifikatsfälschung)'},
    {'kennung': 'BED 13', 'typ': 'Bedrohung', 'beschreibung': 'Advanced Persistent Threat (APT)'},
    {'kennung': 'BED 14', 'typ': 'Bedrohung', 'beschreibung': 'E-Mail-Account-Übernahme / Spamming'},
    # === Schwachstellen (SWS 1 - SWS 7) ===
    {'kennung': 'SWS 1', 'typ': 'Schwachstelle', 'beschreibung': 'Organisatorische Mängel'},
    {'kennung': 'SWS 2', 'typ': 'Schwachstelle', 'beschreibung': 'Technische Schwachstellen in Software, Firmware und Hardware'},
    {'kennung': 'SWS 3', 'typ': 'Schwachstelle', 'beschreibung': 'Technisches Versagen von IT-Systemen, Anwendungen oder Netzen (sowie Verlust von gespeicherten Daten)'},
    {'kennung': 'SWS 4', 'typ': 'Schwachstelle', 'beschreibung': 'Menschliche Fehlhandlungen, menschliches Versagen'},
    {'kennung': 'SWS 5', 'typ': 'Schwachstelle', 'beschreibung': 'Infrastrukturelle Mängel (baulich, Versorgung mit Strom etc.)'},
    {'kennung': 'SWS 6', 'typ': 'Schwachstelle', 'beschreibung': 'Verwendung ungeeigneter Netze/Kommunikationsverbindungen, sonstige Schwächen in der Kommunikationsarchitektur'},
    {'kennung': 'SWS 7', 'typ': 'Schwachstelle', 'beschreibung': 'Verkopplung von Diensten (Beeinträchtigung eines Dienstes durch Störung anderer Dienste)'},
    # === Branchenspezifische Gefährdungen (GEF 1 - GEF 19) ===
    {'kennung': 'GEF 1', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit wichtiger, medizinisch relevanter Daten im Diagnose-Prozess'},
    {'kennung': 'GEF 2', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit wichtiger medizinisch relevanter Daten im Therapie-Prozess'},
    {'kennung': 'GEF 3', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit wichtiger medizinisch relevanter Daten im Pflege-Prozess'},
    {'kennung': 'GEF 4', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit wichtiger medizinisch relevanter Daten im Entlassungs-Prozess'},
    {'kennung': 'GEF 5', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit von für den Behandlungsprozess wichtiger Prozess- und Freigabeinformationen'},
    {'kennung': 'GEF 6', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit von behandlungsprozessrelevanten IT-Systemen'},
    {'kennung': 'GEF 7', 'typ': 'Gefaehrdung', 'beschreibung': 'Nichtverfügbarkeit von behandlungsrelevanten Logistikketten'},
    {'kennung': 'GEF 8', 'typ': 'Gefaehrdung', 'beschreibung': 'Inkonsistenzen in für den Behandlungsprozess relevanten Datenbeständen'},
    {'kennung': 'GEF 9', 'typ': 'Gefaehrdung', 'beschreibung': 'Inkonsistenzen bei der Übertragung von für den Behandlungsprozess relevanten Datenbeständen'},
    {'kennung': 'GEF 10', 'typ': 'Gefaehrdung', 'beschreibung': 'Manipulation von medizinisch relevanten Daten im Diagnose-Prozess'},
    {'kennung': 'GEF 11', 'typ': 'Gefaehrdung', 'beschreibung': 'Manipulation von medizinisch relevanten Daten im Therapie-Prozess'},
    {'kennung': 'GEF 12', 'typ': 'Gefaehrdung', 'beschreibung': 'Manipulation von medizinisch relevanten Daten im Pflege-Prozess'},
    {'kennung': 'GEF 13', 'typ': 'Gefaehrdung', 'beschreibung': 'Manipulation von medizinisch relevanten Daten im Entlassungs-Prozess'},
    {'kennung': 'GEF 14', 'typ': 'Gefaehrdung', 'beschreibung': 'Unterbrechung von behandlungsrelevanten Kommunikationsabläufen'},
    {'kennung': 'GEF 15', 'typ': 'Gefaehrdung', 'beschreibung': 'Vertraulichkeitsverlust bei besonders sensiblen Patienten- und Behandlungsinformationen'},
    {'kennung': 'GEF 16', 'typ': 'Gefaehrdung', 'beschreibung': 'Verlust der Datenauthentizität'},
    {'kennung': 'GEF 17', 'typ': 'Gefaehrdung', 'beschreibung': 'Fremdsteuerung/Manipulation von medizinisch relevanten IT-Systemen'},
    {'kennung': 'GEF 18', 'typ': 'Gefaehrdung', 'beschreibung': 'Fremdsteuerung/Manipulation von Medizingeräten'},
    {'kennung': 'GEF 19', 'typ': 'Gefaehrdung', 'beschreibung': 'Fremdsteuerung/Manipulation von relevanten Infrastrukturkomponenten'},
]


async def seed(session):
    for data in GEFAEHRDUNGEN_DATA:
        session.add(Gefaehrdung(**data))
