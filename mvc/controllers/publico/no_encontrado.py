"""Página 404 con el diseño del sitio."""
from typing import Any

import web
from mvc.controllers.publico.vista import render



def pagina_no_encontrada() -> Any:
    return web.notfound(str(render.no_encontrado("Página no encontrada", "/", "Volver al inicio")))  # type: ignore[attr-defined]
