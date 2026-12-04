"""RF-05 - Listar productos (vista del administrador: incluye los no disponibles)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import dinero, render, requiere_sesion
from mvc.models.model_productos import ModelProductos

logger = logging.getLogger(__name__)


class ListaProductos:

    def GET(self) -> Any:
        requiere_sesion()
        buscar = web.input(q="").q.strip()
        try:
            productos, _ = ModelProductos().obtenerProductos(buscar=buscar, orden="nombre", por_pagina=500, solo_disponibles=False)
            for p in productos:
                p["precio_texto"] = dinero(p.get("precio"))
        except Exception as error:
            logger.error("ERROR 1701: %s", error)
            productos = []
        return render.productos.lista_productos(productos, buscar)
