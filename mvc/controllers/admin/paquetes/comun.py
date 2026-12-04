"""Validaciones y utilidades compartidas del módulo de paquetes (RF-09 a RF-12)."""
from typing import Any

from mvc.controllers.admin.base import dinero, mensaje, numero, render, texto
from mvc.models.model_productos import ModelProductos


def no_encontrado() -> Any:
    return mensaje("Paquete no encontrado", "El enlace no es válido o el paquete ya no existe.",
                   "/admin/paquetes", "Regresar a paquetes", "error", "paquetes")


def validar(entrada: Any) -> tuple[dict[str, Any], list[tuple[str, int]], list[str]]:
    errores: list[str] = []
    precio = numero(texto(entrada, "precio"))
    invitados = numero(texto(entrada, "invitados_recomendados"), entero=True) if texto(entrada, "invitados_recomendados") else None
    piezas = numero(texto(entrada, "piezas_por_invitado"), entero=True) if texto(entrada, "piezas_por_invitado") else None
    datos: dict[str, Any] = {
        "nombre": texto(entrada, "nombre"),
        "descripcion": texto(entrada, "descripcion") or None,
        "precio": precio,
        "invitados_recomendados": invitados,
        "piezas_por_invitado": piezas,
        "disponible": texto(entrada, "disponible") != "no",
    }
    if not datos["nombre"]:
        errores.append("El nombre es obligatorio.")
    if precio is None:
        errores.append("El precio es obligatorio.")
    elif precio < 0:
        errores.append("El precio debe ser mayor o igual a cero.")
    if texto(entrada, "invitados_recomendados") and (invitados is None or invitados < 1):
        errores.append("Los invitados recomendados deben ser un número mayor a cero.")
    if texto(entrada, "piezas_por_invitado") and (piezas is None or piezas < 1):
        errores.append("Las piezas por invitado deben ser un número mayor a cero.")
    composicion: list[tuple[str, int]] = []
    for id_producto, cantidad in zip(entrada.producto_id, entrada.cantidad):
        n = numero(str(cantidad), entero=True)
        if id_producto and n and n > 0:
            composicion.append((str(id_producto), int(n)))
    return datos, composicion, errores


def formulario(paquete: dict[str, Any], errores: list[str], nuevo: bool) -> Any:
    productos = ModelProductos().listarTodos()
    precios = {p["id"]: float(p.get("precio") or 0) for p in productos}
    filas = paquete.get("productos") or []
    for fila in filas:
        fila.setdefault("precio", precios.get(fila["producto_id"], 0))
        fila["importe_texto"] = dinero(fila["precio"] * fila["cantidad"])
    paquete["productos"] = filas
    return render.paquetes.form_paquete(paquete, productos, errores, nuevo)
