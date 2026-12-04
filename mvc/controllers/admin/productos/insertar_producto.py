"""RF-06 - Agregar productos."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.productos.validar_producto import validar
from mvc.models.model_archivos import ErrorArchivo, borrar_foto, guardar_foto, hay_archivo
from mvc.models.model_categorias import ModelCategorias
from mvc.models.model_productos import ModelProductos

logger = logging.getLogger(__name__)


def formulario(producto: dict[str, Any], errores: list[str]) -> Any:
    return render.productos.form_producto(producto, ModelCategorias().obtenerCategorias(), errores, True)


class InsertarProducto:

    def GET(self) -> Any:
        requiere_sesion()
        return formulario({"id": "", "disponible": True, "pedido_minimo": 20, "anticipacion_dias": 0}, [])

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(fotografia={}, csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/productos")
        datos, errores = validar(entrada)
        datos["id"] = ""
        if errores:
            return formulario(datos, errores)
        ruta = None
        try:
            if hay_archivo(entrada.fotografia):
                ruta = guardar_foto(entrada.fotografia)
                datos["fotografia"] = ruta
        except ErrorArchivo as error:
            return formulario(datos, [str(error)])
        if not ModelProductos().insertarProducto(datos):
            borrar_foto(ruta)
            logger.error("ERROR 1801: no se insertó el producto %s", datos["nombre"])
            return formulario(datos, ["No se pudo guardar el producto, intente de nuevo."])
        return mensaje("Producto insertado correctamente", f"{datos['nombre']} ya forma parte del catálogo.",
                       "/admin/productos", "Regresar a productos", activo="productos")
