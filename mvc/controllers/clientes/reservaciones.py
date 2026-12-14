"""Mis reservaciones: el cliente ve el estado de sus reservaciones y puede cancelarlas indicando un motivo.

Al cancelar se libera el horario, queda en el historial y se avisa por correo a todo el personal.
"""
import logging
import secrets
from typing import Any

import web

from mvc.controllers.avisos import avisar_cancelacion, avisar_cliente
from mvc.controllers.calendario import fecha_larga, hoy
from mvc.controllers.clientes.sesion import requiere_cliente, url_absoluta
from mvc.controllers.publico.vista import render
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)

CANCELABLES = ("pendiente", "confirmada")
MOTIVO_MIN, MOTIVO_MAX = 10, 500


def token_formulario() -> str:
    """Token anti-CSRF (el mismo de la sesión de web.py que usa el panel)."""
    s = web.config._session
    if not s.get("csrf"):
        s.csrf = secrets.token_urlsafe(32)
    return s.csrf


def token_valido(recibido: str) -> bool:
    esperado = web.config._session.get("csrf")
    return bool(esperado) and secrets.compare_digest(str(esperado), str(recibido or ""))


def adornar(r: dict[str, Any]) -> dict[str, Any]:
    r["fecha_texto"] = fecha_larga(str(r["fecha_evento"]))
    total = float(r.get("total_estimado") or 0)
    r["total_texto"] = f"{total:,.0f}" if total == int(total) else f"{total:,.2f}"
    r["cancelable"] = r.get("estado") in CANCELABLES and str(r["fecha_evento"])[:10] >= hoy().isoformat()
    return r


def propia(id_reservacion: str, cliente: dict[str, Any]) -> dict[str, Any] | None:
    """Solo regresa la reservación si es de la cuenta con sesión."""
    r = ModelReservaciones().buscar(id_reservacion)
    return adornar(r) if r and r.get("cliente_id") == cliente["id"] else None


class MisReservaciones:

    def GET(self) -> Any:
        cliente = requiere_cliente()
        reservaciones = [adornar(r) for r in ModelReservaciones().de_cliente(cliente["id"])]
        motivos = ModelReservaciones().motivos(reservaciones)
        for r in reservaciones:
            r["motivo"] = motivos.get(r["id"], "")
        proximas = [r for r in reservaciones if str(r["fecha_evento"])[:10] >= hoy().isoformat()]
        pasadas = [r for r in reservaciones if r not in proximas]
        proximas.reverse()  # la más cercana primero
        return render.clientes.mis_reservaciones(proximas, pasadas, web.input(aviso="").aviso == "cancelada")


class CancelarReservacion:

    def GET(self) -> Any:
        cliente = requiere_cliente()
        r = propia(web.input(id="").id, cliente)
        if r is None or not r["cancelable"]:
            raise web.seeother("/mis_reservaciones")
        return render.clientes.cancelar(r, "", "", token_formulario())

    def POST(self) -> Any:
        cliente = requiere_cliente()
        entrada = web.input(id="", motivo="", csrf="")
        r = propia(entrada.id, cliente)
        if r is None or not r["cancelable"] or not token_valido(entrada.csrf):
            raise web.seeother("/mis_reservaciones")
        motivo = " ".join(str(entrada.motivo).split())
        if not MOTIVO_MIN <= len(motivo) <= MOTIVO_MAX:
            return render.clientes.cancelar(r, motivo, f"Cuéntenos el motivo (de {MOTIVO_MIN} a {MOTIVO_MAX} caracteres).",
                                            token_formulario())
        if not ModelReservaciones().actualizar(entrada.id, {"estado": "cancelada"}):
            logger.error("ERROR 3201: no se canceló la reservación %s", entrada.id)
            return render.clientes.cancelar(r, motivo, "No se pudo cancelar, intente de nuevo.", token_formulario())
        ModelHorarios().liberar(r.get("horario_num"))
        ModelReservaciones().registrar_cambio(entrada.id, r["estado"], "cancelada", f"Cliente: {cliente['nombre']}", motivo)
        avisar_cancelacion(r, motivo, url_absoluta(f"/admin/reservaciones/ver?id={entrada.id}"))
        avisar_cliente(r, "cancelada", motivo)
        logger.info("El cliente %s canceló la reservación %s", cliente["email"], entrada.id)
        raise web.seeother("/mis_reservaciones?aviso=cancelada")
