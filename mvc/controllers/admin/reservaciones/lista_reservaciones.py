"""RF-17 - Listar reservaciones."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.reservaciones.comun import adornar
from mvc.models.model_base import validar_hash
from mvc.models.model_reservaciones import ESTADOS, ModelReservaciones

logger = logging.getLogger(__name__)


class ListaReservaciones:

    def GET(self) -> Any:
        requiere_sesion()
        entrada = web.input(estado="", cliente="")
        estado = entrada.estado if entrada.estado in ESTADOS else ""
        cliente = validar_hash(entrada.cliente) if entrada.cliente else None  # desde la lista de clientes
        try:
            reservaciones = [adornar(r) for r in ModelReservaciones().listar(estado=estado)
                             if cliente is None or r.get("cliente_id") == cliente]
        except Exception as error:
            logger.error("ERROR 2601: %s", error)
            reservaciones = []
        return render.reservaciones.lista_reservaciones(reservaciones, ESTADOS, estado)
