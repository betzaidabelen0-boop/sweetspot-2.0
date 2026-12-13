"""RF-13 (vista pública) y RF-18 - El cliente elige fecha y horario y registra su reservación."""
import logging
from datetime import date
from typing import Any

import web

from mvc.controllers.avisos import avisar_cliente, avisar_equipo
from mvc.controllers.calendario import ahora, fecha_larga, hoy, leer_mes, rejilla
from mvc.controllers.clientes.sesion import requiere_cliente, url_absoluta
from mvc.controllers.clientes.validar import telefono_legible
from mvc.controllers.publico.carrito import cotizacion, resumen_texto, vaciar
from mvc.controllers.publico.vista import render
from mvc.controllers.validar_reservacion import ESTILOS, TIPOS_ESPACIO, TIPOS_EVENTO, validar
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


def reservable(horario: dict[str, Any] | None) -> bool:
    """Disponible y todavía no empieza (hora de Tulancingo, no la del servidor)."""
    if not horario or horario["estado"] != "disponible":
        return False
    momento = ahora()
    fecha = str(horario["fecha"])
    if fecha != momento.date().isoformat():
        return fecha > momento.date().isoformat()
    return horario["hora_inicio"] > momento.strftime("%H:%M")


def pantalla(mes_texto: str, fecha: str, datos: dict[str, Any], errores: list[str],
             cliente: dict[str, Any]) -> Any:
    actual = hoy()
    primero = leer_mes(mes_texto or fecha[:7])
    if primero < date(actual.year, actual.month, 1):
        primero = date(actual.year, actual.month, 1)
    mes = rejilla(primero)
    # Se traen todos los horarios del mes que dio de alta el administrador: los libres se pueden elegir
    # y los días que solo tienen horarios llenos o cerrados se muestran como «Lleno» (no «Sin horario»).
    horarios = ModelHorarios().listar(max(mes["desde"], actual.isoformat()), mes["hasta"])
    por_dia: dict[str, list[dict[str, Any]]] = {}
    llenos: set[str] = set()
    for h in horarios:
        if reservable(h):
            por_dia.setdefault(str(h["fecha"]), []).append(h)
        else:
            llenos.add(str(h["fecha"]))
    vista = {
        "mes": mes, "por_dia": por_dia, "llenos": llenos - set(por_dia), "fecha": fecha if fecha in por_dia else "",
        "fecha_texto": fecha_larga(fecha) if fecha in por_dia else "",
        "datos": datos, "errores": errores, "cotizacion": cotizacion(), "cliente": cliente,
        "tipos": TIPOS_EVENTO, "estilos": ESTILOS, "espacios": TIPOS_ESPACIO,
        "puede_retroceder": primero > date(actual.year, actual.month, 1),
    }
    return render.agendamiento(vista)  # type: ignore[attr-defined]


class Agendamiento:

    def GET(self) -> Any:
        cliente = requiere_cliente()
        entrada = web.input(mes="", fecha="")
        # Los datos de contacto salen de la cuenta (correo ya verificado); el cliente puede corregir nombre y teléfono
        datos = {"cliente_nombre": cliente["nombre"], "cliente_telefono": telefono_legible(cliente["telefono"])}
        return pantalla(entrada.mes, entrada.fecha, datos, [], cliente)

    def POST(self) -> Any:
        cliente = requiere_cliente()
        entrada = web.input(horario="", fecha="")
        # El correo siempre es el de la cuenta (verificado): no se toma lo que venga en el formulario
        entrada.cliente_correo = cliente["email"]
        horario = ModelHorarios().buscar(entrada.horario) if entrada.horario else None
        # La fecha y la hora salen del horario elegido, no de lo que escriba el cliente
        if reservable(horario):
            entrada.fecha_evento = str(horario["fecha"])
            entrada.hora_inicio = horario["hora_inicio"]
            entrada.hora_fin = horario["hora_fin"]
        datos, errores = validar(entrada)
        if not reservable(horario):
            errores.insert(0, "Elija una fecha y un horario disponibles en el calendario.")
        if errores:
            datos["horario"] = entrada.horario
            return pantalla("", str(datos.get("fecha_evento") or entrada.fecha or ""), datos, errores, cliente)

        resumen = cotizacion()
        if not ModelHorarios().ocupar(int(horario["id_num"])):  # type: ignore[index]
            return pantalla("", str(horario["fecha"]), datos,  # type: ignore[index]
                            ["Ese horario se acaba de ocupar. Elija otro, por favor."], cliente)
        datos.update({"estado": "pendiente", "horario_id": horario["id"], "cliente_id": cliente["id"],  # type: ignore[index]
                      "total_estimado": resumen["total"], "paquete_id": (resumen["paquete"] or {}).get("id"),
                      "comentarios": "\n\n".join(t for t in (resumen_texto(resumen), datos.get("comentarios") or "") if t) or None})
        id_reservacion = ModelReservaciones().insertar(datos)
        if id_reservacion is None:
            ModelHorarios().liberar(int(horario["id_num"]))  # type: ignore[index]
            logger.error("ERROR 3001: no se registró la reservación de %s", datos["cliente_nombre"])
            return pantalla("", str(horario["fecha"]), datos,  # type: ignore[index]
                            ["No pudimos registrar su reservación, intente de nuevo."], cliente)
        vaciar()
        datos["fecha_texto"] = fecha_larga(str(datos["fecha_evento"]))
        avisar_cliente(datos, "pendiente")
        avisar_equipo(datos, url_absoluta(f"/admin/reservaciones/ver?id={id_reservacion}"))
        raise web.seeother(f"/reservacion?id={id_reservacion}")


class ReservacionConfirmada:

    def GET(self) -> Any:
        cliente = requiere_cliente()
        reservacion = ModelReservaciones().buscar(web.input(id="").id)
        # Cada cliente solo ve sus propias reservaciones
        if reservacion is None or reservacion.get("cliente_id") != cliente["id"]:
            raise web.notfound(str(render.no_encontrado("Reservación no encontrada", "/agendamiento", "Ir a agendamiento")))  # type: ignore[attr-defined]
        reservacion["fecha_texto"] = fecha_larga(str(reservacion["fecha_evento"]))
        total = float(reservacion.get("total_estimado") or 0)
        reservacion["total_texto"] = f"{total:,.0f}" if total == int(total) else f"{total:,.2f}"
        return render.reservacion(reservacion)  # type: ignore[attr-defined]
