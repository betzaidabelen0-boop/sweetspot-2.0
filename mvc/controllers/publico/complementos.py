import web

# IMPORTANTE: copia esta línea igual a la que tengas en carrito.py
# (si allá usas otra ruta o base, ponla igual aquí)
render = web.template.render('mvc/views/publico/', base='template')

# Por ahora los complementos viven en una lista. Cambia nombres y precios a tu gusto.
COMPLEMENTOS = [
    {'id': 'frascos',   'nombre': 'Frascos de vidrio',        'descripcion': 'Para servir dulces a granel.',          'precio': 350},
    {'id': 'charolas',  'nombre': 'Charolas y bases',         'descripcion': 'Pedestales y charolas decorativas.',    'precio': 450},
    {'id': 'letrero',   'nombre': 'Letrero personalizado',    'descripcion': 'Con el nombre o tema del evento.',      'precio': 300},
    {'id': 'bolsitas',  'nombre': 'Bolsitas para llevar',     'descripcion': 'Para que tus invitados se lleven dulces.', 'precio': 250},
    {'id': 'globos',    'nombre': 'Globos y flores',          'descripcion': 'Decoración que acompaña la mesa.',      'precio': 500},
    {'id': 'mantel',    'nombre': 'Mantel y cubremesa',       'descripcion': 'En el color de tu estilo.',             'precio': 200},
]

def _elegidos():
    """Lee de la cookie los complementos ya seleccionados."""
    valor = web.cookies().get('complementos', '')
    return [x for x in valor.split(',') if x]


class Complementos:
    def GET(self):
        return render.complementos(COMPLEMENTOS, _elegidos())

    def POST(self):
        datos = web.input(complemento=[])
        ids_validos = {c['id'] for c in COMPLEMENTOS}
        elegidos = [i for i in datos.complemento if i in ids_validos]
        web.setcookie('complementos', ','.join(elegidos), 60 * 60 * 24 * 7)
        raise web.seeother('/carrito')