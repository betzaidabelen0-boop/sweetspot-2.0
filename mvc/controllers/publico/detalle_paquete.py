"""Detalle público de un paquete: /detalle_paquete?id=<id firmado>."""
from typing import Any

import web

from mvc.controllers.publico.carrito import dinero
from mvc.models.model_paquetes import ModelPaquetes
from mvc.controllers.publico.vista import render
from mvc.controllers.clientes.sesion import requiere_cliente



class DetallePaquete:

    def GET(self) -> Any:
        requiere_cliente()
        paquete = ModelPaquetes().buscar(web.input(id="").id)
        if paquete is None or not paquete.get("disponible"):
            raise web.notfound(str(render.no_encontrado("Paquete no encontrado", "/paquetes", "Ver paquetes")))  # type: ignore[attr-defined]
        paquete["precio_texto"] = dinero(float(paquete.get("precio") or 0))
        return render.detalle_paquete(paquete)  # type: ignore[attr-defined]
