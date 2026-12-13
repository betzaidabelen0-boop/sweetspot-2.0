"""RF03 - Página de bienvenida del panel."""
import logging
from datetime import timedelta
from typing import Any

from mvc.controllers.admin.base import fecha_corta, render, requiere_sesion
from mvc.controllers.calendario import hoy as hoy_local
from mvc.models.model_horarios import ModelHorarios
from mvc.models.model_reservaciones import ModelReservaciones

logger = logging.getLogger(__name__)


class AdminIndex:

    def GET(self) -> Any:
        usuario = requiere_sesion()
        try:
            hoy = hoy_local()
            proximas = ModelReservaciones().listar(desde=hoy.isoformat())
            for r in proximas:
                r["fecha_texto"] = fecha_corta(r.get("fecha_evento"))
            horarios = ModelHorarios().listar(desde=hoy.isoformat(), hasta=(hoy + timedelta(days=30)).isoformat(), solo_disponibles=True)
            datos = {
                "usuario": usuario,
                "pendientes": sum(1 for r in proximas if r.get("estado") == "pendiente"),
                "proximas": proximas[:6],
                "total_proximas": len(proximas),
                "horarios_libres": len(horarios),
            }
        except Exception as error:
            logger.error("ERROR 1301: %s", error)
            datos = {"usuario": usuario, "pendientes": 0, "proximas": [], "total_proximas": 0, "horarios_libres": 0}
        return render.index(datos)
