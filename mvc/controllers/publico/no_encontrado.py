"""Página 404 con el diseño del sitio."""
from typing import Any

import web

render = web.template.render('mvc/views/publico', base='template')


def pagina_no_encontrada() -> Any:
    return web.notfound(str(render.no_encontrado("Página no encontrada", "/", "Volver al inicio")))  # type: ignore[attr-defined]
