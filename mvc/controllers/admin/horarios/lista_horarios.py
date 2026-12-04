"""RF-13 - Listar horarios: calendario del mes con horarios y reservaciones."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.calendario import fecha_larga, leer_mes, rejilla
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class ListaHorarios:

    def GET(self) -> Any:
        requiere_sesion()
        entrada = web.input(mes="", dia="")
        mes = rejilla(leer_mes(entrada.mes))
        try:
            horarios = ModelHorarios().listar(mes["desde"], mes["hasta"])
            reservaciones = ModelReservaciones().listar(desde=mes["desde"], hasta=mes["hasta"])
        except Exception as error:
            logger.error("ERROR 2301: %s", error)
            horarios, reservaciones = [], []
        por_dia: dict[str, dict[str, list[dict[str, Any]]]] = {}
        for h in horarios:
            por_dia.setdefault(str(h["fecha"]), {"horarios": [], "reservaciones": []})["horarios"].append(h)
        for r in reservaciones:
            por_dia.setdefault(str(r["fecha_evento"]), {"horarios": [], "reservaciones": []})["reservaciones"].append(r)
        dia = entrada.dia if entrada.dia in por_dia else ""
        datos = {"mes": mes, "por_dia": por_dia, "horarios": horarios, "dia": dia,
                 "dia_texto": fecha_larga(dia) if dia else "", "detalle": por_dia.get(dia)}
        return render.horarios.lista_horarios(datos)
