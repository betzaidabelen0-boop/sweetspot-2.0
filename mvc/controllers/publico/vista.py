"""Render único de las páginas públicas: el menú muestra «Entrar» o el nombre del cliente con sesión."""
import os

import web

from mvc.controllers.clientes.sesion import cliente_actual

ESTATICOS = ("static/css/base.css", "static/css/componentes.css", "static/css/publico.css", "static/js/password.js")


def version_estaticos() -> str:
    """Número que cambia cuando se modifica un CSS o JS: va en la URL (?v=…) para que el navegador
    descargue el archivo nuevo en vez de usar el que guardó en caché."""
    try:
        return str(int(max(os.path.getmtime(ruta) for ruta in ESTATICOS)))
    except OSError:
        return "1"


render = web.template.render('mvc/views/publico', base='template',
                             globals={"cliente_actual": cliente_actual, "version": version_estaticos})
