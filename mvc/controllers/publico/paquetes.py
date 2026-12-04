"""RF-09 - Lista pública de paquetes (solo disponible = TRUE)."""
import logging
from typing import Any

import web

from mvc.controllers.publico.carrito import dinero
from mvc.models.model_paquetes import ModelPaquetes

logger = logging.getLogger(__name__)

render = web.template.render('mvc/views/publico', base='template')


class Paquetes:

    def GET(self) -> Any:
        paquetes = ModelPaquetes().listar(solo_disponibles=True)
        for p in paquetes:
            p["precio_texto"] = dinero(float(p.get("precio") or 0))
        return render.paquetes(paquetes)  # type: ignore[attr-defined]
