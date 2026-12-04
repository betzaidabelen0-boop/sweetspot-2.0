"""RF-20 - Borrar reservaciones (con confirmación)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import adornar, no_encontrada
from mvc.models.model_horarios import ResultadoOperacion
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class BorrarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        return render.reservaciones.borrar_reservacion(adornar(reservacion)) if reservacion else no_encontrada()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")
        reservacion = ModelReservaciones().buscar(entrada.id)
        if reservacion is None:
            return no_encontrada()
        resultado = ModelReservaciones().eliminar_con_capacidad(entrada.id)
        if resultado is not ResultadoOperacion.EXITO:
            if resultado is ResultadoOperacion.NO_ENCONTRADO:
                return no_encontrada()
            if resultado is ResultadoOperacion.INVALIDO:
                if reservacion.get("horario_num") is not None:
                    logger.error("ERROR 2904: solicitud de borrado inválida para reservación %s", entrada.id)
                    return mensaje("No se pudo eliminar la reservación",
                                   "La solicitud no es válida; revise la reservación e inténtelo de nuevo.",
                                   "/admin/reservaciones", "Regresar a reservaciones", "error", "reservaciones")
                return mensaje(
                    "No se pudo eliminar la reservación",
                    "La reservación no tiene un horario asociado y requiere revisión antes de eliminarse.",
                    "/admin/reservaciones", "Regresar a reservaciones", "error", "reservaciones",
                )
            if resultado is ResultadoOperacion.CONFLICTO:
                error = "La reservación cambió mientras se procesaba. Revísela y vuelva a intentarlo."
            elif resultado is ResultadoOperacion.CONTADOR_INCONSISTENTE:
                logger.error("ERROR 2901: contador inconsistente al eliminar reservación %s", entrada.id)
                error = "No se pudo confirmar la liberación de capacidad; la operación requiere revisión."
            elif resultado in (ResultadoOperacion.ERROR_PARCIAL, ResultadoOperacion.ERROR_COMUNICACION):
                logger.error("ERROR 2902: resultado incierto al eliminar reservación %s (%s)",
                             entrada.id, resultado.value)
                error = "No se pudo confirmar el resultado. Verifique la reservación y la capacidad antes de volver a intentarlo."
            else:
                logger.error("ERROR 2903: no se eliminó la reservación %s (%s)", entrada.id, resultado.value)
                error = "No se pudo eliminar la reservación, intente de nuevo."
            return mensaje("No se pudo eliminar la reservación", error,
                           "/admin/reservaciones", "Regresar a reservaciones", "error", "reservaciones")
        return mensaje("Reservación eliminada correctamente", "La reservación ya no aparece en la lista.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
