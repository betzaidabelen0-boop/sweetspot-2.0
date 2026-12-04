"""Detalle de un producto en el panel."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import dinero, mensaje, render, requiere_sesion
from mvc.models.model_productos import ModelProductos

logger = logging.getLogger(__name__)


def no_encontrado() -> Any:
    return mensaje("Producto no encontrado", "El enlace no es válido o el producto ya no existe.",
                   "/admin/productos", "Regresar a productos", "error", "productos")


class VerProducto:

    def GET(self) -> Any:
        requiere_sesion()
        registros = ModelProductos().buscarProducto(web.input(id="").id)
        if not registros:
            return no_encontrado()
        producto = registros[0]
        producto["precio_texto"] = dinero(producto.get("precio"))
        return render.productos.ver_producto(producto)
