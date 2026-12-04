"""Registrar una reservación desde el panel (pedido por teléfono o en persona)."""
import logging
from typing import Any

import web

from mvc.controllers.admin.base import mensaje, requiere_sesion, validar_csrf
from mvc.controllers.admin.reservaciones.comun import formulario
from mvc.controllers.validar_reservacion import validar
from mvc.models.model_horarios import ModelHorarios, ResultadoOperacion
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class InsertarReservacion:

    def GET(self) -> Any:
        requiere_sesion()
        return formulario({"id": "", "estado": "pendiente", "horario_id": ""}, [], True)

    def POST(self) -> Any:
        requiere_sesion()
        entrada = web.input(csrf="", accion="", horario_id="")
        validar_csrf(entrada)
        if entrada.accion == "cancelar":
            raise web.seeother("/admin/reservaciones")

        horario_hash = str(entrada.horario_id or "").strip()
        error_horario = None
        horario = None
        if not horario_hash:
            error_horario = "Seleccione un horario disponible."
        else:
            horario_id = ModelHorarios.validar_hash(horario_hash)
            if horario_id is None:
                error_horario = "El identificador del horario no es válido. Seleccione otro horario."
            else:
                resultado_horario, horario = ModelHorarios().obtener_por_id(horario_id)
                if resultado_horario is ResultadoOperacion.NO_ENCONTRADO:
                    error_horario = "El horario seleccionado ya no existe. Seleccione otro."
                elif resultado_horario is ResultadoOperacion.ERROR_COMUNICACION:
                    error_horario = "No se pudo comprobar el horario por un problema de comunicación. Intente más tarde."
                elif resultado_horario is not ResultadoOperacion.EXITO or horario is None:
                    error_horario = "No se pudo comprobar el horario seleccionado."
                elif horario.get("estado") == "cerrado":
                    error_horario = "El horario seleccionado está cerrado. Seleccione otro."
                elif horario.get("estado") == "lleno":
                    error_horario = "El horario seleccionado está lleno. Seleccione otro."
                elif horario.get("estado") != "disponible":
                    error_horario = "El horario seleccionado ya no está disponible. Seleccione otro."
                else:
                    try:
                        pedidos = int(horario["pedidos_actuales"])
                        capacidad = int(horario["capacidad_maxima"])
                    except (KeyError, TypeError, ValueError):
                        error_horario = "No se pudo validar la capacidad del horario. Seleccione otro."
                    else:
                        if pedidos < 0 or capacidad < 1:
                            error_horario = "La capacidad del horario requiere revisión."
                        elif pedidos >= capacidad:
                            error_horario = "El horario seleccionado ya no tiene capacidad. Seleccione otro."
                    if error_horario is None:
                        entrada.fecha_evento = str(horario["fecha"])
                        entrada.hora_inicio = str(horario["hora_inicio"])
                        entrada.hora_fin = str(horario["hora_fin"])

        datos, errores = validar(entrada, con_estado=True)
        datos["id"] = ""
        datos["horario_id"] = horario_hash or None
        if not horario or error_horario:
            errores = [error for error in errores if error not in (
                "La fecha es obligatoria.", "La hora es obligatoria."
            )]
        if error_horario:
            errores.insert(0, error_horario)
        if errores:
            return formulario(datos, errores, True)

        resultado, id_reservacion = ModelReservaciones().insertar_con_capacidad(datos)
        if resultado is not ResultadoOperacion.EXITO or not id_reservacion:
            if resultado in (ResultadoOperacion.ERROR_PARCIAL, ResultadoOperacion.ERROR_COMUNICACION) or (
                resultado is ResultadoOperacion.EXITO and not id_reservacion
            ):
                logger.error("ERROR 2701: resultado incierto al registrar reservación de %s (%s)",
                             datos["cliente_nombre"], resultado.value)
                error = "No se pudo confirmar el resultado. Verifique la reservación y el contador del horario antes de volver a intentarlo."
            elif resultado is ResultadoOperacion.NO_ENCONTRADO:
                error = "El horario seleccionado ya no existe. Seleccione otro."
            elif resultado is ResultadoOperacion.HORARIO_CERRADO:
                error = "El horario seleccionado está cerrado. Seleccione otro."
            elif resultado is ResultadoOperacion.CAPACIDAD_AGOTADA:
                error = "El horario seleccionado está lleno o ya no tiene capacidad. Seleccione otro."
            elif resultado is ResultadoOperacion.CONTADOR_INCONSISTENTE:
                error = "La capacidad registrada para el horario requiere revisión. No se creó la reservación."
            elif resultado is ResultadoOperacion.CONFLICTO:
                error = "El horario cambió mientras se procesaba. Seleccione otro e intente de nuevo."
            elif resultado is ResultadoOperacion.INVALIDO:
                error = "Los datos enviados no son válidos. Revise el horario y la reservación."
            else:
                logger.error("ERROR 2702: no se registró la reservación (%s)", resultado.value)
                error = "No se pudo guardar la reservación, intente de nuevo."
            return formulario(datos, [error], True)
        return mensaje("Reservación insertada correctamente", f"Evento de {datos['cliente_nombre']} el {datos['fecha_evento']}.",
                       "/admin/reservaciones", "Regresar a reservaciones", activo="reservaciones")
