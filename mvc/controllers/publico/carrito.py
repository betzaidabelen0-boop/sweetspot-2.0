"""Carrito del cliente: productos, paquete y complementos guardados en cookies."""
import json
import logging
from typing import Any

import web

from mvc.controllers.publico import complementos as personalizacion
from mvc.models.model_base import validar_hash
from mvc.models.model_paquetes import ModelPaquetes
from mvc.models.model_productos import ModelProductos
from mvc.controllers.publico.vista import render
from mvc.controllers.clientes.sesion import requiere_cliente

logger = logging.getLogger(__name__)


MONTAJE = 1200
MINIMO = 20
SEMANA = 60 * 60 * 24 * 7


def leer() -> dict[str, int]:
    """Lee la cookie del carrito y descarta todo lo que no tenga una firma válida."""
    try:
        carrito = json.loads(web.cookies().get("carrito", "{}"))
    except ValueError:
        return {}
    if not isinstance(carrito, dict):
        return {}
    return {k: int(v) for k, v in carrito.items() if validar_hash(k) is not None and isinstance(v, int) and 0 < v < 100000}


def guardar(carrito: dict[str, int]) -> None:
    web.setcookie("carrito", json.dumps(carrito), SEMANA, path="/", httponly=True, samesite="Lax")


def paquete_elegido() -> str:
    valor = web.cookies().get("paquete", "")
    return valor if validar_hash(valor) is not None else ""


def vaciar() -> None:
    for nombre in ("carrito", "paquete", "complementos"):
        web.setcookie(nombre, "", -1, path="/")


def dinero(n: float) -> str:
    return f"{n:,.0f}" if n == int(n) else f"{n:,.2f}"


def traer(modelo: ModelProductos, id_producto: str) -> dict[str, Any] | None:
    registros = modelo.buscarProducto(id_producto)
    return registros[0] if registros and registros[0].get("disponible") else None


def minimo_de(producto: dict[str, Any]) -> int:
    return int(producto.get("pedido_minimo") or MINIMO)


def cotizacion() -> dict[str, Any]:
    """Arma la cotización completa a partir de las cookies (la usan carrito y agendamiento)."""
    modelo = ModelProductos()
    productos: list[dict[str, Any]] = []
    total_piezas, subtotal = 0, 0.0
    for id_producto, cantidad in leer().items():
        producto = traer(modelo, id_producto)
        if not producto:
            continue
        precio = float(producto["precio"])
        producto.update({"imagen": producto.get("fotografia"), "minimo": minimo_de(producto), "cantidad": cantidad,
                         "precio_texto": dinero(precio), "subtotal_texto": dinero(precio * cantidad)})
        productos.append(producto)
        total_piezas += cantidad
        subtotal += precio * cantidad

    paquete = ModelPaquetes().buscar(paquete_elegido()) if paquete_elegido() else None
    if paquete and not paquete.get("disponible"):
        paquete = None
    precio_paquete = float(paquete["precio"]) if paquete else 0.0
    if paquete:
        paquete["precio_texto"] = dinero(precio_paquete)

    # Precio según el material elegido; el nombre lleva el detalle (material, color, texto)
    complementos = personalizacion.resumen(personalizacion.elegidos())
    total_complementos = float(sum(c["precio"] for c in complementos))
    montaje = MONTAJE if productos and not paquete else 0
    total = subtotal + precio_paquete + total_complementos + montaje
    return {
        "productos": productos, "paquete": paquete, "complementos": complementos,
        "total_piezas": total_piezas, "subtotal_texto": dinero(subtotal),
        "complementos_texto": dinero(total_complementos), "montaje": montaje, "montaje_texto": dinero(montaje),
        "total": total, "total_texto": dinero(total),
        "vacio": not productos and not paquete,
    }


def resumen_texto(c: dict[str, Any]) -> str:
    """Detalle del pedido que se guarda en la reservación para el administrador."""
    lineas = []
    if c["paquete"]:
        lineas.append(f"Paquete {c['paquete']['nombre']}: ${c['paquete']['precio_texto']}")
    for p in c["productos"]:
        lineas.append(f"{p['nombre']} x {p['cantidad']} piezas: ${p['subtotal_texto']}")
    for comp in c["complementos"]:
        lineas.append(f"Complemento {comp['nombre']}: ${dinero(comp['precio'])}")
    if c["montaje"]:
        lineas.append(f"Montaje esencial: ${c['montaje_texto']}")
    return "\n".join(lineas)


class Carrito:

    def GET(self) -> Any:
        requiere_cliente()
        return render.carrito(web.storage(cotizacion()))  # type: ignore[attr-defined]

    def POST(self) -> Any:
        requiere_cliente()
        entrada = web.input(id_producto="", accion="")
        id_producto = entrada.id_producto
        carrito = leer()
        if entrada.accion == "quitar_paquete":
            web.setcookie("paquete", "", -1, path="/")
        elif id_producto in carrito:
            producto = traer(ModelProductos(), id_producto)
            minimo = minimo_de(producto) if producto else MINIMO
            if entrada.accion == "sumar":
                carrito[id_producto] += 1
            elif entrada.accion == "restar" and carrito[id_producto] > minimo:
                carrito[id_producto] -= 1
            elif entrada.accion == "quitar":
                del carrito[id_producto]
            guardar(carrito)
        raise web.seeother('/carrito')


class CarritoAgregar:

    def POST(self) -> Any:
        requiere_cliente()
        entrada = web.input(id="", cantidad="")
        producto = traer(ModelProductos(), entrada.id) if entrada.id else None
        if not producto:
            raise web.notfound()
        minimo = minimo_de(producto)
        cantidad = int(entrada.cantidad) if entrada.cantidad.isdigit() else minimo
        carrito = leer()
        carrito[entrada.id] = min(max(cantidad, minimo), 99999)
        guardar(carrito)
        raise web.seeother('/carrito')


class CarritoPaquete:

    def POST(self) -> Any:
        requiere_cliente()
        id_paquete = web.input(id="").id
        paquete = ModelPaquetes().buscar(id_paquete)
        if not paquete or not paquete.get("disponible"):
            raise web.notfound()
        web.setcookie("paquete", id_paquete, SEMANA, path="/", httponly=True, samesite="Lax")
        raise web.seeother('/carrito')
