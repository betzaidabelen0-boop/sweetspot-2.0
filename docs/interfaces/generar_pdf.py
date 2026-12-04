"""Genera docs/Interfaces_nuevas_SweetsPot.pdf con las capturas de docs/interfaces/.

Uso:  python docs/interfaces/generar_pdf.py
"""
import base64
import glob
import io
import os
import subprocess

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.abspath(os.path.join(AQUI, "..", "Interfaces_nuevas_SweetsPot.pdf"))

DESCRIPCION = {
    "01_login": ("Iniciar sesión", "Módulo 1 · RF01", "Acceso al panel con correo y contraseña. Se llega desde «Mi cuenta»."),
    "02_login_error": ("Iniciar sesión · credenciales incorrectas", "Módulo 1 · RF01", "Flujo alterno: el sistema permanece en login y muestra «Credenciales incorrectas, verifique sus datos»."),
    "03_admin_bienvenida": ("Página de bienvenida del panel", "RF03 (Agenda)", "Resumen de solicitudes pendientes, eventos próximos y horarios libres, con accesos directos."),
    "04_usuarios_lista": ("Usuarios · lista", "RF-01", "Correo, rol y fecha de registro de cada usuario, con enlaces firmados para ver, editar y eliminar."),
    "05_usuarios_agregar": ("Usuarios · agregar", "RF-02", "Correo y contraseña obligatorios; rol «admin» por defecto."),
    "06_usuarios_agregar_errores": ("Usuarios · validación", "RF-02", "Flujo alterno: lista de errores cuando faltan datos o el correo ya existe."),
    "07_usuarios_ver": ("Usuarios · detalle", "RF-01", "Datos del usuario en modo lectura."),
    "08_usuarios_editar": ("Usuarios · editar", "RF-03", "La contraseña es opcional: si se deja vacía se conserva la actual."),
    "09_usuarios_eliminar": ("Usuarios · eliminar", "RF-04", "Confirmación antes de eliminar. No se permite borrar la cuenta con la sesión actual."),
    "10_productos_lista": ("Productos · lista del panel", "RF-05", "Foto, nombre, categoría, medidas, precio y estado de publicación, con buscador."),
    "11_productos_agregar": ("Productos · nuevo", "RF-06", "Nombre, categoría y precio obligatorios; precio ≥ 0; foto .jpg/.png/.webp guardada en static/fotos/."),
    "12_productos_ver": ("Productos · detalle", "RF-05", "Ficha completa del producto con su fotografía."),
    "13_productos_eliminar": ("Productos · eliminar", "RF-08", "Confirmación; al borrar deja de mostrarse en el catálogo y se elimina su foto."),
    "14_paquetes_lista": ("Paquetes · lista del panel", "RF-09", "Foto, nombre, invitados, piezas por invitado, precio y publicación."),
    "15_paquetes_agregar": ("Paquetes · nuevo", "RF-10", "Datos del paquete y composición sugerida (productos y cantidades)."),
    "16_paquetes_ver": ("Paquetes · detalle", "RF-09", "Precio, invitados y composición con el importe de cada producto."),
    "17_paquetes_eliminar": ("Paquetes · eliminar", "RF-12", "Confirmación; las reservaciones que lo usaban se conservan con paquete_id en NULL."),
    "18_horarios_calendario": ("Horarios · calendario del mes", "RF-13", "Días con horarios y eventos, panel del día seleccionado y tabla de horarios del mes."),
    "19_horarios_agregar": ("Horarios · agregar", "RF-14", "Fecha, hora de inicio y fin obligatorias; capacidad 1, pedidos 0 y estado «disponible» por defecto."),
    "20_horarios_ver": ("Horarios · detalle", "RF-13", "Datos del horario y reservaciones que lo ocupan."),
    "21_horarios_editar": ("Horarios · editar", "RF-15", "Si los pedidos alcanzan la capacidad, el horario pasa a «lleno»."),
    "22_horarios_eliminar": ("Horarios · eliminar", "RF-16", "Confirmación antes de eliminar."),
    "23_reservaciones_lista": ("Reservaciones · lista", "RF-17", "Cliente, tipo de evento, fecha, hora, invitados, ubicación, paquete y estado; filtro por estado."),
    "24_reservaciones_ver": ("Reservaciones · detalle", "RF-17", "Evento, lugar, cliente, pedido y total estimado."),
    "25_reservaciones_editar": ("Reservaciones · editar", "RF-19", "Modifica datos y estado; si se cancela o rechaza, el horario vuelve a quedar libre."),
    "26_reservaciones_eliminar": ("Reservaciones · eliminar", "RF-20", "Confirmación antes de eliminar; libera el horario."),
    "27_mensaje_exito": ("Mensaje de resultado", "Todos los módulos", "Confirmación tras insertar, actualizar o eliminar, con enlace para regresar a la lista."),
    "28_mensaje_no_encontrado": ("Registro no encontrado (panel)", "RNT02", "Se muestra cuando el id de la URL fue alterado (firma HMAC inválida) o el registro no existe."),
    "29_carrito_con_paquete": ("Carrito con paquete", "RF-18", "El carrito incluye paquetes además de productos y calcula el total estimado."),
    "30_complementos": ("Complementos", "RF-18", "Selección de complementos opcionales para la mesa."),
    "31_agendamiento_formulario": ("Agendamiento · reservar fecha", "RF-13 · RF-18", "Calendario con horarios disponibles, datos del evento, lugar y cliente, y resumen de la cotización."),
    "32_reservacion_confirmada": ("Reservación registrada", "RF-18", "Confirmación para el cliente; la reservación queda «pendiente»."),
    "33_publico_no_encontrado": ("No encontrado (sitio público)", "RNT02", "Respuesta 404 cuando el enlace de un producto, paquete o reservación fue alterado."),
}


