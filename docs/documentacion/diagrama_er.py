"""Diagrama entidad-relación de SweetsPot (16 tablas, igual al esquema actual de Supabase).

Uso:  python docs/documentacion/diagrama_er.py   → docs/Diagrama_ER_SweetsPot.svg y .png (alta resolución)
"""
import os
import subprocess

VINO, CARBON, GRIS, CREMA = "#73324f", "#2f2928", "#786f6b", "#fdf3ee"
ANCHO_T, CAB, FILA, SEP = 212, 26, 18, 30
X = (30, 304, 578)
ANCHO_SVG = X[2] + ANCHO_T + 30

# Campos por tabla: (campo, tipo, clave)   clave: PK, FK, PK FK, UQ o ""
CAMPOS = {
    "categorias": [("id", "bigint", "PK"), ("nombre", "text", "UQ")],
    "usuarios": [("id", "bigint", "PK"), ("email", "text", "UQ"), ("password_hash", "text", ""),
                 ("rol", "text", ""), ("created_at", "timestamptz", ""),
                 ("password_temporal_hash", "text", ""), ("temporal_expira", "timestamptz", ""),
                 ("avisos_correo", "bool", ""), ("nombre", "text", ""), ("foto", "text", "")],
    "clientes": [("id", "bigint", "PK"), ("nombre", "text", ""), ("email", "text", "UQ"),
                 ("telefono", "text", ""), ("password_hash", "text", ""), ("verificado", "bool", ""),
                 ("verificacion_hash", "text", ""), ("verificacion_expira", "timestamptz", ""),
                 ("recuperacion_hash", "text", ""), ("recuperacion_expira", "timestamptz", ""),
                 ("created_at", "timestamptz", "")],
    "reservacion_historial": [("id", "bigint", "PK"), ("reservacion_id", "bigint", "FK"),
                              ("estado_anterior", "text", ""), ("estado_nuevo", "text", ""),
                              ("autor", "text", ""), ("motivo", "text", ""), ("created_at", "timestamptz", "")],
    "configuracion": [("id", "smallint", "PK"), ("montajes_max_por_dia", "int", ""),
                      ("anticipacion_min_dias", "int", "")],
    "bloqueos": [("id", "bigint", "PK"), ("fecha", "date", ""), ("motivo", "text", ""),
                 ("alcance", "text", ""), ("created_at", "timestamptz", "")],
    "productos": [("id", "bigint", "PK"), ("codigo", "text", "UQ"), ("nombre", "text", ""),
                  ("descripcion", "text", ""), ("categoria_id", "bigint", "FK"), ("precio", "numeric", ""),
                  ("fotografia", "text", ""), ("sabores", "text", ""), ("ingredientes", "text", ""),
                  ("medidas_cantidad", "text", ""), ("pedido_minimo", "int", ""), ("capacidad_diaria", "int", ""),
                  ("anticipacion_dias", "int", ""), ("disponible", "bool", ""), ("created_at", "timestamptz", "")],
    "sesiones_abiertas": [("id", "bigint", "PK"), ("token", "text", "UQ"), ("usuario_id", "bigint", "FK"),
                          ("email", "text", ""), ("created_at", "timestamptz", ""), ("expira", "timestamptz", "")],
    "reservacion_items": [("id", "bigint", "PK"), ("reservacion_id", "bigint", "FK"),
                          ("producto_id", "bigint", "FK"), ("nombre_producto", "text", ""),
                          ("cantidad", "int", ""), ("precio_unitario", "numeric", "")],
    "paquete_productos": [("paquete_id", "bigint", "PK FK"), ("producto_id", "bigint", "PK FK"),
                          ("cantidad", "int", "")],
    "paquete_servicios": [("paquete_id", "bigint", "PK FK"), ("servicio_id", "bigint", "PK FK")],
    "servicios": [("id", "bigint", "PK"), ("nombre", "text", "UQ"), ("descripcion", "text", ""),
                  ("precio", "numeric", ""), ("disponible", "bool", "")],
    "reservacion_servicios": [("id", "bigint", "PK"), ("reservacion_id", "bigint", "FK"),
                              ("servicio_id", "bigint", "FK"), ("nombre_servicio", "text", ""),
                              ("precio", "numeric", "")],
    "paquetes": [("id", "bigint", "PK"), ("codigo", "text", "UQ"), ("nombre", "text", ""),
                 ("descripcion", "text", ""), ("precio", "numeric", ""), ("ajuste_precio", "numeric", ""),
                 ("invitados_recomendados", "int", ""), ("piezas_por_invitado", "int", ""),
                 ("horas_uso", "int", ""), ("fotografia", "text", ""), ("disponible", "bool", ""),
                 ("created_at", "timestamptz", "")],
    "horarios_disponibles": [("id", "bigint", "PK"), ("fecha", "date", ""), ("hora_inicio", "time", ""),
                             ("hora_fin", "time", ""), ("capacidad_maxima", "int", ""),
                             ("pedidos_actuales", "int", ""), ("estado", "text", ""),
                             ("created_at", "timestamptz", "")],
    "reservaciones": [("id", "bigint", "PK"), ("cliente_nombre", "text", ""), ("cliente_telefono", "text", ""),
                      ("cliente_correo", "text", ""), ("nombre_evento", "text", ""), ("tipo_evento", "text", ""),
                      ("estilo", "text", ""), ("fecha_evento", "date", ""), ("hora_inicio", "time", ""),
                      ("hora_fin", "time", ""), ("num_invitados", "int", ""), ("ubicacion", "text", ""),
                      ("ciudad", "text", ""), ("municipio", "text", ""), ("recinto", "text", ""),
                      ("codigo_postal", "text", ""), ("tipo_espacio", "text", ""), ("referencias", "text", ""),
                      ("paquete_id", "bigint", "FK"), ("comentarios", "text", ""),
                      ("total_estimado", "numeric", ""), ("estado", "text", ""),
                      ("created_at", "timestamptz", ""), ("updated_at", "timestamptz", ""),
                      ("horario_id", "bigint", "FK"), ("cliente_id", "bigint", "FK")],
}

