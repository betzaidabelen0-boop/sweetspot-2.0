"""Genera docs/Documentacion_tecnica_SweetsPot.pdf: secciones 4 (RTT), 5 (RF) y 6 (base de datos).

Uso:  python docs/documentacion/generar_documentacion.py
"""
import html
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "docs", "casos_de_uso"))
from casos_de_uso import MODULOS  # noqa: E402  (reutiliza los flujos de los casos de uso)
sys.path.insert(0, AQUI)
import diagrama_er as er14  # noqa: E402  (diagrama E-R con las 14 tablas)

SALIDA_HTML = os.path.join(AQUI, "documentacion.html")
SALIDA_PDF = os.path.join(RAIZ, "docs", "Documentacion_tecnica_SweetsPot.pdf")
SQL = os.path.join(RAIZ, "database", "schema_completo.sql")

VINO, ROSA, CARBON, GRIS = "#73324f", "#f1c4be", "#2f2928", "#786f6b"

PORTADA = {
    "alumno": "Alejandro Rodríguez Ibarra",
    "carrera": "TICs 41",
    "profesor": "Salvador Hernández Mendoza",
    "materia": "Análisis y Diseño de Software",
    "fecha": "Diciembre de 2026",
}

E = html.escape

# ----------------------------------------------------------------------------
# 4. Requerimientos técnicos
# ----------------------------------------------------------------------------
RTT = [
    ("4.1 Backend", [
        ("Lenguaje", "Python 3.12 o superior, con anotaciones de tipo en modelos y funciones de seguridad."),
        ("Framework", "web.py 0.76: enrutamiento por tuplas (urls) en app.py, sesiones y motor de plantillas."),
        ("Arquitectura", "Patrón MVC. mvc/models: un modelo por tabla que hereda de ModelBase. mvc/controllers: "
                         "un controlador por acción (lista_, ver_, insertar_, actualizar_, borrar_) agrupados por módulo. "
                         "mvc/views: plantillas HTML."),
        ("Buenas prácticas", "Bloques try/except con códigos de error numerados (ERROR 100…), registro con "
                             "logging.getLogger(__name__) en el archivo app.log, validaciones separadas en archivos "
                             "validar_*.py, configuración en variables de entorno y ningún dato sensible en el código."),
    ]),
    ("4.2 Frontend", [
        ("Lenguajes", "HTML5 semántico, CSS3 propio (base, componentes, público y admin) y JavaScript vanilla solo donde se necesita."),
        ("Plantillas", "web.template.render con una plantilla base (template.html) para el sitio público y otra para el panel."),
        ("Diseño", "Interfaz adaptable a móvil y escritorio, tipografías Cormorant Garamond e Inter, paleta vino y rosa de la marca."),
        ("Páginas", "Público: inicio, catálogo, producto, paquetes, detalle de paquete, carrito, complementos, agendamiento y confirmación. "
                    "Panel: login, bienvenida y lista / ver / formulario / borrar de usuarios, productos, paquetes, horarios y reservaciones."),
    ]),
    ("4.3 Servicios externos y librerías", [
        ("Supabase", "Base de datos PostgreSQL en la nube, consultada con el SDK oficial de Python (supabase >= 2.10)."),
        ("python-dotenv", "Carga SUPABASE_URL, SUPABASE_KEY, SECRET_KEY y COOKIE_SEGURA desde el archivo .env."),
        ("Autenticación", "Los usuarios del panel se validan contra la tabla usuarios (contraseña en hash PBKDF2-SHA256) y la sesión "
                          "se registra en sesiones_abiertas. Se eligió en lugar de Supabase Auth porque el alta de usuarios por el "
                          "administrador (RF-02) no funciona con la llave pública cuando Supabase exige confirmar el correo."),
        ("Hospedaje", "Render (Web Service de Python) con las variables de entorno configuradas en su panel."),
    ]),
    ("4.4 Seguridad", [
        ("Rutas privadas", "Toda ruta /admin/* valida en cada petición que el token de la sesión exista y siga vigente en "
                           "sesiones_abiertas. Sin sesión redirige a /login aunque se conozca el enlace."),
        ("IDs firmados", "Ningún id viaja solo en una URL: se envía como id:HMAC-SHA256 con la SECRET_KEY. Si se altera el número o la "
                         "firma, el sistema responde «no encontrado» (protección contra IDOR)."),
        ("Contraseñas", "PBKDF2-SHA256 con 260 000 iteraciones y sal aleatoria; comparación en tiempo constante (hmac.compare_digest)."),
        ("Formularios", "Token anti-CSRF en cada formulario del panel."),
        ("Cookies y cabeceras", "Cookie de sesión httponly, SameSite=Lax y secure (COOKIE_SEGURA=1) en HTTPS; cabeceras X-Frame-Options: DENY, "
                                "X-Content-Type-Options: nosniff, Referrer-Policy y Cache-Control: no-store en el panel."),
        ("Base de datos", "En producción se usa la llave secreta de Supabase y RLS activado en todas las tablas, sin políticas para el rol anónimo."),
        ("Subida de fotos", "Solo .jpg, .jpeg, .png y .webp de hasta 5 MB, con nombre generado por el sistema."),
    ]),
]

