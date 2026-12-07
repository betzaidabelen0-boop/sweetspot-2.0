"""Diagrama entidad-relación de SweetsPot (14 tablas, igual al esquema actual de Supabase).

Uso:  python docs/documentacion/diagrama_er.py   → docs/Diagrama_ER_SweetsPot.svg y .png (alta resolución)
"""
import os
import subprocess

VINO, CARBON, GRIS, CREMA = "#73324f", "#2f2928", "#786f6b", "#fdf3ee"
ANCHO_T, CAB, FILA = 220, 26, 17
X = (10, 260, 510, 760)

# tabla: ((x, y), [(campo, tipo, clave)])   clave: PK, FK, PK FK, UQ o ""
TABLAS = {
    # Columna 1
    "categorias": ((X[0], 10), [("id", "bigint", "PK"), ("nombre", "text", "UQ")]),
    "usuarios": ((X[0], 100), [("id", "bigint", "PK"), ("email", "text", "UQ"), ("password_hash", "text", ""),
                              ("rol", "text", ""), ("created_at", "timestamptz", ""),
                              ("password_temporal_hash", "text", ""), ("temporal_expira", "timestamptz", "")]),
    "configuracion": ((X[0], 290), [("id", "smallint", "PK"), ("montajes_max_por_dia", "int", ""),
                                    ("anticipacion_min_dias", "int", "")]),
    "bloqueos": ((X[0], 395), [("id", "bigint", "PK"), ("fecha", "date", ""), ("motivo", "text", ""),
                              ("alcance", "text", ""), ("created_at", "timestamptz", "")]),
    # Columna 2
    "productos": ((X[1], 10), [("id", "bigint", "PK"), ("codigo", "text", "UQ"), ("nombre", "text", ""),
                              ("descripcion", "text", ""), ("categoria_id", "bigint", "FK"), ("precio", "numeric", ""),
                              ("fotografia", "text", ""), ("sabores", "text", ""), ("ingredientes", "text", ""),
                              ("medidas_cantidad", "text", ""), ("pedido_minimo", "int", ""), ("capacidad_diaria", "int", ""),
                              ("anticipacion_dias", "int", ""), ("disponible", "bool", ""), ("created_at", "timestamptz", "")]),
    "sesiones_abiertas": ((X[1], 325), [("id", "bigint", "PK"), ("token", "text", "UQ"), ("usuario_id", "bigint", "FK"),
                                       ("email", "text", ""), ("created_at", "timestamptz", ""), ("expira", "timestamptz", "")]),
    "reservacion_items": ((X[1], 480), [("id", "bigint", "PK"), ("reservacion_id", "bigint", "FK"),
                                       ("producto_id", "bigint", "FK"), ("nombre_producto", "text", ""),
                                       ("cantidad", "int", ""), ("precio_unitario", "numeric", "")]),
    # Columna 3
    "paquete_productos": ((X[2], 10), [("paquete_id", "bigint", "PK FK"), ("producto_id", "bigint", "PK FK"),
                                      ("cantidad", "int", "")]),
    "paquete_servicios": ((X[2], 110), [("paquete_id", "bigint", "PK FK"), ("servicio_id", "bigint", "PK FK")]),
    "servicios": ((X[2], 195), [("id", "bigint", "PK"), ("nombre", "text", "UQ"), ("descripcion", "text", ""),
                               ("precio", "numeric", ""), ("disponible", "bool", "")]),
    "reservacion_servicios": ((X[2], 335), [("id", "bigint", "PK"), ("reservacion_id", "bigint", "FK"),
                                           ("servicio_id", "bigint", "FK"), ("nombre_servicio", "text", ""),
                                           ("precio", "numeric", "")]),
    # Columna 4
    "paquetes": ((X[3], 10), [("id", "bigint", "PK"), ("codigo", "text", "UQ"), ("nombre", "text", ""),
                             ("descripcion", "text", ""), ("precio", "numeric", ""), ("ajuste_precio", "numeric", ""),
                             ("invitados_recomendados", "int", ""), ("piezas_por_invitado", "int", ""),
                             ("horas_uso", "int", ""), ("fotografia", "text", ""), ("disponible", "bool", ""),
                             ("created_at", "timestamptz", "")]),
    "horarios_disponibles": ((X[3], 275), [("id", "bigint", "PK"), ("fecha", "date", ""), ("hora_inicio", "time", ""),
                                          ("hora_fin", "time", ""), ("capacidad_maxima", "int", ""),
                                          ("pedidos_actuales", "int", ""), ("estado", "text", ""),
                                          ("created_at", "timestamptz", "")]),
    "reservaciones": ((X[3], 470), [("id", "bigint", "PK"), ("cliente_nombre", "text", ""), ("cliente_telefono", "text", ""),
                                   ("cliente_correo", "text", ""), ("nombre_evento", "text", ""), ("tipo_evento", "text", ""),
                                   ("estilo", "text", ""), ("fecha_evento", "date", ""), ("hora_inicio", "time", ""),
                                   ("hora_fin", "time", ""), ("num_invitados", "int", ""), ("ubicacion", "text", ""),
                                   ("ciudad", "text", ""), ("municipio", "text", ""), ("recinto", "text", ""),
                                   ("codigo_postal", "text", ""), ("tipo_espacio", "text", ""), ("referencias", "text", ""),
                                   ("paquete_id", "bigint", "FK"), ("comentarios", "text", ""),
                                   ("total_estimado", "numeric", ""), ("estado", "text", ""),
                                   ("created_at", "timestamptz", ""), ("updated_at", "timestamptz", ""),
                                   ("horario_id", "bigint", "FK")]),
}

