"""RF-08 - Borrar productos (con confirmación)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import dinero, mensaje, render, requiere_sesion, validar_csrf
from mvc.models.model_archivos import borrar_foto
from mvc.models.model_productos import ModelProductos

logger = logging.getLogger(__name__)


def no_encontrado() -> Any:
    return mensaje("Producto no encontrado", "El enlace no es válido o el producto ya no existe.",
                   "/admin/productos", "Regresar a productos", "error", "productos")


class BorrarProducto:

    def GET(self) -> Any:
        requiere_sesion()
        registros = ModelProductos().buscarProducto(web.input(id="").id)
        if not registros:
            return no_encontrado()
        producto = registros[0]
        producto["precio_texto"] = dinero(producto.get("precio"))
        return render.productos.borrar_producto(producto)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/productos")
        registros = ModelProductos().buscarProducto(entrada.id)
        if not registros or not ModelProductos().borrarProducto(entrada.id):
            return no_encontrado()
        borrar_foto(registros[0].get("fotografia"))
        return mensaje("Producto eliminado correctamente", "El producto ya no se muestra en el catálogo.",
                       "/admin/productos", "Regresar a productos", activo="productos")
