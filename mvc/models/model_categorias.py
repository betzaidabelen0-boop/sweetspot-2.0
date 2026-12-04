"""Modelo de la tabla categorias."""
import logging
from typing import Any

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)


class ModelCategorias(ModelBase):

    def obtenerCategorias(self) -> list[dict[str, Any]]:
        try:
            # SELECT * FROM categorias ORDER BY nombre;
            registros = self.supabase.table("categorias").select("*").order("nombre").execute().data or []
            return [self.firmar(dict(r)) for r in registros]
        except Exception as error:
            logger.error("ERROR 201: %s", error)
            return []

    def obtenerCategoriasConTotal(self) -> list[dict[str, Any]]:
        try:
            registros = self.supabase.table("categorias").select("*").order("nombre").execute().data or []
            # SELECT categoria_id FROM productos WHERE disponible = TRUE;
            productos = self.supabase.table("productos").select("categoria_id").eq("disponible", True).execute().data or []
            categorias: list[dict[str, Any]] = []
            for registro in registros:
                fila = dict(registro)
                fila["total"] = sum(1 for p in productos if p["categoria_id"] == fila["id"])
                categorias.append(self.firmar(fila))
            return categorias
        except Exception as error:
            logger.error("ERROR 202: %s", error)
            return []
