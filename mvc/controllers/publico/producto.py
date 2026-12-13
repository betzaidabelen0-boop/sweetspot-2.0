"""Ficha de producto: /producto?id=<id firmado>."""
from typing import Any

import web

from mvc.controllers.publico.carrito import dinero, minimo_de
from mvc.models.model_productos import ModelProductos
from mvc.controllers.publico.vista import render
from mvc.controllers.clientes.sesion import requiere_cliente



class Producto:

    def GET(self) -> Any:
        requiere_cliente()
        entrada = web.input(id="")
        if not entrada.id:
            raise web.seeother('/productos')
        registros = ModelProductos().buscarProducto(entrada.id)
        if not registros or not registros[0].get("disponible"):
            raise web.notfound(str(render.no_encontrado("Producto no encontrado", "/productos", "Ver el catálogo")))  # type: ignore[attr-defined]
        producto = registros[0]
        precio = float(producto["precio"])
        minimo = minimo_de(producto)
        producto.update({"imagen": producto.get("fotografia") or "", "descripcion": producto.get("descripcion") or "",
                         "minimo": minimo, "precio_num": precio, "precio_texto": dinero(precio),
                         "subtotal_texto": dinero(precio * minimo)})
        return render.producto(producto)  # type: ignore[attr-defined]
