from nicegui import ui
from sqlalchemy import select
from app.components.layout import page_layout
from app.db.engine import async_session
from app.db.models.gefaehrdung import Gefaehrdung
from app.utils.constants import GEFAEHRDUNG_TYPEN

TYP_COLORS = {'Bedrohung': 'red', 'Schwachstelle': 'orange', 'Gefaehrdung': 'purple'}


@ui.page('/gefaehrdungen')
async def gefaehrdungen_page():
    detail_drawer = ui.right_drawer(value=False).classes('detail-drawer w-[650px]')

    content = page_layout('Gef\u00e4hrdungskatalog', current_path='/gefaehrdungen')

    # Load data
    async with async_session() as session:
        result = await session.execute(
            select(Gefaehrdung).order_by(Gefaehrdung.kennung)
        )
        gefaehrdungen = result.scalars().all()

    rows = []
    for g in gefaehrdungen:
        rows.append({
            'id': g.id,
            'kennung': g.kennung,
            'typ': g.typ,
            'beschreibung': g.beschreibung,
        })

    with content:
        # Stats badges
        with ui.row().classes('gap-3'):
            for typ_key, (label, color) in GEFAEHRDUNG_TYPEN.items():
                count = sum(1 for r in rows if r['typ'] == typ_key)
                if count > 0:
                    ui.badge(f'{label}: {count}', color=color).classes('px-3 py-1')

        # AG-Grid table
        grid = ui.aggrid({
            'columnDefs': [
                {
                    'headerName': 'Kennung',
                    'field': 'kennung',
                    'width': 110,
                    'sort': 'asc',
                    'cellStyle': {'fontWeight': '700'},
                },
                {
                    'headerName': 'Typ',
                    'field': 'typ',
                    'width': 140,
                    'cellClassRules': {
                        'text-red-700 font-bold': "x === 'Bedrohung'",
                        'text-orange-700 font-bold': "x === 'Schwachstelle'",
                        'text-purple-700 font-bold': "x === 'Gefaehrdung'",
                    },
                },
                {
                    'headerName': 'Beschreibung',
                    'field': 'beschreibung',
                    'flex': 1,
                    'tooltipField': 'beschreibung',
                },
            ],
            'defaultColDef': {
                'sortable': True,
                'filter': True,
                'resizable': True,
                'floatingFilter': True,
            },
            'rowData': rows,
            'pagination': True,
            'paginationPageSize': 30,
            'paginationPageSizeSelector': [20, 30, 50],
            'animateRows': True,
            'tooltipShowDelay': 300,
            'rowSelection': 'single',
        }, auto_size_columns=False).classes('w-full').style('height: 800px')

    async def show_detail(e):
        row = e.args['data']
        color = TYP_COLORS.get(row['typ'], 'grey')
        with detail_drawer:
            detail_drawer.clear()
            with ui.column().classes('p-4 gap-3'):
                with ui.row().classes('items-center gap-2'):
                    ui.badge(row['kennung'], color=color).classes('text-sm px-2')
                    ui.label(row['typ']).classes('detail-title')
                ui.separator()
                ui.label('Beschreibung').classes('detail-label')
                ui.label(row['beschreibung']).classes('detail-text')
                ui.button('Schlie\u00dfen', icon='close', on_click=lambda: detail_drawer.set_value(False)).props(
                    'flat dense color=primary'
                ).classes('mt-4')
        detail_drawer.set_value(True)

    grid.on('cellDoubleClicked', show_detail)
