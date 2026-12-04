"""Modelo de la tabla horarios_disponibles (RF-13 a RF-16)."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

ESTADOS = ("disponible", "lleno", "cerrado")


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

    def ocupar(self, id_num: int) -> bool:
        """Suma un pedido al horario; si llega a su capacidad pasa a "lleno"."""
        try:
            registros = self.supabase.table("horarios_disponibles").select("*").eq("id", id_num).execute().data or []
            if not registros or registros[0]["estado"] != "disponible":
                return False
            horario = registros[0]
            pedidos = int(horario["pedidos_actuales"]) + 1
            estado = "lleno" if pedidos >= int(horario["capacidad_maxima"]) else "disponible"
            # Solo se actualiza si nadie lo ocupó mientras tanto (mismo número de pedidos)
            respuesta = (self.supabase.table("horarios_disponibles")
                         .update({"pedidos_actuales": pedidos, "estado": estado})
                         .eq("id", id_num).eq("pedidos_actuales", horario["pedidos_actuales"]).execute())
            return bool(respuesta.data)
        except Exception as error:
            logger.error("ERROR 806: %s", error)
            return False

    def liberar(self, id_num: int | None) -> None:
        """Resta un pedido cuando una reservación se cancela o se borra."""
        try:
            if id_num is None:
                return
            registros = self.supabase.table("horarios_disponibles").select("*").eq("id", id_num).execute().data or []
            if not registros:
                return
            horario = registros[0]
            pedidos = max(0, int(horario["pedidos_actuales"]) - 1)
            estado = horario["estado"]
            if estado == "lleno" and pedidos < int(horario["capacidad_maxima"]):
                estado = "disponible"
            self.supabase.table("horarios_disponibles").update({"pedidos_actuales": pedidos, "estado": estado}).eq("id", id_num).execute()
        except Exception as error:
            logger.error("ERROR 807: %s", error)
