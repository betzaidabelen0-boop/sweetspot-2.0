"""Detalle de un horario y las reservaciones que lo ocupan."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import render, requiere_sesion
from mvc.controllers.admin.horarios.comun import no_encontrado
from mvc.controllers.calendario import fecha_larga
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class VerHorario:

    def GET(self) -> Any:
        requiere_sesion()
        horario = ModelHorarios().buscar(web.input(id="").id)
        if horario is None:
            return no_encontrado()
        horario["fecha_texto"] = fecha_larga(horario["fecha"])
        reservaciones = [r for r in ModelReservaciones().listar(desde=horario["fecha"], hasta=horario["fecha"])
                         if r.get("horario_num") == horario["id_num"]]
        return render.horarios.ver_horario(horario, reservaciones)
