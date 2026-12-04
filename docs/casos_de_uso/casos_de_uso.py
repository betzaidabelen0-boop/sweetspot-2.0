"""Genera docs/Casos_de_uso_SweetsPot.pdf (HTML + SVG impreso con Chromium).

Uso:  python docs/casos_de_uso/casos_de_uso.py
"""
import html
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA_HTML = os.path.join(AQUI, "casos_de_uso.html")
SALIDA_PDF = os.path.join(AQUI, "..", "Casos_de_uso_SweetsPot.pdf")

VINO, ROSA, CARBON, GRIS = "#73324f", "#f1c4be", "#2f2928", "#786f6b"

# ----------------------------------------------------------------------------
# Casos de uso: (id, nombre, actor, rf, pre, flujo, alternos, post)
# ----------------------------------------------------------------------------
MODULOS = [
    {
        "nombre": "Módulo 1 · Autenticación y sesiones",
        "actores": ["Administrador"],
        "casos": [
            ("CU-01", "Iniciar sesión", "Administrador", "RF01 (Agenda) · RNT01",
             "El usuario está registrado en la tabla usuarios.",
             ["El administrador abre /login (enlace «Mi cuenta»).",
              "Escribe su correo y contraseña y presiona «Entrar».",
              "El controlador login.py compara la contraseña con el hash PBKDF2-SHA256 guardado.",
              "Si coinciden, genera un token aleatorio, lo registra en sesiones_abiertas con 8 h de vigencia y lo guarda en la sesión de web.py (cookie httponly).",
              "Redirige a la página de bienvenida /admin."],
             ["3a. Credenciales inválidas: permanece en /login y muestra «Credenciales incorrectas, verifique sus datos».",
              "4a. No se pudo registrar el token: muestra «No fue posible iniciar sesión, intente de nuevo»."],
             "Existe una sesión activa registrada en Supabase."),
            ("CU-02", "Cerrar sesión", "Administrador", "RF02 (Agenda)",
             "El administrador tiene una sesión activa.",
             ["Selecciona «Cerrar sesión» en el menú lateral.",
              "El controlador cerrar_sesion.py borra el token de sesiones_abiertas (y limpia las sesiones vencidas).",
              "Destruye la sesión local y redirige a /login."],
             ["—"],
             "El token deja de ser válido: cualquier enlace del panel vuelve a pedir login."),
            ("CU-03", "Validar sesión (incluido)", "Sistema", "RNT01 · RTT05",
             "Se solicita cualquier ruta /admin/*.",
             ["Antes de ejecutar el controlador se lee el token de la sesión de web.py.",
              "Se consulta sesiones_abiertas: el token debe existir y no haber expirado.",
              "Si es válido, el controlador continúa."],
             ["2a. No hay token, fue borrado o venció: se destruye la sesión y se redirige inmediatamente a /login."],
             "Solo usuarios autenticados acceden al panel, aunque conozcan los enlaces."),
        ],
    },
    {
        "nombre": "Módulo de usuarios",
        "actores": ["Administrador"],
        "casos": [
            ("CU-04", "Listar usuarios", "Administrador", "RF-01",
             "Sesión válida (CU-03).",
             ["Entra a «Usuarios».", "El sistema consulta la tabla usuarios y firma cada id (id:HMAC).",
              "Muestra correo, rol y fecha de registro, con enlaces Ver / Editar / Eliminar."],
             ["2a. No hay registros: muestra «Aún no hay usuarios registrados»."], "—"),
            ("CU-05", "Agregar usuario", "Administrador", "RF-02",
             "Sesión válida.",
             ["Presiona «Agregar usuario +».", "Captura correo, contraseña y rol (admin por defecto).",
              "Presiona «Agregar usuario».", "El sistema valida que el correo sea obligatorio, válido y no repetido, y que la contraseña tenga 8+ caracteres.",
              "Guarda el usuario con la contraseña en hash y muestra «Usuario insertado correctamente»."],
             ["4a. Datos inválidos o correo repetido: vuelve al formulario con la lista de errores.",
              "2a. «Cancelar»: regresa a la lista sin guardar."], "El nuevo usuario puede iniciar sesión."),
            ("CU-06", "Actualizar usuario", "Administrador", "RF-03",
             "Sesión válida; enlace con id firmado.",
             ["Presiona «Editar» en un usuario.", "El sistema valida la firma del id y carga los datos.",
              "Modifica correo, rol o contraseña (opcional) y presiona «Guardar cambios».",
              "Valida de nuevo la firma y los datos y guarda.", "Muestra «Usuario actualizado correctamente»."],
             ["2a. Firma alterada o usuario inexistente: «Usuario no encontrado» con enlace a la lista.",
              "4a. Correo repetido o vacío: muestra los errores.", "3a. «Cancelar»: regresa sin guardar."],
             "El cambio queda guardado."),
            ("CU-07", "Eliminar usuario", "Administrador", "RF-04",
             "Sesión válida; enlace con id firmado.",
             ["Presiona «Eliminar».", "El sistema muestra los datos en modo lectura y pide confirmación.",
              "Presiona «Eliminar» y confirma en el cuadro de diálogo.",
              "Se borran sus sesiones abiertas y el registro.", "Muestra «Usuario eliminado correctamente»."],
             ["1a. Firma alterada: «Usuario no encontrado».", "3a. Es el usuario con la sesión actual: no se permite.",
              "3b. «Cancelar»: regresa sin borrar."], "El usuario deja de aparecer en la lista y no puede entrar."),
        ],
    },
    {
        "nombre": "Módulo de productos (catálogo)",
        "actores": ["Cliente", "Administrador"],
        "casos": [
            ("CU-08", "Consultar catálogo", "Cliente", "RF-05",
             "—",
             ["Entra a «Productos».", "El sistema muestra solo productos con disponible = TRUE: foto, nombre, categoría, medidas/cantidad y precio.",
              "Puede buscar por nombre, filtrar por categoría, ordenar y paginar."],
             ["2a. Sin coincidencias: «No encontramos productos»."], "—"),
            ("CU-09", "Ver producto y agregar al carrito", "Cliente", "RF-05",
             "El producto está disponible.",
             ["Abre la ficha /producto?id=id:HMAC.", "Ajusta la cantidad (no menor al pedido mínimo).",
              "Presiona «Agregar a mi carrito +»; el carrito se guarda en una cookie con ids firmados."],
             ["1a. Firma alterada o producto oculto: «Producto no encontrado» (HTTP 404)."], "El producto queda en el carrito."),
            ("CU-10", "Listar productos (panel)", "Administrador", "RF-05",
             "Sesión válida.", ["Entra a «Productos» del panel.", "Ve todos los productos, incluidos los ocultos, con su estado de publicación."],
             ["—"], "—"),
            ("CU-11", "Agregar producto", "Administrador", "RF-06",
             "Sesión válida.",
             ["Presiona «Nuevo producto +».", "Captura nombre, categoría, precio y opcionales (descripción, ingredientes, medidas, mínimo, foto).",
              "Presiona «Agregar producto».", "Se valida: nombre, categoría y precio obligatorios; precio ≥ 0; foto .jpg/.jpeg/.png/.webp ≤ 5 MB.",
              "La foto se guarda en static/fotos/ con prefijo de tiempo y se inserta el registro (disponible = TRUE por defecto)."],
             ["4a. Datos inválidos: muestra los errores.", "4b. Extensión no permitida: muestra el error y no guarda."],
             "El producto aparece en el catálogo."),
            ("CU-12", "Actualizar producto", "Administrador", "RF-07",
             "Sesión válida; id firmado.",
             ["Presiona «Editar».", "Modifica los datos o la disponibilidad (Activo/Oculto) y presiona «Guardar cambios».",
              "Si se subió una foto nueva, se guarda y se borra la anterior de static/fotos/."],
             ["1a. Firma alterada: «Producto no encontrado».", "2a. Validación fallida: muestra los errores."],
             "El cambio se refleja en el catálogo."),
            ("CU-13", "Eliminar producto", "Administrador", "RF-08",
             "Sesión válida; id firmado.",
             ["Presiona «Eliminar».", "Revisa los datos en modo lectura y confirma.",
              "Se quita de la composición de paquetes, se borra el registro y su foto."],
             ["1a. Firma alterada: «Producto no encontrado».", "2a. «Cancelar»: regresa sin borrar."],
             "El producto deja de mostrarse en el catálogo."),
        ],
    },
    {
        "nombre": "Módulo de paquetes",
        "actores": ["Cliente", "Administrador"],
        "casos": [
            ("CU-14", "Consultar paquetes", "Cliente", "RF-09",
             "—", ["Entra a «Servicios y paquetes».", "Ve foto, nombre, precio e invitados recomendados de los paquetes con disponible = TRUE.",
                   "Abre el detalle con la composición y puede agregarlo al carrito."],
             ["1a. Sin paquetes publicados: mensaje y enlace al catálogo.", "3a. Firma alterada: «Paquete no encontrado»."], "—"),
            ("CU-15", "Agregar paquete", "Administrador", "RF-10",
             "Sesión válida.",
             ["Presiona «Nuevo paquete +».", "Captura nombre, precio, invitados, piezas por invitado, foto y la composición (productos y cantidades).",
              "Presiona «Agregar paquete».", "Se valida nombre y precio (≥ 0) y se guarda el paquete y su composición."],
             ["4a. Datos inválidos: muestra los errores."], "El paquete aparece en la lista (disponible por defecto)."),
            ("CU-16", "Actualizar paquete", "Administrador", "RF-11",
             "Sesión válida; id firmado.", ["Presiona «Editar».", "Modifica datos, disponibilidad o composición y guarda."],
             ["1a. Firma alterada: «Paquete no encontrado».", "2a. Validación fallida: muestra los errores."],
             "El cambio se refleja en la lista de paquetes."),
            ("CU-17", "Eliminar paquete", "Administrador", "RF-12",
             "Sesión válida; id firmado.",
             ["Presiona «Eliminar» y confirma.", "Las reservaciones que lo usaban se actualizan con paquete_id = NULL.",
              "Se borra su composición, el registro y su foto."],
             ["1a. Firma alterada: «Paquete no encontrado».", "1b. «Cancelar»: regresa sin borrar."],
             "Las reservaciones se conservan sin paquete."),
        ],
    },
    {
        "nombre": "Módulo de horarios",
        "actores": ["Cliente", "Administrador"],
        "casos": [
            ("CU-18", "Consultar disponibilidad", "Cliente", "RF-13",
             "—", ["Entra a «Agendamiento».", "El calendario marca los días con horarios en estado «disponible».",
                   "Elige un día y ve sus horarios."], ["2a. Mes sin horarios: los días aparecen como «Sin horario»."], "—"),
            ("CU-19", "Listar horarios (calendario del panel)", "Administrador", "RF-13",
             "Sesión válida.", ["Entra a «Calendario y horarios».",
                                "Ve el mes con horarios y eventos por día, y la tabla con fecha, inicio, fin, capacidad máxima, pedidos actuales y estado."],
             ["—"], "—"),
            ("CU-20", "Agregar horario", "Administrador", "RF-14",
             "Sesión válida.", ["Presiona «Agregar horario +».", "Captura fecha, hora de inicio y fin (capacidad 1, pedidos 0 y estado disponible por defecto).",
                                "Se valida que la hora de fin sea posterior a la de inicio y se guarda."],
             ["3a. Campos vacíos o rango inválido: muestra los errores."], "El horario se ofrece a los clientes."),
            ("CU-21", "Actualizar horario", "Administrador", "RF-15",
             "Sesión válida; id firmado.", ["Presiona «Editar».", "Modifica los datos y guarda; si los pedidos alcanzan la capacidad pasa a «lleno»."],
             ["1a. Firma alterada: «Horario no encontrado»."], "El cambio queda guardado."),
            ("CU-22", "Eliminar horario", "Administrador", "RF-16",
             "Sesión válida; id firmado.", ["Presiona «Eliminar», revisa los datos y confirma."],
             ["1a. Firma alterada: «Horario no encontrado».", "1b. «Cancelar»: regresa sin borrar."], "El horario deja de aparecer."),
        ],
    },
    {
        "nombre": "Módulo de reservaciones",
        "actores": ["Cliente", "Administrador"],
        "casos": [
            ("CU-23", "Armar cotización (carrito y complementos)", "Cliente", "RF-18",
             "—", ["Agrega productos y/o un paquete al carrito.", "Ajusta cantidades o quita artículos.",
                   "Elige complementos (frascos, letrero, etc.).", "El sistema calcula el total estimado."],
             ["1a. Carrito vacío: muestra enlaces a productos y paquetes."], "La cotización queda en cookies firmadas."),
            ("CU-24", "Registrar reservación", "Cliente", "RF-18",
             "Hay al menos un horario disponible.",
             ["En «Agendamiento» elige día y horario.", "Captura tipo de evento, invitados, dirección y sus datos de contacto.",
              "Presiona «Confirmar reservación».",
              "Se valida: nombre, teléfono, tipo de evento, fecha, hora y ubicación obligatorios; invitados > 0.",
              "Se ocupa el horario (pedidos + 1; «lleno» al llegar a la capacidad) y se guarda la reservación en estado «pendiente» con el detalle del pedido.",
              "Muestra la confirmación con la fecha, el horario y el total estimado."],
             ["4a. Datos inválidos: vuelve al formulario con los errores y lo capturado.",
              "5a. Otro cliente ocupó el horario al mismo tiempo: «Ese horario se acaba de ocupar. Elija otro»."],
             "Reservación pendiente; el carrito se vacía."),
            ("CU-25", "Listar reservaciones", "Administrador", "RF-17",
             "Sesión válida.", ["Entra a «Reservaciones».", "Ve cliente, tipo de evento, fecha, hora, invitados, ubicación, paquete y estado; puede filtrar por estado."],
             ["—"], "—"),
            ("CU-26", "Actualizar reservación", "Administrador", "RF-19",
             "Sesión válida; id firmado.",
             ["Presiona «Editar».", "Modifica datos y estado (pendiente, confirmada, rechazada, cancelada, completada) y guarda.",
              "Si pasa a cancelada o rechazada, el horario vuelve a quedar libre."],
             ["1a. Firma alterada: «Reservación no encontrada».", "2a. Invitados ≤ 0 u obligatorios vacíos: muestra los errores."],
             "El cambio queda guardado."),
            ("CU-27", "Eliminar reservación", "Administrador", "RF-20",
             "Sesión válida; id firmado.", ["Presiona «Eliminar», revisa los datos y confirma.", "Se borra y se libera su horario."],
             ["1a. Firma alterada: «Reservación no encontrada».", "1b. «Cancelar»: regresa sin borrar."],
             "La reservación deja de aparecer."),
        ],
    },
]


