"""Modelo de la tabla productos (RF-05 a RF-08)."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

CAMPOS = ("nombre", "categoria_id", "precio", "descripcion", "fotografia", "sabores", "ingredientes",
          "medidas_cantidad", "pedido_minimo", "capacidad_diaria", "anticipacion_dias", "disponible")


class ModelProductos(ModelBase):

    def _preparar(self, registro: dict[str, Any]) -> dict[str, Any]:
        fila = dict(registro)
        fila["categoria"] = (fila.pop("categorias", None) or {}).get("nombre", "")
        return self.firmar(fila, "categoria_id")

    def obtenerProductos(self, id_categoria: str = "", buscar: str = "", orden: str = "recientes",
                         pagina: int = 1, por_pagina: int = 6,
                         solo_disponibles: bool = True) -> tuple[list[dict[str, Any]], int]:
        """Regresa los productos de la página y el total que coincide con los filtros."""
        try:
            # SELECT productos.*, categorias.nombre FROM productos JOIN categorias ...
            consulta = self.supabase.table("productos").select("*, categorias(nombre)", count="exact")  # type: ignore[arg-type]
            if solo_disponibles:
                consulta = consulta.eq("disponible", True)
            if id_categoria:
                id_cat = self.validar_hash(id_categoria)
                if id_cat is None:
                    return [], 0
                consulta = consulta.eq("categoria_id", id_cat)
            if buscar:
                consulta = consulta.ilike("nombre", f"%{buscar}%")
            if orden == "precio_menor":
                consulta = consulta.order("precio")
            elif orden == "precio_mayor":
                consulta = consulta.order("precio", desc=True)
            elif orden == "nombre":
                consulta = consulta.order("nombre")
            else:
                consulta = consulta.order("created_at", desc=True)
            inicio = (pagina - 1) * por_pagina
            respuesta = consulta.range(inicio, inicio + por_pagina - 1).execute()
            return [self._preparar(r) for r in (respuesta.data or [])], (respuesta.count or 0)
        except Exception as error:
            logger.error("ERROR 401: %s", error)
            return [], 0

    def listarTodos(self, solo_disponibles: bool = False) -> list[dict[str, Any]]:
        try:
            consulta = self.supabase.table("productos").select("*, categorias(nombre)").order("nombre")
            if solo_disponibles:
                consulta = consulta.eq("disponible", True)
            return [self._preparar(r) for r in (consulta.execute().data or [])]
        except Exception as error:
            logger.error("ERROR 402: %s", error)
            return []

    def buscarProducto(self, id_producto: str) -> list[dict[str, Any]]:
        try:
            id_num = self.validar_hash(id_producto)
            if id_num is None:
                return []
            # SELECT productos.*, categorias.nombre FROM productos ... WHERE productos.id = ?;
            registros = self.supabase.table("productos").select("*, categorias(nombre)").eq("id", id_num).execute().data or []
            return [self._preparar(r) for r in registros]
        except Exception as error:
            logger.error("ERROR 403: %s", error)
            return []

    def _datos(self, valores: dict[str, Any]) -> dict[str, Any]:
        datos = {c: valores[c] for c in CAMPOS if c in valores}
        if "categoria_id" in datos:
            datos["categoria_id"] = self.validar_hash(datos["categoria_id"])
        return datos

    def insertarProducto(self, valores: dict[str, Any]) -> bool:
        try:
            # INSERT INTO productos(...) VALUES(...);
            return bool(self.supabase.table("productos").insert(self._datos(valores)).execute().data)
        except Exception as error:
            logger.error("ERROR 404: %s", error)
            return False

    def actualizarProducto(self, id_producto: str, valores: dict[str, Any]) -> bool:
        try:
            id_num = self.validar_hash(id_producto)
            if id_num is None:
                return False
            # UPDATE productos SET ... WHERE id = ?;
            return bool(self.supabase.table("productos").update(self._datos(valores)).eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 405: %s", error)
            return False

    def borrarProducto(self, id_producto: str) -> bool:
        try:
            id_num = self.validar_hash(id_producto)
            if id_num is None:
                return False
            # Primero se quita de la composición de los paquetes
            self.supabase.table("paquete_productos").delete().eq("producto_id", id_num).execute()
            # DELETE FROM productos WHERE id = ?;
            return bool(self.supabase.table("productos").delete().eq("id", id_num).execute().data)
        except Exception as error:
            logger.error("ERROR 406: %s", error)
            return False
