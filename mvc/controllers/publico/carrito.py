"""Carrito del cliente: productos, paquete y complementos guardados en cookies."""
import json
import logging
from typing import Any

from urllib.parse import quote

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
MAXIMO = 99999                # piezas por producto
PIEZAS_POR_INVITADO = 3     # lo recomendado en una mesa de dulces
HOLGURA_PAQUETE = 1.10      # con paquete se aceptan hasta 10 % más invitados (con aviso)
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


def con_signo(n: float) -> str:
    """$1,200 o −$300 (los descuentos de un paquete se muestran con signo)."""
    return f"−${dinero(abs(n))}" if n < 0 else f"${dinero(n)}"


def paquete_del_carrito() -> dict[str, Any] | None:
    """El paquete elegido, si sigue disponible."""
    paquete = ModelPaquetes().buscar(paquete_elegido()) if paquete_elegido() else None
    return paquete if paquete and paquete.get("disponible") else None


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

    paquete = paquete_del_carrito()
    precio_paquete = float(paquete["precio"]) if paquete else 0.0
    if paquete:
        paquete["precio_texto"] = dinero(precio_paquete)

    # Precio según tamaño/material; con paquete, el letrero y los globos solo llevan el ajuste
    seleccion = personalizacion.elegidos()
    complementos = personalizacion.resumen(seleccion, paquete)
    for comp in complementos:
        comp["precio_texto"] = con_signo(comp["precio"])
    total_complementos = float(sum(c["precio"] for c in complementos))
    montaje = MONTAJE if productos and not paquete else 0
    total = max(0.0, subtotal + precio_paquete + total_complementos + montaje)
    capacidad, capacidad_maxima = invitados_que_alcanzan(paquete, total_piezas)
    return {
        "capacidad": capacidad, "capacidad_maxima": capacidad_maxima,
        "productos": productos, "paquete": paquete, "complementos": complementos,
        "total_piezas": total_piezas, "subtotal_texto": dinero(subtotal),
        "complementos_texto": con_signo(total_complementos),
        "pendientes": personalizacion.faltantes(seleccion, paquete),
        "incluido": personalizacion.describir_incluido(personalizacion.incluido_en(paquete)), "montaje": montaje, "montaje_texto": dinero(montaje),
        "total": total, "total_texto": dinero(total),
        "vacio": not productos and not paquete and not complementos,
    }


def invitados_que_alcanzan(paquete: dict[str, Any] | None, piezas_extra: int) -> tuple[int | None, int | None]:
    """(invitados recomendados, máximo aceptado) para el pedido.

    Con paquete: sus invitados recomendados más los que cubren las piezas extra; se acepta un 10 % más.
    Solo productos: lo recomendado son 3 piezas por invitado; el máximo es 1 pieza por invitado.
    Carrito vacío (solo aparta la fecha): sin límite, el equipo manda una propuesta.
    """
    if paquete:
        por_invitado = int(paquete.get("piezas_por_invitado") or PIEZAS_POR_INVITADO)
        base = int(paquete.get("invitados_recomendados") or 0)
        if not base and not piezas_extra:
            return None, None
        capacidad = base + piezas_extra // por_invitado
        return capacidad, int(capacidad * HOLGURA_PAQUETE)
    if piezas_extra:
        return piezas_extra // PIEZAS_POR_INVITADO, piezas_extra
    return None, None


def resumen_texto(c: dict[str, Any]) -> str:
    """Detalle del pedido que se guarda en la reservación para el administrador."""
    lineas = []
    if c["paquete"]:
        lineas.append(f"Paquete {c['paquete']['nombre']}: ${c['paquete']['precio_texto']}")
    for p in c["productos"]:
        lineas.append(f"{p['nombre']} x {p['cantidad']} piezas: ${p['subtotal_texto']}")
    for comp in c["complementos"]:
        lineas.append(f"Complemento {comp['nombre']}: {comp['precio_texto']}")
    if c["montaje"]:
        lineas.append(f"Montaje esencial: ${c['montaje_texto']}")
    return "\n".join(lineas)


class Carrito:

    def GET(self) -> Any:
        requiere_cliente()
        datos = web.storage(cotizacion())
        # Si se pidió menos del mínimo, se ajustó y se avisa qué producto fue
        ajustado = web.input(ajustado="").ajustado
        datos.aviso_minimo = next((f"{p['nombre']} tiene un pedido mínimo de {p['minimo']} piezas; ajustamos la cantidad."
                                   for p in datos.productos if p["id"] == ajustado), "")
        return render.carrito(datos)  # type: ignore[attr-defined]

    def POST(self) -> Any:
        requiere_cliente()
        entrada = web.input(id_producto="", accion="", cantidad="")
        id_producto = entrada.id_producto
        carrito = leer()
        ajustado = ""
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
            elif entrada.accion == "cambiar" and entrada.cantidad.strip().isdigit():
                cantidad = int(entrada.cantidad.strip())
                if cantidad < minimo:
                    ajustado = id_producto
                carrito[id_producto] = min(max(cantidad, minimo), MAXIMO)
            if entrada.accion == "sumar":
                carrito[id_producto] = min(carrito[id_producto], MAXIMO)
            guardar(carrito)
        raise web.seeother('/carrito' + (f'?ajustado={quote(ajustado)}' if ajustado else ''))


class CarritoAgregar:

    def POST(self) -> Any:
        requiere_cliente()
        entrada = web.input(id="", cantidad="")
        producto = traer(ModelProductos(), entrada.id) if entrada.id else None
        if not producto:
            raise web.notfound()
        minimo = minimo_de(producto)
        texto = entrada.cantidad.strip()
        cantidad = int(texto) if texto.isdigit() else minimo
        carrito = leer()
        carrito[entrada.id] = min(max(cantidad, minimo), MAXIMO)
        guardar(carrito)
        raise web.seeother('/carrito' + (f'?ajustado={quote(entrada.id)}' if cantidad < minimo else ''))


class CarritoPaquete:

    def POST(self) -> Any:
        requiere_cliente()
        id_paquete = web.input(id="").id
        paquete = ModelPaquetes().buscar(id_paquete)
        if not paquete or not paquete.get("disponible"):
            raise web.notfound()
        web.setcookie("paquete", id_paquete, SEMANA, path="/", httponly=True, samesite="Lax")
        raise web.seeother('/carrito')
