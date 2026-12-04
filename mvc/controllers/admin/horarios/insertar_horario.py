"""RF-14 - Agregar horarios."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, render, requiere_sesion, validar_csrf
from mvc.controllers.admin.horarios.comun import validar
from mvc.models.model_horarios import ESTADOS, ModelHorarios

logger = logging.getLogger(__name__)


class InsertarHorario:

    def GET(self) -> Any:
        requiere_sesion()
        fecha = web.input(fecha="").fecha
        horario = {"id": "", "fecha": fecha, "hora_inicio": "", "hora_fin": "", "capacidad_maxima": 1,
                   "pedidos_actuales": 0, "estado": "disponible"}
        return render.horarios.form_horario(horario, [], ESTADOS, True)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/horarios")
        datos, errores = validar(entrada)
        if errores:
            datos["id"] = ""
            return render.horarios.form_horario(datos, errores, ESTADOS, True)
        if not ModelHorarios().insertar(datos):
            logger.error("ERROR 2401: no se insertó el horario %s", datos)
            datos["id"] = ""
            return render.horarios.form_horario(datos, ["No se pudo guardar el horario, intente de nuevo."], ESTADOS, True)
        return mensaje("Horario insertado correctamente", f"{datos['fecha']} de {datos['hora_inicio']} a {datos['hora_fin']}.",
                       f"/admin/horarios?mes={datos['fecha'][:7]}", "Regresar a horarios", activo="horarios")
