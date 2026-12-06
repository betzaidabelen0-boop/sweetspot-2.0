"""Genera docs/Revision_IEEE830_SweetsPot.pdf: revisión del documento del equipo contra IEEE 830 y el código.

Uso:  python docs/revision/generar_revision.py
"""
import html
import os
import subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA_HTML = os.path.join(AQUI, "revision.html")
SALIDA_PDF = os.path.abspath(os.path.join(AQUI, "..", "Revision_IEEE830_SweetsPot.pdf"))
E = html.escape
VINO, CARBON, GRIS = "#73324f", "#2f2928", "#786f6b"

# 1. Lo que pide la rúbrica (proyecto_analisis_diseño) contra el documento SWEETSPOT.pdf
RUBRICA = [
    ("1.1–1.4, 1.6 Portada", "Cumple", "Universidad, asignatura, docente, proyecto, matrículas y nombres."),
    ("1.5 Fecha", "Falta", "La portada no tiene fecha. Agregar «7 de diciembre de 2026»."),
    ("2.1 – 2.3 Introducción", "Cumple", "Problema, 4 alternativas (piden mínimo 3) y propuesta."),
    ("2.4 Kanban", "Falta", "Dice «PENDIENTE». Poner tabla Por hacer / En proceso / Hecho con el nombre de cada integrante."),
    ("3.1 Casos de uso", "Cumple con ajustes", "27 casos con diagramas. Ver sección 4 de esta revisión."),
    ("4.1 – 4.4 RTT", "Cumple", "Agregar Brevo (correo) en 4.3 y la recuperación de contraseña en 4.4."),
    ("5. RF", "Cumple con ajustes", "Tienen descripción y flujos, pero no la redacción IEEE 830 (ver sección 3)."),
    ("6.1 Diagrama E-R", "Cumple", "Agregar las 2 columnas nuevas de usuarios (ver sección 5)."),
    ("6.2 Script SQL", "Cumple", "Sustituir por database/schema_completo.sql actualizado."),
    ("7.1 Mockups", "Cumple", "Agregar las pantallas nuevas: login con ojo, recuperar y cambiar contraseña."),
    ("8.1 Conclusiones", "Falta", "Solo está la de Betzaida; faltan Alejandro, Kimberly, Iván y Emmanuel."),
]

# 2. Estructura IEEE 830 (SRS) contra el documento
IEEE = [
    ("1.1 Propósito", "Parcial", "Está como «Objetivo» en 2.3. Agregar a quién va dirigido el documento."),
    ("1.2 Alcance", "Parcial", "Decir qué hace y qué NO hace (no cobra en línea, no envía factura, no es app móvil)."),
    ("1.3 Definiciones, acrónimos", "Falta", "Glosario: RF, RNF, RTT, CU, MVC, HMAC, IDOR, CSRF, RLS, SRS, hash, sesión."),
    ("1.4 Referencias", "Falta", "IEEE Std 830-1998, documentación de web.py, Supabase, Render, Brevo."),
    ("2.1 Perspectiva del producto", "Cumple", "Sección 2.3 (sitio público + panel)."),
    ("2.3 Características de los usuarios", "Parcial", "Describir 3 actores: Cliente, Administrador y Empleado (el rol empleado ya existe en el sistema)."),
    ("2.4 Restricciones", "Parcial", "Plan gratuito de Render (se duerme), Supabase gratis, 300 correos/día en Brevo."),
    ("2.5 Suposiciones y dependencias", "Falta", "Conexión a internet, servicios de Supabase/Render/Brevo disponibles."),
    ("3.1 Interfaces externas", "Parcial", "Interfaz de usuario = mockups. Falta interfaz de software (API de Supabase y de Brevo) y de comunicaciones (HTTPS)."),
    ("3.2 Requisitos funcionales", "Cumple con ajustes", "Redactar con sujeto + «deberá» + verbo y agregar prioridad (ver sección 3)."),
    ("3.3 Rendimiento", "Falta", "P. ej.: páginas en menos de 3 s con la instancia activa; 1 reservación por horario."),
    ("3.5 Atributos (seguridad, disponibilidad, mantenibilidad)", "Parcial", "Seguridad está en 4.4; faltan disponibilidad y mantenibilidad (ver RNF propuestos)."),
    ("Trazabilidad", "Cumple", "Cada RF indica su caso de uso. Ideal: una matriz RF × CU."),
]

