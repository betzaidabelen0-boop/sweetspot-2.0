"""RF-19 - Actualizar una reservación: el equipo solo cambia su estado y el cliente recibe un aviso por correo.

Los datos del cliente y del evento no se editan desde el panel: son lo que el cliente pidió.
"""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import CAMBIOS, LIBERAN, adornar, no_encontrada
from mvc.controllers.avisos import avisar_cliente
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


def autor(usuario: dict[str, Any]) -> str:
    """Quién hizo el cambio, tal como se ve en el historial: «Kimberly Ortega (empleado)»."""
    return f"{usuario.get('nombre') or usuario['email']} ({usuario['rol']})"


class EstadoReservacion:

    def POST(self) -> Any:
        usuario = requiere_sesion()
        entrada = web.input(id="", estado="", csrf="", avisar="", motivo="")
        motivo = " ".join(str(entrada.motivo).split())[:500]
        validar_csrf(entrada)
        actual = ModelReservaciones().buscar(entrada.id)
        if actual is None or entrada.estado not in CAMBIOS:
            return no_encontrada()
        regreso = "/admin/reservaciones/ver?id=" + entrada.id
        if entrada.estado == actual.get("estado"):
            raise web.seeother(regreso)
        if entrada.estado == "rechazada" and len(motivo) < 5:
            return mensaje("Falta el motivo", "Para rechazar una reservación escribe el motivo: el cliente lo verá en su cuenta.",
                           regreso, "Regresar a la reservación", "error", "reservaciones")

        horario = actual.get("horario_num")
        # Si vuelve a quedar activa una reservación rechazada o cancelada, su horario se ocupa de nuevo
        if actual.get("estado") in LIBERAN and entrada.estado not in LIBERAN and horario:
            if not ModelHorarios().ocupar(int(horario)):
                return mensaje("Horario ocupado", "Ese horario ya lo tomó otra reservación; no se puede reactivar.",
                               regreso, "Regresar a la reservación", "error", "reservaciones")
        if not ModelReservaciones().actualizar(entrada.id, {"estado": entrada.estado}):
            logger.error("ERROR 2802: no se cambió el estado de la reservación %s", entrada.id)
            return mensaje("No se pudo guardar", "Intente de nuevo.", regreso,
                           "Regresar a la reservación", "error", "reservaciones")
        if entrada.estado in LIBERAN and actual.get("estado") not in LIBERAN:
            ModelHorarios().liberar(horario)
        ModelReservaciones().registrar_cambio(entrada.id, actual.get("estado") or "", entrada.estado,
                                              autor(usuario), motivo)

        texto = f"La reservación de {actual['cliente_nombre']} quedó {entrada.estado}."
        if entrada.estado in LIBERAN:
            texto += " Su horario quedó libre."
        if entrada.avisar and avisar_cliente(adornar(actual), entrada.estado, motivo):
            texto += f" Se envió un aviso a {actual['cliente_correo']}."
        elif entrada.avisar:
            texto += " No se envió correo: el cliente no dejó correo o el envío no está configurado."
        return mensaje(f"Reservación {entrada.estado}", texto, regreso, "Ver la reservación", activo="reservaciones")
