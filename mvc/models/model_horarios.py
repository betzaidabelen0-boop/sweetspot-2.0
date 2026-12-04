"""Modelo de la tabla horarios_disponibles (RF-13 a RF-16)."""
import logging
from enum import Enum
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

ESTADOS = ("disponible", "lleno", "cerrado")


class ResultadoOperacion(str, Enum):
    EXITO = "exito"
    NO_ENCONTRADO = "no_encontrado"
    CAPACIDAD_AGOTADA = "capacidad_agotada"
    HORARIO_CERRADO = "horario_cerrado"
    CONFLICTO = "conflicto"
    CONTADOR_INCONSISTENTE = "contador_inconsistente"
    INVALIDO = "invalido"
    ERROR_COMUNICACION = "error_comunicacion"
    ERROR = "error"
    ERROR_PARCIAL = "error_parcial"


def resultado_error(error: Exception) -> ResultadoOperacion:
    """Clasifica errores de transporte sin depender de un cliente concreto."""
    modulo = type(error).__module__
    if isinstance(error, (ConnectionError, TimeoutError)) or modulo.startswith(
        ("httpx", "httpcore", "requests", "urllib3")
    ):
        return ResultadoOperacion.ERROR_COMUNICACION
    return ResultadoOperacion.ERROR


def registrar_error(codigo: int, error: Exception) -> None:
    """Registra solo el tipo para evitar exponer datos sensibles del cliente."""
    resultado = resultado_error(error)
    logger.error("ERROR %s (%s): %s", codigo, resultado.value, type(error).__name__)


