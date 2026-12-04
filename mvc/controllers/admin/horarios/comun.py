"""Validaciones compartidas del módulo de horarios (RF-13 a RF-16)."""
from typing import Any

from mvc.controllers.admin.base import fecha_valida, hora_valida, mensaje, numero, texto
from mvc.models.model_horarios import ESTADOS


def no_encontrado() -> Any:
    return mensaje("Horario no encontrado", "El enlace no es válido o el horario ya no existe.",
                   "/admin/horarios", "Regresar a horarios", "error", "horarios")


def validar(entrada: Any) -> tuple[dict[str, Any], list[str]]:
    errores: list[str] = []
    capacidad = numero(texto(entrada, "capacidad_maxima") or "1", entero=True)
    pedidos = numero(texto(entrada, "pedidos_actuales") or "0", entero=True)
    datos: dict[str, Any] = {
        "fecha": texto(entrada, "fecha"),
        "hora_inicio": texto(entrada, "hora_inicio")[:5],
        "hora_fin": texto(entrada, "hora_fin")[:5],
        "capacidad_maxima": capacidad,
        "pedidos_actuales": pedidos,
        "estado": texto(entrada, "estado") or "disponible",
    }
    if not fecha_valida(datos["fecha"]):
        errores.append("La fecha es obligatoria.")
    if not hora_valida(datos["hora_inicio"]):
        errores.append("La hora de inicio es obligatoria.")
    if not hora_valida(datos["hora_fin"]):
        errores.append("La hora de fin es obligatoria.")
    elif hora_valida(datos["hora_inicio"]) and datos["hora_fin"] <= datos["hora_inicio"]:
        errores.append("La hora de fin debe ser posterior a la de inicio.")
    if capacidad is None or capacidad < 1:
        errores.append("La capacidad máxima debe ser al menos 1.")
    if pedidos is None or pedidos < 0:
        errores.append("Los pedidos actuales deben ser cero o más.")
    if datos["estado"] not in ESTADOS:
        errores.append("El estado no es válido.")
    if not errores and datos["estado"] == "disponible" and pedidos >= capacidad:  # type: ignore[operator]
        datos["estado"] = "lleno"
    return datos, errores
