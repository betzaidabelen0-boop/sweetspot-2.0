"""Modelo de la tabla configuracion (una sola fila): límites de trabajo del equipo.

Si la tabla no existe o no se puede leer, se usan los valores por defecto para que el sitio siga funcionando.
"""
import logging

from mvc.models.model_base import ModelBase

logger = logging.getLogger(__name__)

MONTAJES_POR_DIA = 2   # cuántas mesas puede montar el equipo en un mismo día


class ModelConfiguracion(ModelBase):

    def montajes_max_por_dia(self) -> int:
        try:
            registros = self.supabase.table("configuracion").select("montajes_max_por_dia").eq("id", 1).execute().data or []
            valor = int(registros[0]["montajes_max_por_dia"]) if registros else MONTAJES_POR_DIA
            return valor if valor > 0 else MONTAJES_POR_DIA
        except Exception as error:
            logger.warning("ERROR 3301: no se leyó configuracion, se usa %s montajes por día: %s", MONTAJES_POR_DIA, error)
            return MONTAJES_POR_DIA