# 3. Redacción IEEE 830: sujeto (El sistema) + deberá + verbo en infinitivo + objeto + condición
RF = [
    ("RF-01", "Iniciar sesión", "Alta", "El sistema deberá permitir al administrador y al empleado iniciar sesión con su correo y contraseña, y deberá crear una sesión con vigencia de 8 horas."),
    ("RF-02", "Cerrar sesión", "Alta", "El sistema deberá permitir al usuario cerrar su sesión y deberá invalidar su token en la base de datos."),
    ("RF-03", "Consultar usuarios", "Media", "El sistema deberá mostrar al administrador la lista de usuarios con su correo, rol y fecha de registro."),
    ("RF-04", "Agregar usuario", "Media", "El sistema deberá permitir al administrador registrar un usuario con correo único, rol y contraseña de al menos 8 caracteres."),
    ("RF-05", "Actualizar usuario", "Media", "El sistema deberá permitir al administrador modificar el correo, el rol o la contraseña de un usuario, excepto su propio rol."),
    ("RF-06", "Eliminar usuario", "Media", "El sistema deberá permitir al administrador eliminar un usuario previa confirmación, excepto el que tiene la sesión activa."),
    ("RF-07", "Consultar productos", "Alta", "El sistema deberá mostrar al cliente los productos publicados, con búsqueda, filtro por categoría y orden."),
    ("RF-08", "Agregar producto", "Alta", "El sistema deberá permitir al usuario del panel registrar un producto con nombre, categoría, precio y fotografía."),
    ("RF-09", "Actualizar producto", "Alta", "El sistema deberá permitir al usuario del panel modificar los datos, la fotografía y la publicación de un producto."),
    ("RF-10", "Eliminar producto", "Media", "El sistema deberá permitir al usuario del panel eliminar un producto y su fotografía previa confirmación."),
    ("RF-11", "Consultar paquetes", "Alta", "El sistema deberá mostrar al cliente los paquetes publicados con su precio, invitados recomendados y composición."),
    ("RF-12", "Agregar paquete", "Media", "El sistema deberá permitir al usuario del panel registrar un paquete con su precio y los productos que lo integran."),
    ("RF-13", "Actualizar paquete", "Media", "El sistema deberá permitir al usuario del panel modificar los datos y la composición de un paquete."),
    ("RF-14", "Eliminar paquete", "Baja", "El sistema deberá permitir al usuario del panel eliminar un paquete previa confirmación."),
    ("RF-15", "Consultar horarios", "Alta", "El sistema deberá mostrar al cliente los días y horarios disponibles en un calendario mensual."),
    ("RF-16", "Agregar horario", "Alta", "El sistema deberá permitir al usuario del panel registrar un horario con fecha, hora de inicio, hora de fin y capacidad."),
    ("RF-17", "Actualizar horario", "Media", "El sistema deberá permitir al usuario del panel modificar o cerrar un horario."),
    ("RF-18", "Eliminar horario", "Baja", "El sistema deberá permitir al usuario del panel eliminar un horario que no tenga reservaciones."),
    ("RF-19", "Consultar reservaciones", "Alta", "El sistema deberá mostrar al usuario del panel las reservaciones con filtro por estado."),
    ("RF-20", "Registrar reservación", "Alta", "El sistema deberá permitir al cliente armar una cotización y registrar una reservación en un horario disponible."),
    ("RF-21", "Actualizar reservación", "Alta", "El sistema deberá permitir al usuario del panel modificar una reservación y confirmarla o rechazarla con un clic."),
    ("RF-22", "Eliminar reservación", "Media", "El sistema deberá permitir al usuario del panel eliminar una reservación y deberá liberar su horario."),
    ("RF-23", "Recuperar contraseña (nuevo)", "Media", "El sistema deberá enviar al correo registrado una contraseña temporal de un solo uso válida por 30 minutos."),
    ("RF-24", "Cambiar contraseña (nuevo)", "Media", "El sistema deberá obligar al usuario que entró con contraseña temporal a crear una nueva antes de usar el panel."),
    ("RF-25", "Controlar acceso por rol (nuevo)", "Alta", "El sistema deberá restringir el módulo de usuarios al rol administrador."),
]

RNF = [
    ("RNF-01", "Seguridad", "El sistema deberá validar el token de sesión contra sesiones_abiertas en cada petición a /admin."),
    ("RNF-02", "Seguridad", "El sistema deberá firmar con HMAC-SHA256 todo identificador que viaje en una URL."),
    ("RNF-03", "Seguridad", "El sistema deberá guardar las contraseñas con PBKDF2-SHA256 (260 000 iteraciones y sal)."),
    ("RNF-04", "Seguridad", "El sistema no deberá revelar si un correo está registrado al recuperar la contraseña."),
    ("RNF-05", "Usabilidad", "El sistema deberá adaptarse a pantallas de celular (desde 360 px) y de escritorio."),
    ("RNF-06", "Usabilidad", "El sistema deberá permitir mostrar u ocultar la contraseña con un botón de ojo."),
    ("RNF-07", "Rendimiento", "El sistema deberá responder cada página en menos de 3 segundos con la instancia activa."),
    ("RNF-08", "Disponibilidad", "El sistema deberá estar publicado en HTTPS en Render y reiniciarse solo tras un fallo."),
    ("RNF-09", "Mantenibilidad", "El sistema deberá seguir MVC con un controlador por acción y registrar errores numerados en app.log."),
]

