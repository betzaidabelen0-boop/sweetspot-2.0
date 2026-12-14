"""RF-15 - Actualizar horarios."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.horarios.comun import no_encontrado, validar
from mvc.models.model_horarios import ESTADOS, ModelHorarios

logger = logging.getLogger(__name__)


class ActualizarHorario:

    def GET(self) -> Any:
        requiere_sesion()
        horario = ModelHorarios().buscar(web.input(id="").id)
        return render.horarios.form_horario(horario, [], ESTADOS, False) if horario else no_encontrado()

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(id="", csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/horarios")
        actual = ModelHorarios().buscar(entrada.id)
        if actual is None:
            return no_encontrado()
        datos, errores = validar(entrada, excluir=actual["id_num"])
        if errores:
            datos["id"] = entrada.id
            return render.horarios.form_horario(datos, errores, ESTADOS, False)
        if not ModelHorarios().actualizar(entrada.id, datos):
            logger.error("ERROR 2501: no se actualizó el horario %s", entrada.id)
            datos["id"] = entrada.id
            return render.horarios.form_horario(datos, ["No se pudo guardar el cambio, intente de nuevo."], ESTADOS, False)
        return mensaje("Horario actualizado correctamente", "El cambio quedó guardado.",
                       f"/admin/horarios?mes={datos['fecha'][:7]}", "Regresar a horarios", activo="horarios")
