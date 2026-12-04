"""RF-12 - Borrar paquetes (las reservaciones se conservan con paquete_id en NULL)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import dinero, mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.paquetes.comun import no_encontrado
from mvc.models.model_archivos import borrar_foto
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)


class BorrarPaquete:

    def GET(self) -> Any:
        requiere_sesion()
        paquete = ModelPaquetes().buscar(web.input(id="").id)
        if paquete is None:
            return no_encontrado()
        paquete["precio_texto"] = dinero(paquete.get("precio"))
        return render.paquetes.borrar_paquete(paquete)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/paquetes")
        paquete = ModelPaquetes().buscar(entrada.id)
        if paquete is None or not ModelPaquetes().borrar(entrada.id):
            return no_encontrado()
        borrar_foto(paquete.get("fotografia"))
        return mensaje("Paquete eliminado correctamente",
                       "Las reservaciones que lo usaban se conservan sin paquete asignado.",
                       "/admin/paquetes", "Regresar a paquetes", activo="paquetes")
