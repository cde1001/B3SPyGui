from app.db.models.kdl_prozess import KdlProzess

KDL_PROZESSE_DATA = [
    {
        'name': 'Aufnahme eines Patienten',
        'beschreibung': (
            'Aufnahme und Identifikation des Patienten, Erfassung der Stammdaten, '
            'Versicherungsprüfung, Zuweisung von Bett/Station.'
        ),
        'verfuegbarkeitsanforderung': 'sehr_hoch',
        'begruendung': (
            'Ohne funktionierende Aufnahmeprozesse können Patienten nicht identifiziert '
            'und dem Behandlungsprozess zugeführt werden.'
        ),
    },
    {
        'name': 'Diagnostik',
        'beschreibung': (
            'Durchführung diagnostischer Maßnahmen wie Laboruntersuchungen, '
            'bildgebende Verfahren, Funktionsdiagnostik und klinische Untersuchungen.'
        ),
        'verfuegbarkeitsanforderung': 'sehr_hoch',
        'begruendung': (
            'Diagnostische Ergebnisse sind die Grundlage für Therapieentscheidungen. '
            'Verzögerungen können die Patientensicherheit gefährden.'
        ),
    },
    {
        'name': 'Therapie',
        'beschreibung': (
            'Durchführung therapeutischer Maßnahmen einschließlich Medikation, '
            'operative Eingriffe, interventionelle Verfahren und konservative Therapien.'
        ),
        'verfuegbarkeitsanforderung': 'sehr_hoch',
        'begruendung': (
            'Therapiemaßnahmen sind unmittelbar patientensicherheitsrelevant. '
            'Ausfälle können lebensbedrohliche Folgen haben.'
        ),
    },
    {
        'name': 'Pflege',
        'beschreibung': (
            'Pflegerische Versorgung der Patienten einschließlich Pflegedokumentation, '
            'Medikamentengabe, Vitalzeichenüberwachung und Grundpflege.'
        ),
        'verfuegbarkeitsanforderung': 'hoch',
        'begruendung': (
            'Die pflegerische Versorgung ist wesentlicher Bestandteil der stationären '
            'Behandlung und direkt relevant für die Patientensicherheit.'
        ),
    },
    {
        'name': 'Entlassung / Verlegung eines Patienten',
        'beschreibung': (
            'Entlassung oder Verlegung des Patienten, Erstellung des Entlassbriefs, '
            'Übermittlung an weiterbehandelnde Einrichtungen und Abrechnung.'
        ),
        'verfuegbarkeitsanforderung': 'hoch',
        'begruendung': (
            'Verzögerungen bei der Entlassung blockieren Kapazitäten. '
            'Fehlende Informationsübermittlung gefährdet die Weiterbehandlung.'
        ),
    },
]


async def seed(session):
    for data in KDL_PROZESSE_DATA:
        session.add(KdlProzess(**data))
