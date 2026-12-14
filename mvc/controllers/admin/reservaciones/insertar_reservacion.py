"""Registrar una reservación desde el panel (pedido por teléfono o en persona)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.estado_reservacion import autor
from mvc.controllers.admin.reservaciones.comun import LIBERAN, formulario
from mvc.controllers.validar_reservacion import validar
from mvc.models.model_configuracion import ModelConfiguracion
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


def horario_para(datos: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """El horario del día que cubre la hora de inicio, para que la reservación ocupe su lugar.

    Si el día no tiene horarios publicados se permite (evento acordado fuera del calendario).
    """
    del_dia = ModelHorarios().listar(datos["fecha_evento"], datos["fecha_evento"])
    if not del_dia:
        return None, []
    inicio = str(datos["hora_inicio"])[:5]
    for h in del_dia:
        if h["hora_inicio"] <= inicio < h["hora_fin"]:
            if datos["estado"] in LIBERAN:
                return None, []          # una reservación cancelada o rechazada no ocupa lugar
            if h["estado"] != "disponible":
                return None, [f"El horario {h['hora_inicio']}–{h['hora_fin']} de ese día está {h['estado']}. "
                              "Elija otro horario o cambie el horario en el módulo de horarios."]
            return h, []
    lista = ", ".join(f"{h['hora_inicio']}–{h['hora_fin']}" for h in del_dia)
    return None, [f"La hora de inicio no cae en ningún horario de ese día. Horarios publicados: {lista}."]


class InsertarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        return formulario({"id": "", "estado": "pendiente", "fecha_evento": web.input(fecha="").fecha}, [], True)

    def POST(self) -> Any:
        usuario = requiere_sesion()
        entrada = web.input(csrf="", accion="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")
        datos, errores = validar(entrada, con_estado=True)
        datos["id"] = ""
        if errores:
            return formulario(datos, errores, True)
        horario, errores = horario_para(datos)
        if errores:
            return formulario(datos, errores, True)
        if horario:
            if not ModelHorarios().ocupar(int(horario["id_num"])):
                return formulario(datos, ["Ese horario se acaba de llenar. Elija otro, por favor."], True)
            datos["horario_id"] = horario["id"]
        id_nuevo = ModelReservaciones().insertar(datos)
        if id_nuevo is None:
            if horario:
                ModelHorarios().liberar(int(horario["id_num"]))
            logger.error("ERROR 2701: no se insertó la reservación de %s", datos["cliente_nombre"])
            return formulario(datos, ["No se pudo guardar la reservación, intente de nuevo."], True)
        ModelReservaciones().registrar_cambio(id_nuevo, "", datos["estado"], autor(usuario),
                                              "Registrada desde el panel (por teléfono o en persona).")
        texto = f"Evento de {datos['cliente_nombre']} el {datos['fecha_evento']}."
        if horario:
            texto += f" Ocupa el horario {horario['hora_inicio']}–{horario['hora_fin']}."
        fecha = str(datos["fecha_evento"])
        if datos["estado"] not in LIBERAN:
            montajes = ModelReservaciones().contar_por_fecha(fecha, fecha).get(fecha, 0)
            limite = ModelConfiguracion().montajes_max_por_dia()
            if montajes > limite:
                texto += f" Atención: ese día ya hay {montajes} montajes y el límite del equipo es {limite}."
        return mensaje("Reservación insertada correctamente", texto,
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
