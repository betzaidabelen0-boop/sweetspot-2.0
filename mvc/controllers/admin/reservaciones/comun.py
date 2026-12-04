"""Utilidades del módulo de reservaciones (RF-17 a RF-20)."""
from typing import Any

from mvc.controllers.admin.base import dinero, fecha_corta, mensaje, render
from mvc.controllers.validar_reservacion import ESTILOS, TIPOS_ESPACIO, TIPOS_EVENTO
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
    opciones = {"tipos": TIPOS_EVENTO, "estilos": ESTILOS, "espacios": TIPOS_ESPACIO, "estados": ESTADOS,
                "paquetes": ModelPaquetes().listar()}
    return render.reservaciones.form_reservacion(reservacion, opciones, errores, nuevo)
