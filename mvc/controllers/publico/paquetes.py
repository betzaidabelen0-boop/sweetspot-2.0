"""RF-09 - Lista pública de paquetes (solo disponible = TRUE)."""
import logging
from typing import Any

import web

from mvc.controllers.publico.carrito import dinero
from mvc.models.model_paquetes import ModelPaquetes
from mvc.controllers.publico.vista import render
from mvc.controllers.clientes.sesion import requiere_cliente

logger = logging.getLogger(__name__)



class Paquetes:

    def GET(self) -> Any:
        requiere_cliente()
        paquetes = ModelPaquetes().listar(solo_disponibles=True)
        for p in paquetes:
            p["precio_texto"] = dinero(float(p.get("precio") or 0))
        return render.paquetes(paquetes)  # type: ignore[attr-defined]
