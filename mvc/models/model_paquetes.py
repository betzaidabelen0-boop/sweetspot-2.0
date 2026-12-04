"""Modelo de las tablas paquetes y paquete_productos (RF-09 a RF-12)."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

CAMPOS = ("nombre", "descripcion", "precio", "fotografia", "invitados_recomendados", "piezas_por_invitado", "disponible")


class ModelPaquetes(ModelBase):

    def listar(self, solo_disponibles: bool = False) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM paquetes [WHERE disponible = TRUE] ORDER BY precio;
            consulta = self.supabase.table("paquetes").select("*").order("precio")
            if solo_disponibles:
                consulta = consulta.eq("disponible", True)
            return [self.firmar(dict(r)) for r in (consulta.execute().data or [])]
        except Exception as error:
            logger.error("ERROR 701: %s", error)
            return []

    def buscar(self, id_paquete: str) -> dict[str, Any] | None:
        """Regresa el paquete con su composición (productos y cantidades)."""
        try:
            id_num = self.validar_hash(id_paquete)
            if id_num is None:
                return None
            registros = self.supabase.table("paquetes").select("*").eq("id", id_num).execute().data or []
            if not registros:
                return None
            paquete = dict(registros[0])
            composicion = (self.supabase.table("paquete_productos")
                           .select("producto_id, cantidad, productos(nombre, precio)")
                           .eq("paquete_id", id_num).execute().data or [])
            paquete["productos"] = [{
                "producto_id": self.generar_hash(int(c["producto_id"])),
                "cantidad": c["cantidad"],
                "nombre": (c.get("productos") or {}).get("nombre", ""),
                "precio": float((c.get("productos") or {}).get("precio") or 0),
            } for c in composicion]
            return self.firmar(paquete)
        except Exception as error:
            logger.error("ERROR 702: %s", error)
            return None

    def _guardar_composicion(self, id_num: int, composicion: list[tuple[str, int]]) -> None:
        self.supabase.table("paquete_productos").delete().eq("paquete_id", id_num).execute()
        filas = []
        for id_producto, cantidad in composicion:
            producto_id = self.validar_hash(id_producto)
            if producto_id is not None and cantidad > 0:
                filas.append({"paquete_id": id_num, "producto_id": producto_id, "cantidad": cantidad})
        if filas:
            self.supabase.table("paquete_productos").insert(filas).execute()

    def insertar(self, valores: dict[str, Any], composicion: list[tuple[str, int]]) -> bool:
        try:
            datos = {c: valores[c] for c in CAMPOS if c in valores}
            registros = self.supabase.table("paquetes").insert(datos).execute().data or []
            if not registros:
                return False
            self._guardar_composicion(int(registros[0]["id"]), composicion)
            return True
        except Exception as error:
            logger.error("ERROR 703: %s", error)
            return False

    def actualizar(self, id_paquete: str, valores: dict[str, Any], composicion: list[tuple[str, int]]) -> bool:
        try:
            id_num = self.validar_hash(id_paquete)
            if id_num is None:
                return False
            datos = {c: valores[c] for c in CAMPOS if c in valores}
            if not self.supabase.table("paquetes").update(datos).eq("id", id_num).execute().data:
                return False
            self._guardar_composicion(id_num, composicion)
            return True
        except Exception as error:
            logger.error("ERROR 704: %s", error)
            return False

    def borrar(self, id_paquete: str) -> bool:
        """RF-12: las reservaciones que lo usaban se conservan con paquete_id en NULL."""
        try:
            id_num = self.validar_hash(id_paquete)
            if id_num is None:
                return False
            self.supabase.table("reservaciones").update({"paquete_id": None}).eq("paquete_id", id_num).execute()
            self.supabase.table("paquete_productos").delete().eq("paquete_id", id_num).execute()
            return bool(self.supabase.table("paquetes").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 705: %s", error)
            return False
