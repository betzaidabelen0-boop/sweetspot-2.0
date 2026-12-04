"""Utilidades del módulo de reservaciones (RF-17 a RF-20)."""
from typing import Any

from mvc.controllers.admin.base import dinero, fecha_corta, mensaje, render
from mvc.controllers.validar_reservacion import ESTILOS, TIPOS_ESPACIO, TIPOS_EVENTO
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_paquetes import ModelPaquetes
from mvc.models.model_reservaciones import ESTADOS

LIBERAN = ("cancelada", "rechazada")


def no_encontrada() -> Any:
    return mensaje("Reservación no encontrada", "El enlace no es válido o la reservación ya no existe.",
                   "/admin/reservaciones", "Regresar a reservaciones", "error", "reservaciones")


def adornar(r: dict[str, Any]) -> dict[str, Any]:
    r["fecha_texto"] = fecha_corta(r.get("fecha_evento"))
    r["total_texto"] = dinero(r.get("total_estimado"))
    return r


def formulario(reservacion: dict[str, Any], errores: list[str], nuevo: bool) -> Any:
    horarios = []
    if nuevo:
        horarios = [
            horario for horario in ModelHorarios().listar(solo_disponibles=True)
            if horario.get("estado") == "disponible"
            and _capacidad_disponible(horario)
        ]
    opciones = {"tipos": TIPOS_EVENTO, "estilos": ESTILOS, "espacios": TIPOS_ESPACIO, "estados": ESTADOS,
                "paquetes": ModelPaquetes().listar(), "horarios": horarios}
    return render.reservaciones.form_reservacion(reservacion, opciones, errores, nuevo)


def _capacidad_disponible(horario: dict[str, Any]) -> bool:
    try:
        pedidos = int(horario["pedidos_actuales"])
        capacidad = int(horario["capacidad_maxima"])
    except (KeyError, TypeError, ValueError):
        return False
    return 0 <= pedidos < capacidad
