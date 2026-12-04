"""RF-13 (vista pública) y RF-18 - El cliente elige fecha y horario y registra su reservación."""
import logging
from datetime import date
from typing import Any

import web

from mvc.controllers.calendario import fecha_larga, leer_mes, rejilla
from mvc.controllers.publico.carrito import cotizacion, resumen_texto, vaciar
from mvc.controllers.validar_reservacion import ESTILOS, TIPOS_ESPACIO, TIPOS_EVENTO, validar
from mvc.models.model_horarios import ModelHorarios, ResultadoOperacion
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)

render = web.template.render('mvc/views/publico', base='template')


def pantalla(mes_texto: str, fecha: str, datos: dict[str, Any], errores: list[str]) -> Any:
    hoy = date.today()
    primero = leer_mes(mes_texto or fecha[:7])
    if primero < date(hoy.year, hoy.month, 1):
        primero = date(hoy.year, hoy.month, 1)
    mes = rejilla(primero)
    horarios = ModelHorarios().listar(max(mes["desde"], hoy.isoformat()), mes["hasta"], solo_disponibles=True)
    por_dia: dict[str, list[dict[str, Any]]] = {}
    for h in horarios:
        por_dia.setdefault(str(h["fecha"]), []).append(h)
    vista = {
        "mes": mes, "por_dia": por_dia, "fecha": fecha if fecha in por_dia else "",
        "fecha_texto": fecha_larga(fecha) if fecha in por_dia else "",
        "datos": datos, "errores": errores, "cotizacion": cotizacion(),
        "tipos": TIPOS_EVENTO, "estilos": ESTILOS, "espacios": TIPOS_ESPACIO,
        "puede_retroceder": primero > date(hoy.year, hoy.month, 1),
    }
    return render.agendamiento(vista)  # type: ignore[attr-defined]


class Agendamiento:

    def GET(self) -> Any:
        entrada = web.input(mes="", fecha="")
        return pantalla(entrada.mes, entrada.fecha, {}, [])

    def POST(self) -> Any:
        entrada = web.input(horario="", fecha="")
        horario = ModelHorarios().buscar(entrada.horario) if entrada.horario else None
        # La fecha y la hora salen del horario elegido, no de lo que escriba el cliente
        if horario and horario["estado"] == "disponible" and str(horario["fecha"]) >= date.today().isoformat():
            entrada.fecha_evento = str(horario["fecha"])
            entrada.hora_inicio = horario["hora_inicio"]
            entrada.hora_fin = horario["hora_fin"]
        datos, errores = validar(entrada)
        if horario is None or horario["estado"] != "disponible":
            errores.insert(0, "Elija una fecha y un horario disponibles en el calendario.")
        if errores:
            datos["horario"] = entrada.horario
            return pantalla("", str(datos.get("fecha_evento") or entrada.fecha or ""), datos, errores)

        resumen = cotizacion()
        datos.update({"estado": "pendiente", "horario_id": horario["id"],  # type: ignore[index]
                      "total_estimado": resumen["total"], "paquete_id": (resumen["paquete"] or {}).get("id"),
                      "comentarios": "\n\n".join(t for t in (resumen_texto(resumen), datos.get("comentarios") or "") if t) or None})
        resultado, id_reservacion = ModelReservaciones().insertar_con_capacidad(datos)
        if resultado is not ResultadoOperacion.EXITO or not id_reservacion:
            if resultado in (ResultadoOperacion.ERROR_PARCIAL, ResultadoOperacion.ERROR_COMUNICACION) or (
                resultado is ResultadoOperacion.EXITO and not id_reservacion
            ):
                logger.error("ERROR 3001: resultado incierto al registrar reservación de %s", datos["cliente_nombre"])
                error = "No pudimos confirmar el resultado. Verifique su reservación antes de intentarlo de nuevo."
            elif resultado in (
                ResultadoOperacion.CAPACIDAD_AGOTADA,
                ResultadoOperacion.HORARIO_CERRADO,
                ResultadoOperacion.CONFLICTO,
            ):
                error = "Ese horario ya no está disponible. Elija otro, por favor."
            else:
                logger.error("ERROR 3002: no se registró la reservación (%s)", resultado.value)
                error = "No pudimos registrar su reservación, intente de nuevo."
            return pantalla("", str(horario["fecha"]), datos,  # type: ignore[index]
                            [error])
        vaciar()
        raise web.seeother(f"/reservacion?id={id_reservacion}")


class ReservacionConfirmada:

    def GET(self) -> Any:
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        if reservacion is None:
            raise web.notfound(str(render.no_encontrado("Reservación no encontrada", "/agendamiento", "Ir a agendamiento")))  # type: ignore[attr-defined]
        reservacion["fecha_texto"] = fecha_larga(str(reservacion["fecha_evento"]))
        total = float(reservacion.get("total_estimado") or 0)
        reservacion["total_texto"] = f"{total:,.0f}" if total == int(total) else f"{total:,.2f}"
        return render.reservacion(reservacion)  # type: ignore[attr-defined]
