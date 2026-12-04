"""Registrar una reservación desde el panel (pedido por teléfono o en persona)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import formulario
from mvc.controllers.validar_reservacion import validar
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class InsertarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        return formulario({"id": "", "estado": "pendiente", "fecha_evento": web.input(fecha="").fecha}, [], True)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")
        datos, errores = validar(entrada, con_estado=True)
        datos["id"] = ""
        if errores:
            return formulario(datos, errores, True)
        if ModelReservaciones().insertar(datos) is None:
            logger.error("ERROR 2701: no se insertó la reservación de %s", datos["cliente_nombre"])
            return formulario(datos, ["No se pudo guardar la reservación, intente de nuevo."], True)
        return mensaje("Reservación insertada correctamente", f"Evento de {datos['cliente_nombre']} el {datos['fecha_evento']}.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
