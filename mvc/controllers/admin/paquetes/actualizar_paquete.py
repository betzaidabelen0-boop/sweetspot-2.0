"""RF-11 - Actualizar paquetes (incluida su disponibilidad)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.paquetes.comun import formulario, no_encontrado, validar
from mvc.models.model_archivos import ErrorArchivo, borrar_foto, guardar_foto, hay_archivo
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)


class ActualizarPaquete:

    def GET(self) -> Any:
        requiere_sesion()
        paquete = ModelPaquetes().buscar(web.input(id="").id)
        return formulario(paquete, [], False) if paquete else no_encontrado()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", fotografia={}, producto_id=[], cantidad=[], csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/paquetes")
        actual = ModelPaquetes().buscar(entrada.id)
        if actual is None:
            return no_encontrado()
        datos, composicion, errores = validar(entrada)
        datos["id"] = entrada.id
        datos["fotografia"] = actual.get("fotografia")
        datos["productos"] = [{"producto_id": i, "cantidad": c} for i, c in composicion]
        if errores:
            return formulario(datos, errores, False)
        nueva = None
        try:
            if hay_archivo(entrada.fotografia):
                nueva = guardar_foto(entrada.fotografia)
                datos["fotografia"] = nueva
        except ErrorArchivo as error:
            return formulario(datos, [str(error)], False)
        if not ModelPaquetes().actualizar(entrada.id, datos, composicion):
            borrar_foto(nueva)
            logger.error("ERROR 2201: no se actualizó el paquete %s", entrada.id)
            return formulario(datos, ["No se pudo guardar el cambio, intente de nuevo."], False)
        if nueva:
            borrar_foto(actual.get("fotografia"))
        return mensaje("Paquete actualizado correctamente", "El cambio ya se refleja en la lista de paquetes.",
                       "/admin/paquetes", "Regresar a paquetes", activo="paquetes")