GITIGNORE = [(".env", "Llaves de Supabase y SECRET_KEY"), ("__pycache__/, *.pyc", "Archivos compilados de Python"),
             (".venv/", "Entorno virtual"), ("sesiones/", "Archivos de sesión de web.py"),
             ("app.log", "Bitácora de errores"), ("static/fotos/*", "Fotos subidas por el administrador"),
             ("docs/…/*.html", "HTML intermedio con el que se generan los PDF")]

# ----------------------------------------------------------------------------
# 5. Requerimientos funcionales: (id, nombre, descripción, casos de uso)
# ----------------------------------------------------------------------------
RF = [
    ("Módulo 1 · Autenticación", [
        ("RF01", "Iniciar sesión", "El administrador accede al panel con su correo y contraseña; se crea una sesión con vigencia de 8 horas.", ["CU-01"]),
        ("RF02", "Cerrar sesión", "El administrador termina su sesión; el token se borra de la base de datos.", ["CU-02"]),
    ]),
    ("Módulo de usuarios", [
        ("RF-01", "Consultar usuarios", "Muestra la lista de usuarios del panel con su rol y fecha de registro.", ["CU-04"]),
        ("RF-02", "Agregar usuario", "Registra un nuevo usuario con correo único, rol y contraseña protegida con hash.", ["CU-05"]),
        ("RF-03", "Actualizar usuario", "Modifica el correo, el rol o la contraseña de un usuario.", ["CU-06"]),
        ("RF-04", "Eliminar usuario", "Borra un usuario previa confirmación; no permite borrar la cuenta en uso.", ["CU-07"]),
    ]),
    ("Módulo de productos", [
        ("RF-05", "Consultar productos", "El cliente ve el catálogo por categoría y el administrador la lista completa.", ["CU-08", "CU-10"]),
        ("RF-06", "Agregar producto", "Registra un producto con precio, categoría, fotografía y condiciones de pedido.", ["CU-11"]),
        ("RF-07", "Actualizar producto", "Modifica los datos o la fotografía de un producto.", ["CU-12"]),
        ("RF-08", "Eliminar producto", "Borra un producto y su fotografía previa confirmación.", ["CU-13"]),
    ]),
    ("Módulo de paquetes", [
        ("RF-09", "Consultar paquetes", "Muestra los paquetes de mesa armada con precio, invitados y composición.", ["CU-14"]),
        ("RF-10", "Agregar paquete", "Registra un paquete con su precio y los productos que lo integran.", ["CU-15"]),
        ("RF-11", "Actualizar paquete", "Modifica los datos y la composición de un paquete.", ["CU-16"]),
        ("RF-12", "Eliminar paquete", "Borra un paquete previa confirmación.", ["CU-17"]),
    ]),
    ("Módulo de horarios", [
        ("RF-13", "Consultar horarios", "El cliente ve las fechas disponibles y el administrador un calendario mensual.", ["CU-18", "CU-19"]),
        ("RF-14", "Agregar horario", "Registra una fecha con hora de inicio, hora de fin y capacidad.", ["CU-20"]),
        ("RF-15", "Actualizar horario", "Modifica un horario o lo cierra para que ya no se pueda reservar.", ["CU-21"]),
        ("RF-16", "Eliminar horario", "Borra un horario que no tenga reservaciones.", ["CU-22"]),
    ]),
    ("Módulo de reservaciones", [
        ("RF-17", "Consultar reservaciones", "Lista las reservaciones con filtro por estado.", ["CU-25"]),
        ("RF-18", "Registrar reservación", "El cliente arma su cotización y agenda su evento en un horario disponible.", ["CU-23", "CU-24"]),
        ("RF-19", "Actualizar reservación", "El administrador cambia el estado o los datos de una reservación.", ["CU-26"]),
        ("RF-20", "Eliminar reservación", "Borra una reservación y libera su horario.", ["CU-27"]),
    ]),
]

