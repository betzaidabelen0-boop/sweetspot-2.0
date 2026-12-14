"""RF-17 - Listar reservaciones."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import web

from mvc.controllers.admin.base import es_admin, render, requiere_sesion
from mvc.controllers.admin.reservaciones.comun import adornar
from mvc.models.model_base import validar_hash
from mvc.models.model_reservaciones import ESTADOS, NO_OCUPAN, ModelReservaciones

logger = logging.getLogger(__name__)

# El empleado ya no ve las reservaciones rechazadas o canceladas pasados estos días (el admin las ve siempre;
# no se borran, para conservar el historial).
DIAS_VISIBLES_EMPLEADO = 3


def vigente_para_empleado(r: dict) -> bool:
    if r.get("estado") not in NO_OCUPAN:
        return True
    try:
        cambio = datetime.fromisoformat(str(r.get("updated_at") or r.get("created_at")))
    except ValueError:
        return True
    return datetime.now(timezone.utc) - cambio < timedelta(days=DIAS_VISIBLES_EMPLEADO)


class ListaReservaciones:

    def GET(self) -> Any:
        requiere_sesion()
        entrada = web.input(estado="", cliente="")
        estado = entrada.estado if entrada.estado in ESTADOS else ""
        cliente = validar_hash(entrada.cliente) if entrada.cliente else None  # desde la lista de clientes
        try:
            reservaciones = [adornar(r) for r in ModelReservaciones().listar(estado=estado)
                             if (cliente is None or r.get("cliente_id") == cliente)
                             and (es_admin() or vigente_para_empleado(r))]
            motivos = ModelReservaciones().motivos(reservaciones)
            for r in reservaciones:
                r["motivo"] = motivos.get(r["id"], "")
        except Exception as error:
            logger.error("ERROR 2601: %s", error)
            reservaciones = []
        return render.reservaciones.lista_reservaciones(reservaciones, ESTADOS, estado)
