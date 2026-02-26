from app.db.models.schutzziel import Schutzziel

SCHUTZZIELE_DATA = [
    {
        'code': 'PS',
        'name': 'Patientensicherheit',
        'description': (
            'Schutz der Patienten vor zusätzlichen Risiken durch IT-gestützte Verfahren '
            'und Prozesse in der medizinischen Versorgung.'
        ),
    },
    {
        'code': 'BE',
        'name': 'Behandlungseffektivität',
        'description': (
            'Sicherstellung der Wirksamkeit der medizinischen Behandlung durch '
            'Verfügbarkeit und Korrektheit der benötigten Informationen und Systeme.'
        ),
    },
    {
        'code': 'V',
        'name': 'Verfügbarkeit',
        'description': (
            'Dienste, Funktionen und Informationen stehen zeitgerecht zur Verfügung '
            'und sind bei Bedarf nutzbar.'
        ),
    },
    {
        'code': 'I',
        'name': 'Integrität',
        'description': (
            'Unversehrtheit, Vollständigkeit und Korrektheit von Informationen '
            'und korrekte Funktionsweise von Systemen.'
        ),
    },
    {
        'code': 'AU',
        'name': 'Authentizität',
        'description': (
            'Echtheit und Glaubwürdigkeit von Informationen und Identitäten. '
            'Informationen können ihrem Ursprung zugeordnet werden.'
        ),
    },
    {
        'code': 'A',
        'name': 'Vertraulichkeit',
        'description': (
            'Informationen sind nur befugten und autorisierten Personen, '
            'Entitäten oder Prozessen zugänglich.'
        ),
    },
]


async def seed(session):
    for data in SCHUTZZIELE_DATA:
        session.add(Schutzziel(**data))