# (tabla hija, campo FK, tabla padre, x de la línea vertical)
# Si la x queda a la izquierda de ambas tablas de la misma columna, la línea rodea por la izquierda.
RELACIONES = [
    ("productos", "categoria_id", "categorias", 240),
    ("sesiones_abiertas", "usuario_id", "usuarios", 250),
    ("paquete_productos", "producto_id", "productos", 495),
    ("reservacion_items", "producto_id", "productos", 252),
    ("paquete_productos", "paquete_id", "paquetes", 740),
    ("paquete_servicios", "paquete_id", "paquetes", 746),
    ("paquete_servicios", "servicio_id", "servicios", 500),
    ("reservacion_servicios", "servicio_id", "servicios", 502),
    ("reservacion_servicios", "reservacion_id", "reservaciones", 734),
    ("reservacion_items", "reservacion_id", "reservaciones", 490),
    ("reservaciones", "paquete_id", "paquetes", 752),
    ("reservaciones", "horario_id", "horarios_disponibles", 756),
]


def y_campo(tabla: str, campo: str) -> float:
    (_, y), campos = TABLAS[tabla]
    return y + CAB + FILA * [c[0] for c in campos].index(campo) + FILA / 2


def svg() -> str:
    alto = max(y + CAB + FILA * len(c) for (_, y), c in TABLAS.values()) + 12
    s = [f'<svg viewBox="0 0 990 {alto}" width="990" height="{alto}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Inter, Arial, sans-serif"><rect width="990" height="{alto}" fill="white"/>']
    for hija, fk, padre, xm in RELACIONES:
        xh, xp = TABLAS[hija][0][0], TABLAS[padre][0][0]
        y1, y2 = y_campo(hija, fk), y_campo(padre, "id")
        if xh == xp:                    # misma columna: la línea sale y entra por el lado izquierdo
            x1 = x2 = xh
            d1, d2 = -1, -1
        elif xh > xp:                   # padre a la izquierda
            x1, x2, d1, d2 = xh, xp + ANCHO_T, -1, 1
        else:
            x1, x2, d1, d2 = xh + ANCHO_T, xp, 1, -1
        s.append(f'<path d="M {x1} {y1} H {xm} V {y2} H {x2}" fill="none" stroke="{VINO}" stroke-width="1.2" opacity="0.9"/>')
        # pata de gallo (muchos) en la hija · raya (uno) en el padre
        s.append(f'<path d="M {x1} {y1-5} L {x1+8*d1} {y1} L {x1} {y1+5} M {x1} {y1} H {x1+8*d1}" '
                 f'stroke="{VINO}" stroke-width="1.2" fill="none"/>')
        s.append(f'<path d="M {x2+6*d2} {y2-5} V {y2+5}" stroke="{VINO}" stroke-width="1.2"/>')
    for nombre, ((x, y), campos) in TABLAS.items():
        h = CAB + FILA * len(campos)
        s.append(f'<rect x="{x}" y="{y}" width="{ANCHO_T}" height="{h}" rx="6" fill="white" stroke="{VINO}" stroke-width="1.3"/>')
        s.append(f'<path d="M {x} {y+6} a 6 6 0 0 1 6 -6 h {ANCHO_T-12} a 6 6 0 0 1 6 6 v {CAB-6} h -{ANCHO_T} z" fill="{VINO}"/>')
        s.append(f'<text x="{x+10}" y="{y+17}" font-size="12" font-weight="600" fill="white">{nombre}</text>')
        for i, (campo, tipo, clave) in enumerate(campos):
            fy = y + CAB + FILA * i
            if i % 2:
                s.append(f'<rect x="{x+1}" y="{fy}" width="{ANCHO_T-2}" height="{FILA}" fill="{CREMA}"/>')
            peso = "600" if "PK" in clave else "400"
            s.append(f'<text x="{x+8}" y="{fy+12}" font-size="10.5" font-weight="{peso}" fill="{CARBON}">{campo}</text>')
            s.append(f'<text x="{x+150}" y="{fy+12}" font-size="9.5" fill="{GRIS}">{tipo}</text>')
            if clave:
                s.append(f'<text x="{x+ANCHO_T-8}" y="{fy+12}" font-size="8.5" font-weight="600" text-anchor="end" fill="{VINO}">{clave}</text>')
    s.append("</svg>")
    return "".join(s)


def exportar(carpeta: str) -> tuple[str, str]:
    ruta_svg = os.path.join(carpeta, "Diagrama_ER_SweetsPot.svg")
    ruta_png = os.path.join(carpeta, "Diagrama_ER_SweetsPot.png")
    with open(ruta_svg, "w", encoding="utf-8") as archivo:
        archivo.write(svg())
    script = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch();
  const p = await b.newPage({{ deviceScaleFactor: 4 }});
  await p.goto('file://{ruta_svg}');
  await p.locator('svg').screenshot({{ path: '{ruta_png}' }});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", script], check=True)
    return ruta_svg, ruta_png


if __name__ == "__main__":
    print(exportar(os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))))