# Tres columnas (de arriba abajo); cada tabla queda junto a las que se relaciona.
COLUMNAS = (
    ["categorias", "productos", "reservacion_items", "usuarios", "sesiones_abiertas"],
    ["paquete_productos", "paquetes", "reservaciones", "clientes"],
    ["paquete_servicios", "servicios", "reservacion_servicios", "reservacion_historial", "horarios_disponibles", "configuracion", "bloqueos"],
)
TABLAS = {}
for x, columna in zip(X, COLUMNAS):
    y = 12
    for nombre in columna:
        TABLAS[nombre] = ((x, y), CAMPOS[nombre])
        y += CAB + FILA * len(CAMPOS[nombre]) + SEP

# (tabla hija «N», campo FK, tabla padre «1», x del tramo vertical)
# La línea sale por el lado de cada tabla que mira hacia x; si x queda fuera de la columna, rodea por ese lado.
G1, G2 = X[0] + ANCHO_T, X[1] + ANCHO_T          # inicio de cada pasillo entre columnas
RELACIONES = [
    ("productos", "categoria_id", "categorias", X[0] - 14),
    ("reservacion_items", "producto_id", "productos", X[0] - 24),
    ("sesiones_abiertas", "usuario_id", "usuarios", X[0] - 14),
    ("paquete_productos", "producto_id", "productos", G1 + 16),
    ("paquete_productos", "paquete_id", "paquetes", G1 + 36),
    ("reservacion_items", "reservacion_id", "reservaciones", G1 + 26),
    ("reservaciones", "paquete_id", "paquetes", G1 + 46),
    ("paquete_servicios", "paquete_id", "paquetes", G2 + 16),
    ("reservacion_servicios", "reservacion_id", "reservaciones", G2 + 26),
    ("reservaciones", "horario_id", "horarios_disponibles", G2 + 36),
    ("reservacion_historial", "reservacion_id", "reservaciones", G2 + 46),
    ("reservaciones", "cliente_id", "clientes", G1 + 56),
    ("paquete_servicios", "servicio_id", "servicios", X[2] + ANCHO_T + 14),
    ("reservacion_servicios", "servicio_id", "servicios", X[2] + ANCHO_T + 24),
]


