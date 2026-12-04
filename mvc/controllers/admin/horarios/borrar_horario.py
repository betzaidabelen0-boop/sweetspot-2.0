"""RF-16 - Borrar horarios (con confirmación)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.horarios.comun import no_encontrado
from mvc.controllers.calendario import fecha_larga
from mvc.models.model_horarios import ModelHorarios

logger = logging.getLogger(__name__)


class BorrarHorario:

    def GET(self) -> Any:
        requiere_sesion()
        horario = ModelHorarios().buscar(web.input(id="").id)
        if horario is None:
            return no_encontrado()
        horario["fecha_texto"] = fecha_larga(horario["fecha"])
        return render.horarios.borrar_horario(horario)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/horarios")
        horario = ModelHorarios().buscar(entrada.id)
        if horario is None or not ModelHorarios().borrar(entrada.id):
            return no_encontrado()
        return mensaje("Horario eliminado correctamente", "El horario ya no aparece en la lista.",
                       f"/admin/horarios?mes={str(horario['fecha'])[:7]}", "Regresar a horarios", activo="horarios")