CASOS = {c[0]: c for m in MODULOS for c in m["casos"]}


def tabla_rf(rf: tuple) -> str:
    rid, nombre, desc, cus = rf
    casos = [CASOS[c] for c in cus]
    actores = ", ".join(dict.fromkeys(c[2] for c in casos))
    flujo, alternos = "", ""
    for c in casos:
        titulo = f"<p class='sub'>{c[0]} · {E(c[1])}</p>" if len(casos) > 1 else ""
        flujo += titulo + "<ol>" + "".join(f"<li>{E(p)}</li>" for p in c[5]) + "</ol>"
        alt = [a for a in c[6] if a != "—"]
        if alt:
            alternos += titulo + "<ul>" + "".join(f"<li>{E(a)}</li>" for a in alt) + "</ul>"
    return f"""
    <table class="ficha">
      <tr><th colspan="2" class="ficha__titulo">{rid} · {E(nombre)}</th></tr>
      <tr><th>Descripción</th><td>{E(desc)}</td></tr>
      <tr><th>Actor</th><td>{E(actores)}</td></tr>
      <tr><th>Precondición</th><td>{E(casos[0][4])}</td></tr>
      <tr><th>Flujo principal</th><td>{flujo}</td></tr>
      <tr><th>Flujo alterno</th><td>{alternos or 'Ninguno.'}</td></tr>
      <tr><th>Caso de uso</th><td>{', '.join(cus)}</td></tr>
    </table>"""


# ----------------------------------------------------------------------------
# 6. Diagrama entidad-relación
# ----------------------------------------------------------------------------
# campo: (nombre, tipo, clave)  clave = PK, FK, PK FK, UQ o ""
TABLAS = {
    "categorias": ((10, 10), [("id", "bigint", "PK"), ("nombre", "text", "UQ")]),
    "productos": ((260, 10), [("id", "bigint", "PK"), ("codigo", "text", ""), ("nombre", "text", ""),
                             ("descripcion", "text", ""), ("categoria_id", "bigint", "FK"), ("precio", "numeric", ""),
                             ("fotografia", "text", ""), ("sabores", "text", ""), ("ingredientes", "text", ""),
                             ("medidas_cantidad", "text", ""), ("pedido_minimo", "int", ""), ("capacidad_diaria", "int", ""),
                             ("anticipacion_dias", "int", ""), ("disponible", "bool", ""), ("created_at", "timestamptz", "")]),
    "paquete_productos": ((510, 10), [("paquete_id", "bigint", "PK FK"), ("producto_id", "bigint", "PK FK"),
                                      ("cantidad", "int", "")]),
    "paquetes": ((760, 10), [("id", "bigint", "PK"), ("codigo", "text", ""), ("nombre", "text", ""),
                            ("descripcion", "text", ""), ("precio", "numeric", ""), ("fotografia", "text", ""),
                            ("invitados_recomendados", "int", ""), ("piezas_por_invitado", "int", ""),
                            ("disponible", "bool", ""), ("created_at", "timestamptz", "")]),
    "usuarios": ((10, 330), [("id", "bigint", "PK"), ("email", "text", "UQ"), ("password_hash", "text", ""),
                            ("rol", "text", ""), ("created_at", "timestamptz", "")]),
    "sesiones_abiertas": ((260, 330), [("id", "bigint", "PK"), ("token", "text", "UQ"), ("usuario_id", "bigint", "FK"),
                                      ("email", "text", ""), ("created_at", "timestamptz", ""), ("expira", "timestamptz", "")]),
    "reservaciones": ((510, 330), [("id", "bigint", "PK"), ("cliente_nombre", "text", ""), ("cliente_telefono", "text", ""),
                                  ("cliente_correo", "text", ""), ("nombre_evento", "text", ""), ("tipo_evento", "text", ""),
                                  ("estilo", "text", ""), ("fecha_evento", "date", ""), ("hora_inicio", "time", ""),
                                  ("hora_fin", "time", ""), ("num_invitados", "int", ""), ("ubicacion", "text", ""),
                                  ("ciudad", "text", ""), ("municipio", "text", ""), ("recinto", "text", ""),
                                  ("codigo_postal", "text", ""), ("tipo_espacio", "text", ""), ("referencias", "text", ""),
                                  ("paquete_id", "bigint", "FK"), ("horario_id", "bigint", "FK"), ("comentarios", "text", ""),
                                  ("total_estimado", "numeric", ""), ("estado", "text", ""), ("created_at", "timestamptz", ""),
                                  ("updated_at", "timestamptz", "")]),
    "horarios_disponibles": ((760, 330), [("id", "bigint", "PK"), ("fecha", "date", ""), ("hora_inicio", "time", ""),
                                          ("hora_fin", "time", ""), ("capacidad_maxima", "int", ""),
                                          ("pedidos_actuales", "int", ""), ("estado", "text", ""),
                                          ("created_at", "timestamptz", "")]),
    "bloqueos": ((10, 500), [("id", "bigint", "PK"), ("fecha", "date", ""), ("motivo", "text", ""),
                            ("alcance", "text", ""), ("created_at", "timestamptz", "")]),
}
# (tabla_hija, campo_fk, tabla_padre, x de la línea vertical)
RELACIONES = [
    ("productos", "categoria_id", "categorias", 245),
    ("paquete_productos", "producto_id", "productos", 495),
    ("paquete_productos", "paquete_id", "paquetes", 745),
    ("sesiones_abiertas", "usuario_id", "usuarios", 245),
    ("reservaciones", "paquete_id", "paquetes", 752),
    ("reservaciones", "horario_id", "horarios_disponibles", 738),
]
ANCHO_T, CAB, FILA = 220, 26, 17