def actor_svg(x: float, y: float, nombre: str) -> str:
    return (f'<g stroke="{CARBON}" stroke-width="1.6" fill="none">'
            f'<circle cx="{x}" cy="{y}" r="11"/><line x1="{x}" y1="{y+11}" x2="{x}" y2="{y+46}"/>'
            f'<line x1="{x-20}" y1="{y+24}" x2="{x+20}" y2="{y+24}"/>'
            f'<line x1="{x}" y1="{y+46}" x2="{x-16}" y2="{y+72}"/><line x1="{x}" y1="{y+46}" x2="{x+16}" y2="{y+72}"/></g>'
            f'<text x="{x}" y="{y+92}" text-anchor="middle" font-size="13" fill="{CARBON}">{html.escape(nombre)}</text>')


def diagrama(modulo: dict) -> str:
    casos = modulo["casos"]
    actores = modulo["actores"]
    ancho, fila = 760, 54
    alto = max(260, 70 + fila * len(casos))
    caja_x, caja_w = 170, 420
    partes = [f'<svg viewBox="0 0 {ancho} {alto}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Inter, Arial, sans-serif">',
              f'<rect x="{caja_x}" y="20" width="{caja_w}" height="{alto-40}" rx="10" fill="#fffaf7" stroke="{VINO}" stroke-width="1.4"/>',
              f'<text x="{caja_x+14}" y="42" font-size="12" font-weight="600" fill="{VINO}">Sistema SweetsPot · {html.escape(modulo["nombre"].split("·")[-1].strip())}</text>']
    posiciones = {"Cliente": (70, alto / 2 - 50), "Administrador": (ancho - 70, alto / 2 - 50), "Sistema": (ancho - 70, alto / 2 - 50)}
    if actores == ["Administrador"]:
        posiciones["Administrador"] = (70, alto / 2 - 50)
    for a in actores:
        partes.append(actor_svg(*posiciones[a], a))
    for i, (cid, nombre, actor, *_rest) in enumerate(casos):
        cy = 75 + i * fila
        cx = caja_x + caja_w / 2
        partes.append(f'<ellipse cx="{cx}" cy="{cy}" rx="175" ry="21" fill="white" stroke="{VINO}" stroke-width="1.3"/>')
        partes.append(f'<text x="{cx}" y="{cy+4}" text-anchor="middle" font-size="12" fill="{CARBON}">{cid} · {html.escape(nombre)}</text>')
        if actor == "Sistema":
            # relación «include» desde el primer caso
            partes.append(f'<path d="M {cx+175} 75 C {cx+200} 75 {cx+200} {cy} {cx+175} {cy}" fill="none" stroke="{GRIS}" stroke-dasharray="5 4"/>')
            partes.append(f'<text x="{cx}" y="{cy+36}" text-anchor="middle" font-size="10" fill="{GRIS}">«include»: lo ejecutan todas las rutas /admin</text>')
            continue
        ax, ay = posiciones[actor]
        borde = cx - 175 if ax < cx else cx + 175
        partes.append(f'<line x1="{ax + (22 if ax < cx else -22)}" y1="{ay+30}" x2="{borde}" y2="{cy}" stroke="{CARBON}" stroke-width="1"/>')
    partes.append("</svg>")
    return "".join(partes)


