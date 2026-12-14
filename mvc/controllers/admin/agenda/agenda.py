"""Hoja de trabajo: eventos del día o de la semana, a dónde ir y qué preparar (admin y empleado)."""
import logging
from datetime import date, timedelta
from typing import Any
from urllib.parse import quote_plus

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.reservaciones.comun import pedido
from mvc.controllers.calendario import fecha_larga, hoy
from mvc.models.model_paquetes import ModelPaquetes
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)

EN_PIE = ("pendiente", "confirmada")


def direccion(r: dict[str, Any]) -> str:
    partes = [r.get("recinto"), r.get("ubicacion"), r.get("municipio") or r.get("ciudad"), r.get("codigo_postal"), "Hidalgo"]
    return ", ".join(str(p) for p in partes if p)


def mapa(r: dict[str, Any]) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(direccion(r))


def leer_fecha(valor: str) -> date:
    try:
        return date.fromisoformat(valor)
    except ValueError:
        return hoy()


class Agenda:

    def GET(self) -> Any:
        requiere_sesion()
        entrada = web.input(desde="", dias="1")
        desde = leer_fecha(entrada.desde)
        dias = 7 if entrada.dias == "7" else 1
        hasta = desde + timedelta(days=dias - 1)
        eventos = [r for r in ModelReservaciones().listar(desde=desde.isoformat(), hasta=hasta.isoformat())
                   if r.get("estado") in EN_PIE]

        composiciones: dict[str, list[dict[str, Any]]] = {}
        piezas: dict[str, int] = {}
        extras: dict[str, int] = {}
        for r in eventos:
            r["fecha_texto"] = fecha_larga(str(r["fecha_evento"]))
            r["direccion"], r["mapa"] = direccion(r), mapa(r)
            r["renglones"], r["notas"] = pedido(r, con_fotos=False)
            if r["estado"] != "confirmada":
                continue  # solo lo confirmado cuenta para preparar
            for renglon in r["renglones"]:
                if renglon["tipo"] == "producto":
                    piezas[renglon["nombre"]] = piezas.get(renglon["nombre"], 0) + int(renglon["cantidad"])
                elif renglon["tipo"] == "complemento":
                    extras[renglon["nombre"]] = extras.get(renglon["nombre"], 0) + 1
            if r.get("paquete_id"):
                if r["paquete_id"] not in composiciones:
                    paquete = ModelPaquetes().buscar(r["paquete_id"])
                    composiciones[r["paquete_id"]] = (paquete or {}).get("productos", [])
                for p in composiciones[r["paquete_id"]]:
                    piezas[p["nombre"]] = piezas.get(p["nombre"], 0) + int(p["cantidad"] or 0)

        vista = {
            "desde": desde.isoformat(), "dias": dias, "eventos": eventos,
            "titulo": fecha_larga(desde.isoformat()) if dias == 1 else
                      f"{fecha_larga(desde.isoformat())} al {fecha_larga(hasta.isoformat())}",
            "anterior": (desde - timedelta(days=dias)).isoformat(), "siguiente": (desde + timedelta(days=dias)).isoformat(),
            "hoy": hoy().isoformat(), "piezas": sorted(piezas.items()), "extras": sorted(extras.items()),
            "pendientes": sum(1 for r in eventos if r["estado"] == "pendiente"),
        }
        return render.agenda.agenda(vista)
