"""RF-19 - Actualizar reservaciones (incluido su estado)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import LIBERAN, formulario, no_encontrada
from mvc.controllers.validar_reservacion import validar
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class ActualizarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        return formulario(reservacion, [], False) if reservacion else no_encontrada()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")
        actual = ModelReservaciones().buscar(entrada.id)
        if actual is None:
            return no_encontrada()
        datos, errores = validar(entrada, con_estado=True)
        datos["id"] = entrada.id
        if errores:
            return formulario(datos, errores, False)
        if not ModelReservaciones().actualizar(entrada.id, datos):
            logger.error("ERROR 2801: no se actualizó la reservación %s", entrada.id)
            return formulario(datos, ["No se pudo guardar el cambio, intente de nuevo."], False)
        # Si se cancela o rechaza, el horario que ocupaba vuelve a quedar libre
        if datos["estado"] in LIBERAN and actual.get("estado") not in LIBERAN:
            ModelHorarios().liberar(actual.get("horario_num"))
        return mensaje("Reservación actualizada correctamente", "El cambio quedó guardado.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
