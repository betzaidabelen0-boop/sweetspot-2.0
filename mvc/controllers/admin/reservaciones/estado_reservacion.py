"""RF-19 - Confirmar o rechazar una reservación con un solo clic desde su detalle."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import LIBERAN, no_encontrada
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)

PERMITIDOS = ("confirmada", "rechazada")


class EstadoReservacion:

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", estado="", csrf="")
        validar_csrf(entrada)
        actual = ModelReservaciones().buscar(entrada.id)
        if actual is None or entrada.estado not in PERMITIDOS:
            return no_encontrada()
        if not ModelReservaciones().actualizar(entrada.id, {"estado": entrada.estado}):
            logger.error("ERROR 2802: no se cambió el estado de la reservación %s", entrada.id)
            return mensaje("No se pudo guardar", "Intente de nuevo.", "/admin/reservaciones/ver?id=" + entrada.id,
                           "Regresar a la reservación", "error", "reservaciones")
        if entrada.estado in LIBERAN and actual.get("estado") not in LIBERAN:
            ModelHorarios().liberar(actual.get("horario_num"))
        texto = "confirmada" if entrada.estado == "confirmada" else "rechazada; su horario quedó libre"
        return mensaje(f"Reservación {entrada.estado}", f"La reservación de {actual['cliente_nombre']} quedó {texto}.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