def tabla_caso(caso: tuple) -> str:
    cid, nombre, actor, rf, pre, flujo, alternos, post = caso
    lista = "".join(f"<li>{html.escape(p)}</li>" for p in flujo)
    alt = "".join(f"<li>{html.escape(p)}</li>" for p in alternos)
    return f"""
    <table class="caso">
      <tr><th colspan="2" class="caso__titulo">{cid} · {html.escape(nombre)}</th></tr>
      <tr><th>Actor</th><td>{actor}</td></tr>
      <tr><th>Requerimiento</th><td>{rf}</td></tr>
      <tr><th>Precondición</th><td>{html.escape(pre)}</td></tr>
      <tr><th>Flujo principal</th><td><ol>{lista}</ol></td></tr>
      <tr><th>Flujos alternos</th><td><ul>{alt}</ul></td></tr>
      <tr><th>Postcondición</th><td>{html.escape(post)}</td></tr>
    </table>"""


EVALUACION = [
    ("1. Portada", "Pendiente del equipo", "Datos de la universidad, docente e integrantes: no salen del código."),
    ("2. Introducción, marco teórico y Kanban", "Pendiente del equipo", "Texto y tablero de actividades a cargo del equipo."),
    ("3. Casos de uso (diagramas UML por módulo)", "Cumple", "Este documento: 27 casos de uso en 6 módulos con sus diagramas."),
    ("4.1 Backend (lenguaje, prácticas, framework, MVC)", "Cumple", "Python 3.12+, web.py, MVC con controladores de acción única, tipado, try/except numerado y logging.getLogger(__name__) en cada módulo."),
    ("4.2 Frontend (HTML5, CSS3, JS vanilla, web.template.render)", "Cumple", "Vistas en mvc/views con el motor de web.py; CSS propio (base, componentes, público, admin)."),
    ("4.3 Servicios externos (Supabase)", "Cumple con una diferencia", "Base de datos PostgreSQL en Supabase vía SDK oficial y .env. El login valida contra la tabla usuarios (hash PBKDF2) en lugar de Supabase Auth, porque el alta de usuarios por el administrador (RF-02) no es posible con la llave pública cuando Supabase exige confirmar correo. Ver nota de seguridad."),
    ("4.4 Seguridad y .gitignore", "Cumple", "Rutas /admin protegidas con sesión validada contra sesiones_abiertas en cada petición; ids firmados id:HMAC-SHA256 en todas las URL; token anti-CSRF en formularios; cookies httponly; .env, sesiones/, app.log y fotos subidas excluidos de Git."),
    ("5. Requerimientos funcionales RF-01 a RF-20", "Cumple", "Los 20 RF están implementados (ver casos de uso)."),
    ("6. Diseño de la base de datos", "Parcial", "database/schema.sql agrega las tablas faltantes (sesiones_abiertas, horarios_disponibles). Falta que el equipo dibuje el diagrama entidad-relación completo y exporte el script de todas las tablas desde Supabase."),
    ("7. Mockups de cada módulo", "Cumple", "Las interfaces existentes más las nuevas en docs/interfaces/*.png."),
    ("8. Conclusiones individuales", "Pendiente del equipo", "Las escribe cada integrante."),
]