def incrustar(ruta: str) -> str:
    imagen = Image.open(ruta).convert("RGB")
    imagen = imagen.resize((1440, int(imagen.height * 1440 / imagen.width)))
    buffer = io.BytesIO()
    imagen.save(buffer, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode()


def main() -> None:
    paginas = []
    archivos = sorted(glob.glob(os.path.join(AQUI, "*.png")))
    for numero, ruta in enumerate(archivos, 1):
        clave = os.path.splitext(os.path.basename(ruta))[0]
        titulo, rf, texto = DESCRIPCION.get(clave, (clave, "", ""))
        paginas.append(f'<section class="pantalla"><p class="rf">Pantalla {numero} · {rf}</p><h2>{titulo}</h2>'
                       f'<p class="desc">{texto}</p><img src="{incrustar(ruta)}"></section>')
    html = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>
body {{ font: 10pt/1.5 Inter, Arial, sans-serif; color: #2f2928; margin: 0; }}
h1, h2 {{ font-family: "Cormorant Garamond", Georgia, serif; font-weight: 500; margin: 0 0 4pt; }}
.portada {{ height: 240mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }}
.portada h1 {{ font-size: 36pt; }}
.portada p {{ color: #786f6b; max-width: 130mm; }}
.rf {{ margin: 0; color: #73324f; font-size: 8pt; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; }}
.pantalla {{ page-break-before: always; }}
.pantalla h2 {{ font-size: 20pt; }}
.desc {{ color: #786f6b; margin: 0 0 8pt; }}
img {{ width: 100%; max-height: 215mm; object-fit: contain; object-position: top; border: 1px solid #f1d6d0; }}
</style></head><body>
<section class="portada"><p class="rf">Análisis y Diseño de Software · Proyecto final</p><h1>SweetsPot</h1>
<h2 style="font-size:18pt">Interfaces nuevas del sistema</h2>
<p>{len(archivos)} pantallas implementadas para completar los módulos de autenticación, usuarios, productos,
paquetes, horarios y reservaciones. Complementan los mockups originales (inicio, catálogo, detalle de producto,
paquetes, carrito, editar producto, editar paquete y fechas agendadas).</p></section>
{''.join(paginas)}</body></html>"""
    ruta_html = os.path.join(AQUI, "_interfaces.html")
    with open(ruta_html, "w", encoding="utf-8") as archivo:
        archivo.write(html)
    script = f"""const {{ chromium }} = require('playwright');
(async () => {{ const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{ruta_html}', {{ waitUntil: 'networkidle' }});
  await p.pdf({{ path: '{SALIDA}', format: 'Letter', printBackground: true, displayHeaderFooter: true,
    headerTemplate: '<span></span>',
    footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#786f6b">SweetsPot · Interfaces nuevas · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
    margin: {{ top: '14mm', bottom: '16mm', left: '14mm', right: '14mm' }} }});
  await b.close(); }})();"""
    subprocess.run(["node", "-e", script], check=True)
    os.remove(ruta_html)
    print("PDF generado en", SALIDA)


if __name__ == "__main__":
    main()
