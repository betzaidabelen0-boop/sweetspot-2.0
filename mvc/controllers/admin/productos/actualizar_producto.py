"""RF-07 - Actualizar productos (incluida su disponibilidad)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.productos.validar_producto import validar
from mvc.models.model_archivos import ErrorArchivo, borrar_foto, guardar_foto, hay_archivo
from mvc.models.model_categorias import ModelCategorias
from mvc.models.model_productos import ModelProductos

logger = logging.getLogger(__name__)


def no_encontrado() -> Any:
    return mensaje("Producto no encontrado", "El enlace no es válido o el producto ya no existe.",
                   "/admin/productos", "Regresar a productos", "error", "productos")


def formulario(producto: dict[str, Any], errores: list[str]) -> Any:
    return render.productos.form_producto(producto, ModelCategorias().obtenerCategorias(), errores, False)


class ActualizarProducto:

    def GET(self) -> Any:
        requiere_sesion()
        registros = ModelProductos().buscarProducto(web.input(id="").id)
        return formulario(registros[0], []) if registros else no_encontrado()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", fotografia={}, csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/productos")
        registros = ModelProductos().buscarProducto(entrada.id)
        if not registros:
            return no_encontrado()
        actual = registros[0]
        datos, errores = validar(entrada)
        datos["id"] = entrada.id
        datos["fotografia"] = actual.get("fotografia")
        if errores:
            return formulario(datos, errores)
        nueva = None
        try:
            if hay_archivo(entrada.fotografia):
                nueva = guardar_foto(entrada.fotografia)
                datos["fotografia"] = nueva
        except ErrorArchivo as error:
            return formulario(datos, [str(error)])
        if not ModelProductos().actualizarProducto(entrada.id, datos):
            borrar_foto(nueva)
            logger.error("ERROR 1901: no se actualizó el producto %s", entrada.id)
            return formulario(datos, ["No se pudo guardar el cambio, intente de nuevo."])
        if nueva:
            borrar_foto(actual.get("fotografia"))
        return mensaje("Producto actualizado correctamente", "El cambio ya se refleja en el catálogo.",
                       "/admin/productos", "Regresar a productos", activo="productos")