def y_campo(tabla: str, campo: str) -> float:
    (_, y), campos = TABLAS[tabla]
    i = [c[0] for c in campos].index(campo)
    return y + CAB + FILA * i + FILA / 2


def diagrama_er() -> str:
    alto = max(y + CAB + FILA * len(c) for (_, y), c in TABLAS.values()) + 12
    s = [f'<svg viewBox="0 0 990 {alto}" width="100%" xmlns="http://www.w3.org/2000/svg" font-family="Inter, Arial, sans-serif">']
    for hija, fk, padre, xm in RELACIONES:
        (xh, _), _c = TABLAS[hija]
        (xp, _), _c = TABLAS[padre]
        y1, y2 = y_campo(hija, fk), y_campo(padre, "id")
        if xh > xp:   # el padre está a la izquierda
            x1, x2, d = xh, xp + ANCHO_T, -1
        else:
            x1, x2, d = xh + ANCHO_T, xp, 1
        s.append(f'<path d="M {x1} {y1} H {xm} V {y2} H {x2}" fill="none" stroke="{VINO}" stroke-width="1.3"/>')
        # pata de gallo (muchos) en la hija y raya (uno) en el padre
        s.append(f'<path d="M {x1} {y1-5} L {x1+8*d} {y1} L {x1} {y1+5} M {x1} {y1} H {x1+8*d}" stroke="{VINO}" stroke-width="1.3" fill="none"/>')
        s.append(f'<path d="M {x2-6*d} {y2-5} V {y2+5}" stroke="{VINO}" stroke-width="1.3"/>')
    for nombre, ((x, y), campos) in TABLAS.items():
        h = CAB + FILA * len(campos)
        s.append(f'<rect x="{x}" y="{y}" width="{ANCHO_T}" height="{h}" rx="6" fill="white" stroke="{VINO}" stroke-width="1.3"/>')
        s.append(f'<path d="M {x} {y+6} a 6 6 0 0 1 6 -6 h {ANCHO_T-12} a 6 6 0 0 1 6 6 v {CAB-6} h -{ANCHO_T} z" fill="{VINO}"/>')
        s.append(f'<text x="{x+10}" y="{y+17}" font-size="12" font-weight="600" fill="white">{nombre}</text>')
        for i, (campo, tipo, clave) in enumerate(campos):
            fy = y + CAB + FILA * i
            if i % 2:
                s.append(f'<rect x="{x+1}" y="{fy}" width="{ANCHO_T-2}" height="{FILA}" fill="#fdf3ee"/>')
            peso = "600" if "PK" in clave else "400"
            s.append(f'<text x="{x+8}" y="{fy+12}" font-size="10.5" font-weight="{peso}" fill="{CARBON}">{campo}</text>')
            s.append(f'<text x="{x+150}" y="{fy+12}" font-size="9.5" fill="{GRIS}">{tipo}</text>')
            if clave:
                s.append(f'<text x="{x+ANCHO_T-8}" y="{fy+12}" font-size="8.5" font-weight="600" text-anchor="end" fill="{VINO}">{clave}</text>')
    s.append("</svg>")
    return "".join(s)


