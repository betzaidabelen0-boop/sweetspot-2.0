"""Validaciones del formulario de productos (RF-06 y RF-07)."""
from typing import Any

from mvc.controllers.admin.base import numero, texto
from mvc.models.model_base import validar_hash


def validar(entrada: Any) -> tuple[dict[str, Any], list[str]]:
    errores: list[str] = []
    precio = numero(texto(entrada, "precio"))
    minimo = numero(texto(entrada, "pedido_minimo") or "1", entero=True)
    capacidad = numero(texto(entrada, "capacidad_diaria"), entero=True) if texto(entrada, "capacidad_diaria") else None
    anticipacion = numero(texto(entrada, "anticipacion_dias") or "0", entero=True)
    datos: dict[str, Any] = {
        "nombre": texto(entrada, "nombre"),
        "categoria_id": texto(entrada, "categoria_id"),
        "precio": precio,
        "descripcion": texto(entrada, "descripcion") or None,
        "sabores": texto(entrada, "sabores") or None,
        "ingredientes": texto(entrada, "ingredientes") or None,
        "medidas_cantidad": texto(entrada, "medidas_cantidad") or None,
        "pedido_minimo": minimo,
        "capacidad_diaria": capacidad,
        "anticipacion_dias": anticipacion,
        "disponible": texto(entrada, "disponible") != "no",
    }
    if not datos["nombre"]:
        errores.append("El nombre es obligatorio.")
    if validar_hash(datos["categoria_id"]) is None:
        errores.append("Seleccione una categoría.")
    if precio is None:
        errores.append("El precio es obligatorio.")
    elif precio < 0:
        errores.append("El precio debe ser mayor o igual a cero.")
    if minimo is None or minimo < 1:
        errores.append("El pedido mínimo debe ser al menos 1 pieza.")
    if texto(entrada, "capacidad_diaria") and (capacidad is None or capacidad < 0):
        errores.append("La capacidad diaria debe ser un número entero.")
    if anticipacion is None or anticipacion < 0:
        errores.append("Los días de anticipación deben ser cero o más.")
    return datos, errores
