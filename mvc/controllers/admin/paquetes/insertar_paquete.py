"""RF-10 - Agregar paquetes."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.paquetes.comun import formulario, validar
from mvc.models.model_archivos import ErrorArchivo, borrar_foto, guardar_foto, hay_archivo
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)


class InsertarPaquete:

    def GET(self) -> Any:
        requiere_sesion()
        return formulario({"id": "", "disponible": True, "productos": []}, [], True)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(fotografia={}, producto_id=[], cantidad=[], csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/paquetes")
        datos, composicion, errores = validar(entrada)
        datos["id"] = ""
        datos["productos"] = [{"producto_id": i, "cantidad": c} for i, c in composicion]
        if errores:
            return formulario(datos, errores, True)
        ruta = None
        try:
            if hay_archivo(entrada.fotografia):
                ruta = guardar_foto(entrada.fotografia)
                datos["fotografia"] = ruta
        except ErrorArchivo as error:
            return formulario(datos, [str(error)], True)
        if not ModelPaquetes().insertar(datos, composicion):
            borrar_foto(ruta)
            logger.error("ERROR 2101: no se insertó el paquete %s", datos["nombre"])
            return formulario(datos, ["No se pudo guardar el paquete, intente de nuevo."], True)
        return mensaje("Paquete insertado correctamente", f"El paquete {datos['nombre']} ya aparece en la lista.",
                       "/admin/paquetes", "Regresar a paquetes", activo="paquetes")