CASOS = [
    ("CU-03 tiene como actor «Sistema»", "En UML el sistema no es actor. Dejarlo como caso «include» de los demás sin actor propio."),
    ("Detalles de programación en los flujos", "Los casos de uso describen lo que ve el usuario, no cómo se programa. Quitar «login.py», «PBKDF2», «id:HMAC», «disponible = TRUE»; eso va en RTT/RNF."),
    ("Doble numeración RF01/RF02 y RF-01…RF-20", "Se confunden RF01 (login) y RF-01 (consultar usuarios). Usar una sola serie (RF-01 a RF-25 de la sección 3)."),
    ("Referencias a RNT01 y RTT05 sin definir", "Aparecen en CU-01 y CU-03, pero el documento no tiene una lista de RNT/RNF. Usar los RNF de esta revisión."),
    ("Falta el actor Empleado", "El sistema ya distingue admin y empleado. Agregar el actor Empleado (hereda de Usuario del panel; no gestiona usuarios)."),
    ("Faltan 3 casos de uso", "CU-28 Recuperar contraseña, CU-29 Cambiar contraseña y CU-30 Confirmar/rechazar reservación con un clic."),
    ("CU-07 y CU-15 mal formateados", "En CU-07 el flujo alterno quedó pegado al paso 5; en CU-15 el encabezado quedó partido."),
    ("RF-05/RF-13/RF-18 juntan dos casos", "Está bien que un RF tenga dos CU, pero cada CU necesita su precondición propia."),
]

DIFERENCIAS = [
    ("2.2 «garantizar una sola reservación confirmada por día»", "El sistema controla la capacidad de cada horario (no por día). Cambiar la frase a «evitar que se reserve un horario lleno»."),
    ("2.2 «Supabase con autenticación incluida»", "No se usa Supabase Auth (ver 4.3). Quitar «con autenticación incluida»."),
    ("2.3 «dos cuentas de administrador»", "El sistema permite cualquier número de usuarios con rol admin o empleado."),
    ("2.3 «bloquear o liberar fechas»", "Se hace cerrando horarios (estado «cerrado»). La tabla «bloqueos» existe pero no se usa: decirlo o quitarla."),
    ("2.3 «confirmarlas o rechazarlas con un solo clic»", "No existía; ya se agregó en esta versión (botones Confirmar / Rechazar en el detalle)."),
    ("Tablas extra en Supabase", "configuracion, servicios, paquete_servicios, reservacion_items y reservacion_servicios no las usa el código ni están en el documento. Borrarlas o documentarlas."),
    ("Usuarios: columnas nuevas", "password_temporal_hash y temporal_expira (database/migracion_recuperar_password.sql)."),
]

REDUNDANCIA = [
    ("Datos (Supabase)", "Parcial", "El plan gratis no tiene respaldos descargables ni réplica. Hacer un respaldo manual semanal (Database → Backups o pg_dump) y guardarlo fuera."),
    ("Servidor (Render)", "No", "Una sola instancia gratuita que se duerme. Redundancia real = plan de pago con 2+ instancias, o un segundo despliegue en otro proveedor."),
    ("Fotos subidas", "No", "Se guardan en el disco de Render y se pierden al volver a publicar. Usar Supabase Storage."),
    ("Sesiones", "Parcial", "La sesión se valida en Supabase, pero la cookie de web.py vive en disco; tras reiniciar solo hay que volver a entrar."),
    ("Código", "Sí", "Está en GitHub y en las copias de cada integrante."),
    ("Correo", "Parcial", "Si Brevo falla, se puede restablecer la contraseña con python -m database.crear_admin."),
]


def tabla(filas, encabezados, estado_col=None):
    cab = "".join(f"<th>{h}</th>" for h in encabezados)
    cuerpo = ""
    for f in filas:
        celdas = ""
        for i, v in enumerate(f):
            clase = ""
            if i == estado_col:
                clase = f' class="est est--{v.split()[0].lower()}"'
            celdas += f"<td{clase}>{E(v)}</td>"
        cuerpo += f"<tr>{celdas}</tr>"
    return f"<table><tr>{cab}</tr>{cuerpo}</table>"


