from nicegui import ui
from sqlalchemy import select
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.kdl_prozess import KdlProzess

VERFUEGBARKEIT_COLORS = {
    'sehr_hoch': 'red',
    'hoch': 'orange',
    'normal': 'green',
}
VERFUEGBARKEIT_LABELS = {
    'sehr_hoch': 'Sehr hoch',
    'hoch': 'Hoch',
    'normal': 'Normal',
}


@ui.page('/kdl-prozesse')
async def kdl_prozesse_page():
    content = page_layout('kDL-Prozesse', current_path='/kdl-prozesse')

    async with async_session() as session:
        result = await session.execute(select(KdlProzess).order_by(KdlProzess.id))
        prozesse = result.scalars().all()

    with content:
        ui.label(
            'Kritische Dienstleistungen (kDL) der medizinischen Versorgung gem. B3S V1.3.1'
        ).classes('text-sm').style('color: var(--dk-muted)')

        with ui.row().classes('w-full gap-4 flex-wrap'):
            for p in prozesse:
                color = VERFUEGBARKEIT_COLORS.get(p.verfuegbarkeitsanforderung, 'grey')
                label = VERFUEGBARKEIT_LABELS.get(p.verfuegbarkeitsanforderung, '?')

                with ui.card().classes('w-full p-5').style('max-width: 806px'):
                    with ui.row().classes('items-center gap-3 mb-2'):
                        ui.icon('account_tree', size='sm').style('color: var(--dk-primary)')
                        ui.label(p.name).classes('font-bold text-base')
                        ui.space()
                        ui.badge(f'Verf\u00fcgbarkeit: {label}', color=color).classes('px-2')

                    if p.beschreibung:
                        ui.label(p.beschreibung).classes('text-sm mb-2').style('color: var(--dk-text); line-height: 1.5')

                    if p.begruendung:
                        ui.separator()
                        ui.label('Begr\u00fcndung').classes('detail-label mt-2')
                        ui.label(p.begruendung).classes('text-sm').style('color: var(--dk-muted); line-height: 1.4')