class ModelHorarios(ModelBase):

    def listar(self, desde: str | None = None, hasta: str | None = None,
               solo_disponibles: bool = False) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM horarios_disponibles WHERE fecha BETWEEN ? AND ? ORDER BY fecha, hora_inicio;
            consulta = self.supabase.table("horarios_disponibles").select("*")
            if desde:
                consulta = consulta.gte("fecha", desde)
            if hasta:
                consulta = consulta.lte("fecha", hasta)
            if solo_disponibles:
                consulta = consulta.eq("estado", "disponible")
            registros = consulta.order("fecha").order("hora_inicio").execute().data or []
            return [self._preparar(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 801: %s", error)
            return []

    def _preparar(self, registro: dict[str, Any]) -> dict[str, Any]:
        fila = dict(registro)
        fila["id_num"] = fila["id"]
        fila["hora_inicio"] = str(fila.get("hora_inicio") or "")[:5]
        fila["hora_fin"] = str(fila.get("hora_fin") or "")[:5]
        return self.firmar(fila)

    def buscar(self, id_horario: str) -> dict[str, Any] | None:
        try:
            id_num = self.validar_hash(id_horario)
            if id_num is None:
                return None
            registros = self.supabase.table("horarios_disponibles").select("*").eq("id", id_num).execute().data or []
            return self._preparar(registros[0]) if registros else None
        except Exception as error:
            logger.error("ERROR 802: %s", error)
            return None

    def insertar(self, valores: dict[str, Any]) -> bool:
        try:
            return bool(self.supabase.table("horarios_disponibles").insert(valores).execute().data)
        except Exception as error:
            logger.error("ERROR 803: %s", error)
            return False

    def actualizar(self, id_horario: str, valores: dict[str, Any]) -> bool:
        try:
            id_num = self.validar_hash(id_horario)
            if id_num is None:
                return False
            return bool(self.supabase.table("horarios_disponibles").update(valores).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 804: %s", error)
            return False

    def borrar(self, id_horario: str) -> bool:
        try:
            id_num = self.validar_hash(id_horario)
            if id_num is None:
                return False
            return bool(self.supabase.table("horarios_disponibles").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 805: %s", error)
            return False

    def obtener_por_id(self, id_num: int) -> tuple[ResultadoOperacion, dict[str, Any] | None]:
        """Lee un horario por su id numérico y conserva la causa del fallo."""
        try:
            registros = (self.supabase.table("horarios_disponibles")
                         .select("*").eq("id", id_num).execute().data)
            if not registros:
                return ResultadoOperacion.NO_ENCONTRADO, None
            return ResultadoOperacion.EXITO, registros[0]
        except Exception as error:
            registrar_error(808, error)
            return resultado_error(error), None

    def ocupar_resultado(self, id_num: int) -> ResultadoOperacion:
        """Intenta ocupar una unidad con compare-and-swap sobre la fila leída."""
        estado_lectura, horario = self.obtener_por_id(id_num)
        if estado_lectura is not ResultadoOperacion.EXITO or horario is None:
            return estado_lectura
        try:
            estado_actual = horario["estado"]
            if estado_actual == "cerrado":
                return ResultadoOperacion.HORARIO_CERRADO
            if estado_actual not in ("disponible", "lleno"):
                return ResultadoOperacion.ERROR

            pedidos = int(horario["pedidos_actuales"])
            capacidad = int(horario["capacidad_maxima"])
            if pedidos < 0 or capacidad < 1 or pedidos > capacidad:
                return ResultadoOperacion.CONTADOR_INCONSISTENTE
            if (estado_actual == "lleno") != (pedidos >= capacidad):
                return ResultadoOperacion.CONTADOR_INCONSISTENTE
            if pedidos >= capacidad:
                return ResultadoOperacion.CAPACIDAD_AGOTADA

            nuevos_pedidos = pedidos + 1
            nuevo_estado = "lleno" if nuevos_pedidos >= capacidad else "disponible"
            consulta = (self.supabase.table("horarios_disponibles")
                        .update({"pedidos_actuales": nuevos_pedidos, "estado": nuevo_estado})
                        .eq("id", id_num)
                        .eq("pedidos_actuales", horario["pedidos_actuales"])
                        .eq("capacidad_maxima", horario["capacidad_maxima"])
                        .eq("estado", estado_actual))
            respuesta = consulta.select("*").execute()
            return ResultadoOperacion.EXITO if respuesta.data else ResultadoOperacion.CONFLICTO
        except Exception as error:
            registrar_error(809, error)
            return resultado_error(error)

    def ocupar(self, id_num: int) -> bool:
        """Interfaz booleana conservada para los controladores existentes."""
        return self.ocupar_resultado(id_num) is ResultadoOperacion.EXITO

    def liberar_resultado(self, id_num: int | None) -> ResultadoOperacion:
        """Libera una unidad con compare-and-swap; el llamador debe validar la transición."""
        if id_num is None:
            return ResultadoOperacion.INVALIDO
        estado_lectura, horario = self.obtener_por_id(id_num)
        if estado_lectura is not ResultadoOperacion.EXITO or horario is None:
            return estado_lectura
        try:
            estado_actual = horario["estado"]
            pedidos = int(horario["pedidos_actuales"])
            capacidad = int(horario["capacidad_maxima"])
            if pedidos <= 0 or capacidad < 1 or pedidos > capacidad:
                return ResultadoOperacion.CONTADOR_INCONSISTENTE
            if estado_actual not in ESTADOS:
                return ResultadoOperacion.ERROR
            if estado_actual != "cerrado" and ((estado_actual == "lleno") != (pedidos >= capacidad)):
                return ResultadoOperacion.CONTADOR_INCONSISTENTE

            nuevos_pedidos = pedidos - 1
            if estado_actual == "cerrado":
                nuevo_estado = "cerrado"
            else:
                nuevo_estado = "lleno" if nuevos_pedidos >= capacidad else "disponible"
            consulta = (self.supabase.table("horarios_disponibles")
                        .update({"pedidos_actuales": nuevos_pedidos, "estado": nuevo_estado})
                        .eq("id", id_num)
                        .eq("pedidos_actuales", horario["pedidos_actuales"])
                        .eq("capacidad_maxima", horario["capacidad_maxima"])
                        .eq("estado", estado_actual))
            respuesta = consulta.select("*").execute()
            return ResultadoOperacion.EXITO if respuesta.data else ResultadoOperacion.CONFLICTO
        except Exception as error:
            registrar_error(810, error)
            return resultado_error(error)

    def liberar(self, id_num: int | None) -> None:
        """Interfaz heredada; nuevos llamadores deben comprobar liberar_resultado()."""
        resultado = self.liberar_resultado(id_num)
        if resultado is not ResultadoOperacion.EXITO:
            logger.error("ERROR 815: no se liberó el horario (%s)", resultado.value)