def generar_html() -> str:
    return f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Revisión IEEE 830 · SweetsPot</title>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
body {{ font: 10pt/1.5 Inter, Arial, sans-serif; color: {CARBON}; margin: 0; }}
h1, h2 {{ font-family: "Cormorant Garamond", Georgia, serif; font-weight: 500; }}
h1 {{ font-size: 30pt; margin: 0 0 2pt; }}
h2 {{ font-size: 18pt; margin: 18pt 0 6pt; padding-bottom: 3pt; border-bottom: 2px solid {VINO}; page-break-after: avoid; }}
p {{ margin: 4pt 0 8pt; }}
.sub {{ color: {GRIS}; margin-bottom: 14pt; }}
table {{ width: 100%; border-collapse: collapse; font-size: 8.8pt; margin-bottom: 8pt; }}
th, td {{ border: 1px solid #f1d6d0; padding: 3.5pt 6pt; text-align: left; vertical-align: top; }}
th {{ background: #fdf3ee; color: {VINO}; }}
tr {{ page-break-inside: avoid; }}
td:first-child {{ white-space: nowrap; }}
.est {{ font-weight: 600; white-space: nowrap; }}
.est--cumple, .est--sí {{ color: #3f7a54; }} .est--parcial {{ color: #8a6420; }} .est--falta, .est--no {{ color: #a63a3a; }}
.nota {{ padding: 8pt 10pt; border-left: 4px solid {VINO}; background: #fdf3ee; }}
code {{ font-size: 8.5pt; }}
</style></head><body>
<h1>Revisión del documento SweetsPot</h1>
<p class="sub">Comparación con la rúbrica «proyecto_analisis_diseño», el estándar IEEE 830 y el código del repositorio · Diciembre de 2026</p>

<div class="nota"><b>Resumen.</b> El documento ya cubre casi toda la rúbrica y coincide con el código en
módulos, tablas y seguridad. Para entregarlo faltan: fecha en portada, Kanban y 4 conclusiones. Para apegarse a
IEEE 830 conviene: redactar cada requerimiento como «El sistema deberá + verbo», usar una sola numeración, agregar
requerimientos no funcionales, glosario y referencias, y documentar lo nuevo (roles, recuperación de contraseña y confirmación con un clic).</div>

<h2>1. Rúbrica del proyecto</h2>
{tabla(RUBRICA, ["Sección", "Estado", "Qué hacer"], 1)}

<h2>2. Estructura IEEE 830 (SRS)</h2>
<p>IEEE 830 pide que cada requerimiento sea <b>correcto, no ambiguo, completo, consistente, priorizado, verificable,
modificable y trazable</b>. Estas son las secciones del estándar y dónde están en el documento:</p>
{tabla(IEEE, ["Sección IEEE 830", "Estado", "Observación"], 1)}

<h2>3. Redacción de requerimientos (sujeto + verbo)</h2>
<p>Regla: <b>sujeto</b> («El sistema») + <b>«deberá»</b> + <b>verbo en infinitivo</b> + objeto + condición.
Hoy varios RF no tienen sujeto («Muestra la lista…», «Borra un usuario…») o describen lo que hace una persona
(«El cliente ve el catálogo…»), y eso no es verificable. Propuesta con una sola numeración y prioridad:</p>
{tabla(RF, ["Clave", "Nombre", "Prioridad", "Redacción IEEE 830"])}
<p><b>Requerimientos no funcionales sugeridos</b> (el documento los cita como RNT01/RTT05 pero no los lista):</p>
{tabla(RNF, ["Clave", "Tipo", "Redacción"])}

<h2>4. Casos de uso</h2>
{tabla(CASOS, ["Observación", "Corrección"])}

<h2>5. Documento contra código</h2>
{tabla(DIFERENCIAS, ["En el documento / en la base", "Qué cambiar"])}

<h2>6. Redundancia del sitio</h2>
<p>Redundancia = que el sistema siga funcionando (o se recupere sin perder datos) si falla una parte.
Hoy el sitio <b>no tiene redundancia de servidor</b>; para un proyecto escolar es aceptable si se documenta.</p>
{tabla(REDUNDANCIA, ["Componente", "¿Tiene?", "Qué le falta"], 1)}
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
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#786f6b">SweetsPot · Revisión IEEE 830 · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: {{ top: '16mm', bottom: '18mm', left: '14mm', right: '14mm' }} }});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", script], check=True)
    print("PDF generado en", SALIDA_PDF)


if __name__ == "__main__":
    main()
