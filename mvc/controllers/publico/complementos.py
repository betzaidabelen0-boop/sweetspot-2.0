"""Complementos opcionales para la mesa (se guardan en una cookie)."""
from typing import Any

import web

render = web.template.render('mvc/views/publico/', base='template')

COMPLEMENTOS = [
    {'id': 'frascos', 'nombre': 'Frascos de vidrio', 'descripcion': 'Para servir dulces a granel.', 'precio': 350},
    {'id': 'charolas', 'nombre': 'Charolas y bases', 'descripcion': 'Pedestales y charolas decorativas.', 'precio': 450},
    {'id': 'letrero', 'nombre': 'Letrero personalizado', 'descripcion': 'Con el nombre o tema del evento.', 'precio': 300},
    {'id': 'bolsitas', 'nombre': 'Bolsitas para llevar', 'descripcion': 'Para que tus invitados se lleven dulces.', 'precio': 250},
    {'id': 'globos', 'nombre': 'Globos y flores', 'descripcion': 'Decoración que acompaña la mesa.', 'precio': 500},
    {'id': 'mantel', 'nombre': 'Mantel y cubremesa', 'descripcion': 'En el color de tu estilo.', 'precio': 200},
]
IDS_VALIDOS = {c['id'] for c in COMPLEMENTOS}


def elegidos() -> list[str]:
    """Lee de la cookie los complementos ya seleccionados."""
    valor = web.cookies().get('complementos', '')
    return [x for x in valor.split('-') if x in IDS_VALIDOS]


class Complementos:

    def GET(self) -> Any:
        return render.complementos(COMPLEMENTOS, elegidos())  # type: ignore[attr-defined]

    def POST(self) -> Any:
        datos = web.input(complemento=[])
        seleccion = [i for i in datos.complemento if i in IDS_VALIDOS]
        web.setcookie('complementos', '-'.join(seleccion), 60 * 60 * 24 * 7, path="/", httponly=True, samesite="Lax")
        raise web.seeother('/agendamiento')