DICCIONARIO = [
    ("categorias", "Clasificación de los productos del catálogo.", "1 categoría tiene N productos."),
    ("productos", "Dulces que se venden por pieza o por paquete.", "Pertenece a 1 categoría; aparece en N paquetes."),
    ("paquetes", "Mesas de dulces armadas con precio cerrado.", "Contiene N productos; lo eligen N reservaciones."),
    ("paquete_productos", "Tabla intermedia N:M con la cantidad de cada producto en un paquete.", "Llave primaria compuesta (paquete_id, producto_id)."),
    ("usuarios", "Personal con acceso al panel (rol admin o empleado).", "1 usuario tiene N sesiones abiertas."),
    ("sesiones_abiertas", "Token de cada sesión activa y su fecha de expiración.", "Pertenece a 1 usuario."),
    ("horarios_disponibles", "Fechas y horas en que se pueden agendar eventos, con capacidad y estado.", "1 horario recibe N reservaciones."),
    ("reservaciones", "Eventos agendados por los clientes con su cotización y estado.", "Usa 1 paquete (opcional) y 1 horario."),
    ("bloqueos", "Días cerrados en la agenda (reservada para uso futuro).", "Sin relaciones."),
    ("servicios", "Servicios adicionales contratables (uso futuro).", "Se incluyen en N paquetes y N reservaciones."),
    ("paquete_servicios", "Tabla intermedia N:M entre paquetes y servicios (uso futuro).", "Llave primaria compuesta (paquete_id, servicio_id)."),
    ("configuracion", "Parámetros generales del negocio en un solo registro (uso futuro).", "Sin relaciones."),
    ("reservacion_items", "Productos de una reservación con su precio congelado (uso futuro).", "Pertenece a 1 reservación; referencia 1 producto."),
    ("reservacion_servicios", "Servicios de una reservación con su precio congelado (uso futuro).", "Pertenece a 1 reservación; referencia 1 servicio."),
]


