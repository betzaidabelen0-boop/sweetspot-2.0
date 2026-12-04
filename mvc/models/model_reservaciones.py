"""Modelo de la tabla reservaciones (RF-17 a RF-20)."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase
from mvc.models.model_horarios import (
    ModelHorarios,
    ResultadoOperacion,
    registrar_error,
    resultado_error,
)

logger = logging.getLogger(__name__)

ESTADOS = ("pendiente", "confirmada", "rechazada", "cancelada", "completada")
ESTADOS_CONSUMEN = ("pendiente", "confirmada", "completada")
_CAMPOS_CAPACIDAD = ("estado", "horario_id", "fecha_evento", "hora_inicio", "hora_fin")
CAMPOS = ("cliente_nombre", "cliente_telefono", "cliente_correo", "nombre_evento", "tipo_evento", "estilo",
          "fecha_evento", "hora_inicio", "hora_fin", "num_invitados", "ubicacion", "ciudad", "municipio",
          "recinto", "codigo_postal", "tipo_espacio", "referencias", "paquete_id", "comentarios",
          "total_estimado", "estado", "horario_id")


class ModelReservaciones(ModelBase):

    def _preparar(self, registro: dict[str, Any]) -> dict[str, Any]:
        fila = dict(registro)
        fila["paquete"] = (fila.pop("paquetes", None) or {}).get("nombre", "")
        fila["horario_num"] = fila.get("horario_id")
        fila["hora_inicio"] = str(fila.get("hora_inicio") or "")[:5]
        fila["hora_fin"] = str(fila.get("hora_fin") or "")[:5]
        return self.firmar(fila, "paquete_id", "horario_id")

    def listar(self, estado: str = "", desde: str | None = None, hasta: str | None = None) -> list[dict[str, Any]]:
        try:
            # SELECT reservaciones.*, paquetes.nombre FROM reservaciones LEFT JOIN paquetes ... ORDER BY fecha_evento;
            consulta = self.supabase.table("reservaciones").select("*, paquetes(nombre)")
            if estado:
                consulta = consulta.eq("estado", estado)
            if desde:
                consulta = consulta.gte("fecha_evento", desde)
            if hasta:
                consulta = consulta.lte("fecha_evento", hasta)
            registros = consulta.order("fecha_evento").order("hora_inicio").execute().data or []
            return [self._preparar(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 901: %s", error)
            return []

    def buscar(self, id_reservacion: str) -> dict[str, Any] | None:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return None
            registros = self.supabase.table("reservaciones").select("*, paquetes(nombre)").eq("id", id_num).execute().data or []
            return self._preparar(registros[0]) if registros else None
        except Exception as error:
            logger.error("ERROR 902: %s", error)
            return None

    def _datos(self, valores: dict[str, Any]) -> dict[str, Any]:
        datos = {c: valores[c] for c in CAMPOS if c in valores}
        for campo in ("paquete_id", "horario_id"):
            if campo in datos:
                datos[campo] = self.validar_hash(datos[campo]) if datos[campo] else None
        return datos

    def insertar(self, valores: dict[str, Any]) -> str | None:
        """Regresa el id firmado de la reservación nueva."""
        try:
            registros = self.supabase.table("reservaciones").insert(self._datos(valores)).execute().data or []
            return self.generar_hash(int(registros[0]["id"])) if registros else None
        except Exception as error:
            logger.error("ERROR 903: %s", error)
            return None

    def actualizar(self, id_reservacion: str, valores: dict[str, Any]) -> bool:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return False
            return bool(self.supabase.table("reservaciones").update(self._datos(valores)).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 904: %s", error)
            return False

    def borrar(self, id_reservacion: str) -> bool:
        try:
            id_num = self.validar_hash(id_reservacion)
            if id_num is None:
                return False
            return bool(self.supabase.table("reservaciones").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 905: %s", error)
            return False

    @staticmethod
    def _consume(estado: str) -> bool:
        return estado in ESTADOS_CONSUMEN

    @staticmethod
    def _mismo_valor_capacidad(campo: str, nuevo: Any, anterior: Any) -> bool:
        if campo in ("hora_inicio", "hora_fin"):
            return str(nuevo or "")[:5] == str(anterior or "")[:5]
        if campo == "fecha_evento":
            return str(nuevo or "") == str(anterior or "")
        return nuevo == anterior

    @staticmethod
    def _filtrar_valor(consulta: Any, campo: str, valor: Any) -> Any:
        return consulta.is_(campo, "null") if valor is None else consulta.eq(campo, valor)

    def _leer_por_id(self, id_num: int) -> tuple[ResultadoOperacion, dict[str, Any] | None]:
        try:
            registros = (self.supabase.table("reservaciones")
                         .select("*").eq("id", id_num).execute().data)
            if not registros:
                return ResultadoOperacion.NO_ENCONTRADO, None
            return ResultadoOperacion.EXITO, registros[0]
        except Exception as error:
            registrar_error(906, error)
            return resultado_error(error), None

    def _actualizar_condicional(
        self, id_num: int, actual: dict[str, Any], datos: dict[str, Any]
    ) -> ResultadoOperacion:
        try:
            consulta = self.supabase.table("reservaciones").update(datos).eq("id", id_num)
            for campo in _CAMPOS_CAPACIDAD:
                consulta = self._filtrar_valor(consulta, campo, actual.get(campo))
            respuesta = consulta.select("*").execute()
            return ResultadoOperacion.EXITO if respuesta.data else ResultadoOperacion.CONFLICTO
        except Exception as error:
            registrar_error(907, error)
            return resultado_error(error)

    def _compensar_ocupacion(self, horario_id: int) -> ResultadoOperacion:
        resultado = ModelHorarios().liberar_resultado(horario_id)
        if resultado is not ResultadoOperacion.EXITO:
            logger.error("ERROR 908: falló la compensación de ocupación (%s)", resultado.value)
            return ResultadoOperacion.ERROR_PARCIAL
        return ResultadoOperacion.EXITO

    def insertar_con_capacidad(
        self, valores: dict[str, Any]
    ) -> tuple[ResultadoOperacion, str | None]:
        """Crea desde el modelo y compensa una ocupación si el INSERT falla claramente.

        No es una transacción: un fallo de transporte después de enviar el INSERT
        puede dejar incierto si PostgreSQL confirmó la fila.
        """
        horario_hash = valores.get("horario_id")
        horario_id = self.validar_hash(horario_hash) if horario_hash else None
        if horario_id is None:
            return ResultadoOperacion.INVALIDO, None

        datos = self._datos(valores)
        if valores.get("paquete_id") and datos.get("paquete_id") is None:
            return ResultadoOperacion.INVALIDO, None
        estado = datos.get("estado") or "pendiente"
        if estado not in ESTADOS:
            return ResultadoOperacion.INVALIDO, None

        modelo_horarios = ModelHorarios()
        estado_horario, horario = modelo_horarios.obtener_por_id(horario_id)
        if estado_horario is not ResultadoOperacion.EXITO or horario is None:
            return estado_horario, None
        if horario.get("estado") == "cerrado":
            return ResultadoOperacion.HORARIO_CERRADO, None
        if horario.get("estado") == "lleno":
            return ResultadoOperacion.CAPACIDAD_AGOTADA, None
        if horario.get("estado") != "disponible":
            return ResultadoOperacion.ERROR, None
        try:
            pedidos = int(horario["pedidos_actuales"])
            capacidad = int(horario["capacidad_maxima"])
        except (KeyError, TypeError, ValueError):
            return ResultadoOperacion.CONTADOR_INCONSISTENTE, None
        if pedidos < 0 or capacidad < 1 or pedidos > capacidad:
            return ResultadoOperacion.CONTADOR_INCONSISTENTE, None
        if pedidos >= capacidad:
            return ResultadoOperacion.CAPACIDAD_AGOTADA, None

        datos.update({
            "horario_id": horario_id,
            "fecha_evento": horario["fecha"],
            "hora_inicio": horario["hora_inicio"],
            "hora_fin": horario["hora_fin"],
            "estado": estado,
        })

        ocupa = self._consume(estado)
        if ocupa:
            resultado = modelo_horarios.ocupar_resultado(horario_id)
            if resultado is not ResultadoOperacion.EXITO:
                return resultado, None

        try:
            registros = (self.supabase.table("reservaciones")
                         .insert(datos).select("*").execute().data)
            if not registros or registros[0].get("id") is None:
                if ocupa:
                    logger.error("ERROR 909: respuesta de INSERT ambigua; no se compensó la ocupación")
                    return ResultadoOperacion.ERROR_PARCIAL, None
                return ResultadoOperacion.ERROR, None
            return ResultadoOperacion.EXITO, self.generar_hash(int(registros[0]["id"]))
        except Exception as error:
            registrar_error(910, error)
            resultado_error_insert = resultado_error(error)
            if ocupa and resultado_error_insert is not ResultadoOperacion.ERROR_COMUNICACION:
                compensacion = self._compensar_ocupacion(horario_id)
                if compensacion is not ResultadoOperacion.EXITO:
                    return compensacion, None
            elif ocupa:
                logger.error("ERROR 911: resultado del INSERT incierto; no se compensó la ocupación")
                return ResultadoOperacion.ERROR_PARCIAL, None
            return resultado_error_insert, None

    def actualizar_con_capacidad(
        self, id_reservacion: str, valores: dict[str, Any]
    ) -> ResultadoOperacion:
        """Actualiza con CAS; solo compensa si la respuesta confirma cero filas."""
        id_num = self.validar_hash(id_reservacion)
        if id_num is None:
            return ResultadoOperacion.INVALIDO
        estado_lectura, actual = self._leer_por_id(id_num)
        if estado_lectura is not ResultadoOperacion.EXITO or actual is None:
            return estado_lectura
        if actual.get("estado") not in ESTADOS:
            return ResultadoOperacion.ERROR

        datos = self._datos(valores)
        if valores.get("paquete_id") and datos.get("paquete_id") is None:
            return ResultadoOperacion.INVALIDO
        if "estado" in datos and datos["estado"] not in ESTADOS:
            return ResultadoOperacion.INVALIDO

        actual_horario_id = actual.get("horario_id")
        nuevo_estado = datos.get("estado", actual["estado"])
        nuevo_horario_id = datos.get("horario_id", actual_horario_id)

        if actual_horario_id is None:
            for campo in _CAMPOS_CAPACIDAD:
                if campo in datos and not self._mismo_valor_capacidad(
                    campo, datos[campo], actual.get(campo)
                ):
                    return ResultadoOperacion.INVALIDO
                datos.pop(campo, None)
            if not datos:
                return ResultadoOperacion.INVALIDO
            resultado = self._actualizar_condicional(id_num, actual, datos)
            return resultado

        if nuevo_horario_id is None:
            return ResultadoOperacion.INVALIDO
        if "horario_id" in valores and valores["horario_id"] and datos.get("horario_id") is None:
            return ResultadoOperacion.INVALIDO
        if nuevo_estado not in ESTADOS:
            return ResultadoOperacion.INVALIDO

        estado_horario, horario_destino = ModelHorarios().obtener_por_id(int(nuevo_horario_id))
        if estado_horario is not ResultadoOperacion.EXITO or horario_destino is None:
            return estado_horario

        datos["estado"] = nuevo_estado
        datos["horario_id"] = int(nuevo_horario_id)
        datos["fecha_evento"] = horario_destino["fecha"]
        datos["hora_inicio"] = horario_destino["hora_inicio"]
        datos["hora_fin"] = horario_destino["hora_fin"]

        consumia = self._consume(actual["estado"])
        consume = self._consume(nuevo_estado)
        cambia_horario = int(actual_horario_id) != int(nuevo_horario_id)
        ocupa_destino = consume and (not consumia or cambia_horario)
        libera_origen = consumia and (not consume or cambia_horario)

        if ocupa_destino:
            resultado = ModelHorarios().ocupar_resultado(int(nuevo_horario_id))
            if resultado is not ResultadoOperacion.EXITO:
                return resultado

        resultado = self._actualizar_condicional(id_num, actual, datos)
        if resultado is not ResultadoOperacion.EXITO:
            if ocupa_destino and resultado is ResultadoOperacion.CONFLICTO:
                compensacion = self._compensar_ocupacion(int(nuevo_horario_id))
                if compensacion is not ResultadoOperacion.EXITO:
                    return compensacion
            elif ocupa_destino:
                logger.error(
                    "ERROR 914: resultado incierto al actualizar reservación; "
                    "se conservó la ocupación destino. Verifique la reservación "
                    "y el contador antes de volver a intentar."
                )
                return ResultadoOperacion.ERROR_PARCIAL
            return resultado

        if libera_origen:
            resultado_liberacion = ModelHorarios().liberar_resultado(int(actual_horario_id))
            if resultado_liberacion is not ResultadoOperacion.EXITO:
                logger.error("ERROR 912: reservación actualizada pero falló la liberación (%s)",
                             resultado_liberacion.value)
                return ResultadoOperacion.ERROR_PARCIAL
        return ResultadoOperacion.EXITO

    def eliminar_con_capacidad(self, id_reservacion: str) -> ResultadoOperacion:
        """Elimina y libera con CAS; no elimina filas antiguas sin horario asociado."""
        id_num = self.validar_hash(id_reservacion)
        if id_num is None:
            return ResultadoOperacion.INVALIDO
        estado_lectura, actual = self._leer_por_id(id_num)
        if estado_lectura is not ResultadoOperacion.EXITO or actual is None:
            return estado_lectura
        if actual.get("estado") not in ESTADOS:
            return ResultadoOperacion.ERROR
        horario_id = actual.get("horario_id")
        if horario_id is None:
            return ResultadoOperacion.INVALIDO

        try:
            consulta = self.supabase.table("reservaciones").delete().eq("id", id_num)
            for campo in _CAMPOS_CAPACIDAD:
                consulta = self._filtrar_valor(consulta, campo, actual.get(campo))
            respuesta = consulta.select("*").execute()
            if not respuesta.data:
                return ResultadoOperacion.CONFLICTO
        except Exception as error:
            registrar_error(913, error)
            resultado = resultado_error(error)
            return (ResultadoOperacion.ERROR_PARCIAL
                    if resultado is ResultadoOperacion.ERROR_COMUNICACION
                    else resultado)

        if self._consume(actual["estado"]):
            resultado_liberacion = ModelHorarios().liberar_resultado(int(horario_id))
            if resultado_liberacion is not ResultadoOperacion.EXITO:
                logger.error("ERROR 914: reservación eliminada pero falló la liberación (%s)",
                             resultado_liberacion.value)
                return ResultadoOperacion.ERROR_PARCIAL
        return ResultadoOperacion.EXITO