def generar_html() -> str:
    secciones = []
    for m in MODULOS:
        casos = "".join(tabla_caso(c) for c in m["casos"])
        secciones.append(f'<section class="modulo"><h2>{html.escape(m["nombre"])}</h2>'
                         f'<div class="diagrama">{diagrama(m)}</div>{casos}</section>')
    filas = "".join(f'<tr><td>{a}</td><td class="estado estado--{e.split()[0].lower()}">{e}</td><td>{html.escape(n)}</td></tr>'
                    for a, e, n in EVALUACION)
    total = sum(len(m["casos"]) for m in MODULOS)
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Casos de uso · SweetsPot</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
@page {{ size: Letter; margin: 18mm 16mm; }}
body {{ font: 10.5pt/1.5 Inter, Arial, sans-serif; color: {CARBON}; }}
h1, h2, h3 {{ font-family: "Cormorant Garamond", Georgia, serif; font-weight: 500; color: {CARBON}; }}
h1 {{ font-size: 34pt; margin: 0 0 4pt; }}
h2 {{ font-size: 20pt; margin: 0 0 10pt; padding-bottom: 4pt; border-bottom: 2px solid {VINO}; }}
.portada {{ height: 230mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }}
.portada .etiqueta {{ color: {VINO}; font-size: 9pt; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; }}
.portada p {{ color: {GRIS}; max-width: 120mm; }}
.indice td {{ padding: 2pt 10pt 2pt 0; }}
.modulo {{ page-break-before: always; }}
.diagrama {{ margin: 0 0 12pt; padding: 8pt; border: 1px solid {ROSA}; border-radius: 8pt; }}
.caso {{ width: 100%; border-collapse: collapse; margin: 0 0 12pt; page-break-inside: avoid; font-size: 9.5pt; }}
.caso th, .caso td {{ border: 1px solid #f1d6d0; padding: 4pt 7pt; text-align: left; vertical-align: top; }}
.caso th {{ width: 28mm; background: #fdf3ee; font-weight: 600; color: {VINO}; }}
.caso .caso__titulo {{ background: {VINO}; color: white; font-size: 11pt; width: auto; }}
.caso ol, .caso ul {{ margin: 0; padding-left: 14pt; }}
.eval {{ width: 100%; border-collapse: collapse; font-size: 9.5pt; }}
.eval th, .eval td {{ border: 1px solid #f1d6d0; padding: 5pt 7pt; text-align: left; vertical-align: top; }}
.eval th {{ background: #fdf3ee; color: {VINO}; }}
.estado {{ font-weight: 600; white-space: nowrap; }}
.estado--cumple {{ color: #3f7a54; }} .estado--parcial {{ color: #8a6420; }} .estado--pendiente {{ color: #a63a3a; }}
.veredicto {{ margin-top: 14pt; padding: 10pt 12pt; border-left: 4px solid {VINO}; background: #fdf3ee; }}
</style></head><body>
<section class="portada">
  <span class="etiqueta">Análisis y Diseño de Software · Proyecto final</span>
  <h1>SweetsPot</h1>
  <h3 style="font-size:18pt;margin:0 0 14pt">Casos de uso y evaluación del sistema</h3>
  <p>Aplicación web para cotizar y reservar mesas de dulces. Actores: <b>Cliente</b> (visitante del sitio) y
  <b>Administrador</b> (personal con acceso al panel). {total} casos de uso en {len(MODULOS)} módulos.</p>
  <table class="indice">{''.join(f'<tr><td>{html.escape(m["nombre"])}</td><td>{m["casos"][0][0]} – {m["casos"][-1][0]}</td></tr>' for m in MODULOS)}
  <tr><td>Evaluación frente a «proyecto_analisis_diseño»</td><td>Anexo</td></tr></table>
</section>
{''.join(secciones)}
<section class="modulo">
  <h2>Evaluación frente al documento «proyecto_analisis_diseño»</h2>
  <table class="eval"><tr><th>Sección del documento</th><th>Estado</th><th>Notas</th></tr>{filas}</table>
  <div class="veredicto">
    <b>Veredicto.</b> El sistema está listo en lo técnico: cubre los 20 requerimientos funcionales, la seguridad
    pedida (rutas privadas con sesión validada en Supabase e ids firmados con HMAC-SHA256) y la arquitectura MVC
    del documento de referencia. Para cumplir <i>todas</i> las expectativas del documento de entrega faltan piezas que
    no son de código: portada, introducción, marco teórico, Kanban, el diagrama entidad-relación completo y las
    conclusiones individuales. Además, el documento técnico pide Supabase Authentication; el sistema usa la tabla
    usuarios con contraseñas en hash, y conviene justificarlo en la sección 4.3 o cambiarlo si el profesor lo exige.
  </div>
  <h3 style="margin-top:14pt">Nota de seguridad para producción</h3>
  <p>Mientras la aplicación use la llave pública (publishable) de Supabase y las tablas no tengan RLS, cualquiera con
  esa llave puede leer y modificar la base directamente (incluidos los hash de contraseñas y los tokens de sesión). Antes de publicar:
  poner en el .env la llave secreta (sb_secret_…), activar RLS en todas las tablas sin políticas para el rol anónimo,
  y quitar las llaves del README.</p>
</section>
</body></html>"""


def main() -> None:
    with open(SALIDA_HTML, "w", encoding="utf-8") as archivo:
        archivo.write(generar_html())
    script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{SALIDA_HTML}', {{ waitUntil: 'networkidle' }});
  await p.pdf({{ path: '{os.path.abspath(SALIDA_PDF)}', format: 'Letter', printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#786f6b">SweetsPot · Casos de uso · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: {{ top: '16mm', bottom: '18mm', left: '14mm', right: '14mm' }} }});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", script], check=True)
    print("PDF generado en", os.path.abspath(SALIDA_PDF))


if __name__ == "__main__":
    sys.exit(main())
