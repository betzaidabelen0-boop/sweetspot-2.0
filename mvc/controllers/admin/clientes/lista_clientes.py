"""Clientes registrados en el sitio (solo lectura, para admin y empleado)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import fecha_corta, render, requiere_sesion
from mvc.controllers.clientes.validar import telefono_legible
from mvc.models.model_base import generar_hash
from mvc.models.model_clientes import ModelClientes
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class ListaClientes:

    def GET(self) -> Any:
        requiere_sesion()
        buscar = web.input(q="").q.strip()
        conteo = ModelReservaciones().por_cliente()
        clientes = []
        for c in ModelClientes().listar():
            if buscar and buscar.lower() not in f"{c['nombre']} {c['email']} {c['telefono']}".lower():
                continue
            clientes.append({**c, "alta": fecha_corta(c.get("created_at")), "telefono_texto": telefono_legible(c["telefono"]),
                             "reservaciones": conteo.get(int(c["id"]), 0), "id": generar_hash(int(c["id"]))})
        return render.clientes.lista_clientes(clientes, buscar)
