"""RF-19 - Actualizar reservaciones (incluido su estado)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import formulario, no_encontrada
from mvc.controllers.validar_reservacion import validar
from mvc.models.model_horarios import ResultadoOperacion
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
        resultado = ModelReservaciones().actualizar_con_capacidad(entrada.id, datos)
        if resultado is not ResultadoOperacion.EXITO:
            if resultado is ResultadoOperacion.NO_ENCONTRADO:
                return no_encontrada()
            if resultado is ResultadoOperacion.CONFLICTO:
                error = "La reservación cambió mientras se procesaba. Revísela y vuelva a intentarlo."
            elif resultado is ResultadoOperacion.INVALIDO:
                if actual.get("horario_num") is None:
                    error = "No se pueden cambiar el estado, horario, fecha u horas de una reservación sin horario asociado."
                else:
                    error = "Los datos no son válidos o no se pueden aplicar a esta reservación."
            elif resultado is ResultadoOperacion.CAPACIDAD_AGOTADA:
                error = "No hay capacidad disponible en el horario para reactivar esta reservación."
            elif resultado is ResultadoOperacion.HORARIO_CERRADO:
                error = "No se puede asignar una reservación a un horario cerrado."
            elif resultado is ResultadoOperacion.CONTADOR_INCONSISTENTE:
                logger.error("ERROR 2803: contador inconsistente al actualizar reservación %s", entrada.id)
                error = "No se pudo actualizar porque la capacidad del horario requiere revisión."
            elif resultado in (ResultadoOperacion.ERROR_PARCIAL, ResultadoOperacion.ERROR_COMUNICACION):
                logger.error("ERROR 2801: resultado incierto al actualizar reservación %s (%s)",
                             entrada.id, resultado.value)
                error = "No se pudo confirmar el resultado. Verifique la reservación antes de volver a intentarlo."
            else:
                logger.error("ERROR 2802: no se actualizó la reservación %s (%s)", entrada.id, resultado.value)
                error = "No se pudo guardar el cambio, intente de nuevo."
            return formulario(datos, [error], False)
        return mensaje("Reservación actualizada correctamente", "El cambio quedó guardado.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