def generar_html() -> str:
    rtt = ""
    for titulo, filas in RTT:
        rtt += f"<h3>{titulo}</h3><table class='tabla'>" + "".join(
            f"<tr><th>{E(a)}</th><td>{E(b)}</td></tr>" for a, b in filas) + "</table>"
    rtt += "<h3>Archivo .gitignore</h3><table class='tabla'><tr><th>Patrón</th><th>Motivo</th></tr>" + "".join(
        f"<tr><td><code>{E(a)}</code></td><td>{E(b)}</td></tr>" for a, b in GITIGNORE) + "</table>"

    rf = ""
    resumen = ""
    for modulo, lista in RF:
        rf += f"<h3 class='modulo'>{E(modulo)}</h3>" + "".join(tabla_rf(r) for r in lista)
        resumen += "".join(f"<tr><td>{r[0]}</td><td>{E(r[1])}</td><td>{E(modulo)}</td></tr>" for r in lista)

    dicc = "".join(f"<tr><td><code>{t}</code></td><td>{E(d)}</td><td>{E(r)}</td></tr>" for t, d, r in DICCIONARIO)
    with open(SQL, encoding="utf-8") as archivo:
        sql = E(archivo.read())
    p = PORTADA
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Documentación técnica · SweetsPot</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@400;600&family=JetBrains+Mono&display=swap" rel="stylesheet">
<style>
body {{ font: 10.5pt/1.5 Inter, Arial, sans-serif; color: {CARBON}; margin: 0; }}
h1, h2, h3 {{ font-family: "Cormorant Garamond", Georgia, serif; font-weight: 500; color: {CARBON}; }}
h2 {{ font-size: 22pt; margin: 0 0 10pt; padding-bottom: 4pt; border-bottom: 2px solid {VINO}; page-break-before: always; }}
h3 {{ font-size: 15pt; margin: 14pt 0 6pt; color: {VINO}; page-break-after: avoid; }}
code {{ font-family: "JetBrains Mono", monospace; font-size: 8.5pt; }}
.portada {{ height: 235mm; display: flex; flex-direction: column; justify-content: space-between; }}
.portada .etiqueta {{ color: {VINO}; font-size: 9pt; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; }}
.portada h1 {{ font-size: 46pt; margin: 6pt 0 0; }}
.portada .subtitulo {{ font-family: "Cormorant Garamond", serif; font-size: 20pt; color: {GRIS}; margin: 0; }}
.portada .raya {{ width: 60mm; height: 3px; background: {VINO}; margin: 14pt 0; }}
.datos {{ border-collapse: collapse; font-size: 11pt; }}
.datos th {{ text-align: left; color: {GRIS}; font-weight: 400; padding: 4pt 18pt 4pt 0; }}
.datos td {{ font-weight: 600; padding: 4pt 0; }}
.indice {{ font-size: 10.5pt; color: {GRIS}; }}
.tabla, .ficha {{ width: 100%; border-collapse: collapse; margin: 0 0 10pt; font-size: 9.5pt; }}
.tabla th, .tabla td, .ficha th, .ficha td {{ border: 1px solid #f1d6d0; padding: 4pt 7pt; text-align: left; vertical-align: top; }}
.tabla th, .ficha th {{ width: 34mm; background: #fdf3ee; color: {VINO}; font-weight: 600; }}
.ficha {{ page-break-inside: avoid; }}
.ficha .ficha__titulo {{ background: {VINO}; color: white; font-size: 11pt; width: auto; }}
.ficha ol, .ficha ul {{ margin: 0; padding-left: 14pt; }}
.ficha .sub {{ margin: 2pt 0; font-weight: 600; color: {GRIS}; font-size: 8.5pt; }}
.diagrama {{ padding: 8pt; border: 1px solid {ROSA}; border-radius: 8pt; margin-bottom: 8pt; }}
.leyenda {{ font-size: 8.5pt; color: {GRIS}; }}
pre {{ font-family: "JetBrains Mono", monospace; font-size: 7.6pt; line-height: 1.45; background: #fdf8f5; border: 1px solid #f1d6d0;
       border-radius: 6pt; padding: 8pt 10pt; white-space: pre-wrap; }}
</style></head><body>

<section class="portada">
  <div>
    <span class="etiqueta">{E(p["materia"])} · Proyecto final</span>
    <h1>SweetsPot</h1>
    <p class="subtitulo">Documentación técnica del sistema</p>
    <div class="raya"></div>
    <p style="max-width:125mm;color:{GRIS}">Aplicación web para cotizar y reservar mesas de dulces, construida con Python,
    web.py (patrón MVC) y Supabase.</p>
  </div>
  <div>
    <table class="datos">
      <tr><th>Alumno</th><td>{E(p["alumno"])}</td></tr>
      <tr><th>Carrera y grupo</th><td>{E(p["carrera"])}</td></tr>
      <tr><th>Profesor</th><td>{E(p["profesor"])}</td></tr>
      <tr><th>Materia</th><td>{E(p["materia"])}</td></tr>
      <tr><th>Fecha</th><td>{E(p["fecha"])}</td></tr>
    </table>
    <p class="indice" style="margin-top:18pt">Contenido: 4. Requerimientos técnicos · 5. Requerimientos funcionales ·
    6. Diseño de la base de datos (diagrama entidad-relación, diccionario y script SQL)</p>
  </div>
</section>

<h2>4. Requerimientos técnicos (RTT)</h2>
{rtt}

<h2>5. Requerimientos funcionales (RF)</h2>
<table class="tabla"><tr><th>Clave</th><th>Requerimiento</th><th>Módulo</th></tr>{resumen}</table>
{rf}

<h2>6. Diseño de la base de datos</h2>
<h3>6.1 Diagrama entidad-relación</h3>
<div class="diagrama">{er14.svg().replace('width="990"', 'width="100%"', 1)}</div>
<p class="leyenda">PK: llave primaria · FK: llave foránea · UQ: valor único. La pata de gallo marca el lado «muchos» de la
relación y la raya el lado «uno». Base de datos PostgreSQL alojada en Supabase (14 tablas).</p>
<h3>6.2 Diccionario de tablas</h3>
<table class="tabla"><tr><th>Tabla</th><th>Contenido</th><th>Relaciones</th></tr>{dicc}</table>
<h3 style="page-break-before:always">6.3 Script SQL de creación (database/schema_completo.sql)</h3>
<pre>{sql}</pre>
</body></html>"""


def main() -> None:
    with open(SALIDA_HTML, "w", encoding="utf-8") as archivo:
        archivo.write(generar_html())
    script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{SALIDA_HTML}', {{ waitUntil: 'networkidle' }});
  await p.pdf({{ path: '{SALIDA_PDF}', format: 'Letter', printBackground: true,
    displayHeaderFooter: true, headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#786f6b">SweetsPot · Documentación técnica · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: {{ top: '16mm', bottom: '18mm', left: '14mm', right: '14mm' }} }});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", script], check=True)
    print("PDF generado en", SALIDA_PDF)


if __name__ == "__main__":
    sys.exit(main())