def y_campo(tabla: str, campo: str) -> float:
    (_, y), campos = TABLAS[tabla]
    return y + CAB + FILA * [c[0] for c in campos].index(campo) + FILA / 2


def _borde(tabla: str, xm: float) -> tuple[float, int]:
    x = TABLAS[tabla][0][0]
    return (x, -1) if xm < x else (x + ANCHO_T, 1)


def svg() -> str:
    alto = max(y + CAB + FILA * len(c) for (_, y), c in TABLAS.values()) + 12
    s = [f'<svg viewBox="0 0 {ANCHO_SVG} {alto}" width="{ANCHO_SVG}" height="{alto}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Inter, Arial, sans-serif"><rect width="{ANCHO_SVG}" height="{alto}" fill="white"/>']
    lineas, marcas = [], []
    for hija, fk, padre, xm in RELACIONES:
        (x1, d1), (x2, d2) = _borde(hija, xm), _borde(padre, xm)
        y1, y2 = y_campo(hija, fk), y_campo(padre, "id")
        lineas.append(f'<path d="M {x1} {y1} H {xm} V {y2} H {x2}" fill="none" stroke="{VINO}" stroke-width="1.6" '
                      f'stroke-linejoin="round"/>')
        # muchos (N): pata de gallo en la tabla hija
        marcas.append(f'<path d="M {x1} {y1-6} L {x1+11*d1} {y1} L {x1} {y1+6}" stroke="{VINO}" stroke-width="1.6" fill="none"/>')
        
        marcas.append(f'<text x="{x1+6*d1}" y="{y1-8}" font-size="10" font-weight="700" text-anchor="middle" fill="{VINO}">N</text>')
        # uno (1): dos rayas en la tabla padre
        for k in (5, 9):
            marcas.append(f'<path d="M {x2+k*d2} {y2-6} V {y2+6}" stroke="{VINO}" stroke-width="1.6"/>')
        marcas.append(f'<text x="{x2+6*d2}" y="{y2-8}" font-size="10" font-weight="700" text-anchor="middle" fill="{VINO}">1</text>')
    s += lineas
    for nombre, ((x, y), campos) in TABLAS.items():
        h = CAB + FILA * len(campos)
        s.append(f'<rect x="{x}" y="{y}" width="{ANCHO_T}" height="{h}" rx="6" fill="white" stroke="{VINO}" stroke-width="1.3"/>')
        s.append(f'<path d="M {x} {y+6} a 6 6 0 0 1 6 -6 h {ANCHO_T-12} a 6 6 0 0 1 6 6 v {CAB-6} h -{ANCHO_T} z" fill="{VINO}"/>')
        s.append(f'<text x="{x+10}" y="{y+17.5}" font-size="13" font-weight="700" fill="white">{nombre}</text>')
        for i, (campo, tipo, clave) in enumerate(campos):
            fy = y + CAB + FILA * i
            if i % 2:
                s.append(f'<rect x="{x+1}" y="{fy}" width="{ANCHO_T-2}" height="{FILA}" fill="{CREMA}"/>')
            peso = "700" if "PK" in clave else "400"
            s.append(f'<text x="{x+7}" y="{fy+13}" font-size="11" font-weight="{peso}" fill="{CARBON}">{campo}</text>')
            s.append(f'<text x="{x+146}" y="{fy+13}" font-size="9.5" fill="{GRIS}">{tipo}</text>')
            if clave:
                s.append(f'<text x="{x+ANCHO_T-6}" y="{fy+13}" font-size="9" font-weight="700" text-anchor="end" fill="{VINO}">{clave}</text>')
    s += [m for m in marcas if m]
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
  const p = await b.newPage({{ deviceScaleFactor: 5 }});
  await p.goto('file://{ruta_svg}');
  await p.locator('svg').screenshot({{ path: '{ruta_png}' }});
  await b.close();
}})();"""
    subprocess.run(["node", "-e", script], check=True)
    return ruta_svg, ruta_png


if __name__ == "__main__":
    print(exportar(os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))))
