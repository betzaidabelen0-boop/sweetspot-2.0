"""Render único de las páginas públicas: el menú muestra «Entrar» o el nombre del cliente con sesión."""
import web

from mvc.controllers.clientes.sesion import cliente_actual

render = web.template.render('mvc/views/publico', base='template', globals={"cliente_actual": cliente_actual})
