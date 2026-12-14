"""Personalización de la mesa: complementos con material, tamaño, color y texto (se guardan en una cookie).

Si el carrito tiene un paquete, el letrero y los globos ya vienen incluidos (según para cuántos invitados es
el paquete): el cliente los personaliza y solo paga —o se le descuenta— la diferencia.

Precios en MXN, estimados: el total final lo confirma el equipo al revisar la reservación.
"""
import json
import re
import unicodedata
from typing import Any
from urllib.parse import quote, unquote

import web

from mvc.controllers.clientes.sesion import requiere_cliente
from mvc.controllers.publico.vista import render

# Colores que se pueden elegir (letras del letrero, globos y mantel)
COLORES = (
    ("blanco", "Blanco", "#ffffff"), ("negro", "Negro", "#1f1b1a"), ("rojo", "Rojo", "#c62828"),
    ("rosa", "Rosa", "#f48fb1"), ("azul", "Azul", "#1e63c4"), ("verde", "Verde", "#2e7d32"),
    ("amarillo", "Amarillo", "#f9d13e"), ("dorado", "Dorado", "#c9a227"), ("plateado", "Plateado", "#b8bcc2"),
)
NOMBRE_COLOR = {clave: nombre for clave, nombre, _ in COLORES}
# «letras doradas»: el adjetivo en femenino plural
PLURAL_F = {"blanco": "blancas", "negro": "negras", "rojo": "rojas", "rosa": "rosas", "azul": "azules",
            "verde": "verdes", "amarillo": "amarillas", "dorado": "doradas", "plateado": "plateadas"}

# --- Letrero: tamaño (con máximo de letras) × material -------------------------------------------------
LETRERO_TAMANOS = (
    ("chico", "Chico (60 × 20 cm)", 15),
    ("mediano", "Mediano (90 × 30 cm)", 27),
    ("grande", "Grande (120 × 40 cm)", 27),
)
LETRERO_MATERIALES = (("carton", "Cartón"), ("unicel", "Unicel"), ("madera", "Madera"))
PRECIO_LETRERO = {
    ("chico", "carton"): 200, ("chico", "unicel"): 240, ("chico", "madera"): 360,
    ("mediano", "carton"): 250, ("mediano", "unicel"): 300, ("mediano", "madera"): 450,
    ("grande", "carton"): 380, ("grande", "unicel"): 450, ("grande", "madera"): 680,
}
MAX_POR_TAMANO = {clave: maximo for clave, _, maximo in LETRERO_TAMANOS}
MAX_LETRERO = max(MAX_POR_TAMANO.values())

# --- Globos: arreglo (cantidad) × material, 1 a 3 colores y extras --------------------------------------
GLOBOS_ARREGLOS = (
    ("r12", "Ramillete de 12 globos", 180),
    ("r25", "25 globos en ramilletes", 350),
    ("r50", "50 globos en ramilletes", 650),
    ("g2", "Guirnalda orgánica de 2 m (≈60 globos)", 750),
    ("g3", "Guirnalda orgánica de 3 m (≈90 globos)", 1050),
    ("a5", "Arco completo de 5 m (≈150 globos)", 1650),
)
GLOBOS_MATERIALES = (("latex", "Látex", 1.0), ("cromado", "Metálico cromado (+40 %)", 1.4))
MAX_COLORES_GLOBOS = 3
PRECIO_BURBUJA = 180      # globo burbuja transparente con vinil personalizado
PRECIO_GIGANTE = 150      # cada número o letra metálica de 100 cm
MAX_BURBUJA = 20
MAX_GIGANTES = 4

# --- Lo que incluye cada paquete, según para cuántos invitados es --------------------------------------
NIVELES_PAQUETE = (
    (30, {"letrero": {"tamano": "chico", "material": "carton"}, "globos": {"arreglo": "r25", "material": "latex"}}),
    (80, {"letrero": {"tamano": "mediano", "material": "unicel"}, "globos": {"arreglo": "g2", "material": "latex"}}),
    (None, {"letrero": {"tamano": "grande", "material": "madera"}, "globos": {"arreglo": "g3", "material": "latex"}}),
)

COMPLEMENTOS: list[dict[str, Any]] = [
    {"id": "letrero", "nombre": "Letrero personalizado", "descripcion": "Con el nombre o tema del evento.",
     "tipo": "letrero"},
    {"id": "globos", "nombre": "Globos", "descripcion": "Ramilletes, guirnalda o arco, en los colores de tu evento.",
     "tipo": "globos"},
    {"id": "frascos", "nombre": "Frascos de vidrio", "descripcion": "Para servir dulces a granel.", "precio": 350},
    {"id": "charolas", "nombre": "Charolas y bases", "descripcion": "Pedestales y charolas decorativas.",
     "materiales": (("carton", "Cartón", 350), ("madera", "Madera", 450))},
    {"id": "bolsitas", "nombre": "Bolsitas para llevar", "descripcion": "Para que tus invitados se lleven dulces.", "precio": 250},
    {"id": "mantel", "nombre": "Mantel y cubremesa", "descripcion": "Para vestir la mesa en el color de tu evento.",
     "materiales": (("tela", "Tela", 200), ("satin", "Satín", 200)),
     "colores": True, "etiqueta_color": "Color del mantel"},
]
POR_ID = {c["id"]: c for c in COMPLEMENTOS}
INCLUIBLES = ("letrero", "globos")   # lo que viene dentro de un paquete
for _c in COMPLEMENTOS:  # precio «desde» para la tarjeta
    if _c.get("tipo") == "letrero":
        _c["desde"] = min(PRECIO_LETRERO.values())
    elif _c.get("tipo") == "globos":
        _c["desde"] = min(p for _, _, p in GLOBOS_ARREGLOS)
    else:
        _c["desde"] = min(p for _, _, p in _c["materiales"]) if _c.get("materiales") else _c["precio"]

LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
PATRON_LETRERO = re.compile(rf"^[{LETRAS} ]+$")
PATRON_BURBUJA = re.compile(rf"^[{LETRAS}0-9 ]+$")
PATRON_GIGANTES = re.compile(rf"^[{LETRAS}0-9]+$")
COOKIE = "complementos"


# ------------------------------------------------------------------------------------------------------
def limpiar_texto(texto: Any) -> str:
    """Une los espacios repetidos y compone los acentos (una «á» escrita como a + ´ cuenta como 1 letra)."""
    return " ".join(unicodedata.normalize("NFC", str(texto or "")).split())


def error_letrero(texto: str, maximo: int = MAX_LETRERO) -> str:
    if not texto:
        return "Escriba el texto del letrero."
    if len(texto) > maximo:
        return f"El texto del letrero puede tener máximo {maximo} caracteres en ese tamaño (contando espacios); tiene {len(texto)}."
    if not PATRON_LETRERO.match(texto):
        return "El letrero solo admite letras del alfabeto español (incluidas Ñ y vocales con acento) y espacios."
    return ""


def incluido_en(paquete: dict[str, Any] | None) -> dict[str, dict[str, str]]:
    """Letrero y globos que trae el paquete, según sus invitados recomendados (sin dato = el más chico)."""
    if not paquete:
        return {}
    invitados = int(paquete.get("invitados_recomendados") or 0)
    for limite, incluye in NIVELES_PAQUETE:
        if limite is None or invitados <= limite:
            return incluye
    return NIVELES_PAQUETE[-1][1]


def nombre_de(opciones: tuple, clave: str) -> str:
    return next((o[1] for o in opciones if o[0] == clave), "")


def describir_incluido(incluye: dict[str, dict[str, str]]) -> dict[str, str]:
    """«Letrero mediano (90 × 30 cm) de unicel» y «Guirnalda orgánica de 2 m (≈60 globos) de látex»."""
    if not incluye:
        return {}
    letrero, globos = incluye["letrero"], incluye["globos"]
    return {
        "letrero": f"Letrero {nombre_de(LETRERO_TAMANOS, letrero['tamano']).lower()} de "
                   f"{nombre_de(LETRERO_MATERIALES, letrero['material']).lower()}",
        "globos": f"{nombre_de(GLOBOS_ARREGLOS, globos['arreglo'])} de {nombre_de(GLOBOS_MATERIALES, globos['material']).split(' (')[0].lower()}",
        "valor_letrero": str(costo_base("letrero", letrero)),
        "valor_globos": str(costo_base("globos", globos)),
    }


def costo_base(id_comp: str, opciones: dict[str, Any]) -> int:
    """Precio del complemento sin extras (lo que se compara contra lo incluido en el paquete)."""
    comp = POR_ID[id_comp]
    if comp.get("tipo") == "letrero":
        return PRECIO_LETRERO.get((opciones.get("tamano"), opciones.get("material")), 0)
    if comp.get("tipo") == "globos":
        base = next((p for c, _, p in GLOBOS_ARREGLOS if c == opciones.get("arreglo")), 0)
        factor = next((f for c, _, f in GLOBOS_MATERIALES if c == opciones.get("material")), 1.0)
        return int(round(base * factor / 10.0) * 10)
    for clave, _, valor in comp.get("materiales", ()):
        if clave == opciones.get("material"):
            return valor
    return comp.get("precio", comp["desde"])


def costo_extras(id_comp: str, opciones: dict[str, Any]) -> list[tuple[str, int]]:
    """Extras de los globos: se cobran completos aunque los globos vengan en el paquete."""
    if id_comp != "globos":
        return []
    extras = []
    if opciones.get("burbuja"):
        extras.append((f"Globo burbuja con «{opciones['burbuja']}»", PRECIO_BURBUJA))
    if opciones.get("gigantes"):
        n = len(opciones["gigantes"])
        extras.append((f"{'Número o letra gigante' if n == 1 else 'Números o letras gigantes'} «{opciones['gigantes']}» "
                       f"(100 cm, {n} {'pieza' if n == 1 else 'piezas'})", PRECIO_GIGANTE * n))
    return extras


# ------------------------------------------------------------------------------------------------------
def validar_opciones(id_comp: str, opciones: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Revisa las opciones de un complemento. Regresa las opciones limpias y los errores."""
    comp = POR_ID[id_comp]
    limpio: dict[str, Any] = {}
    errores: list[str] = []
    if comp.get("tipo") == "letrero":
        tamano, material = str(opciones.get("tamano") or ""), str(opciones.get("material") or "")
        if tamano not in MAX_POR_TAMANO:
            errores.append("Elija el tamaño del letrero.")
        if material not in dict(LETRERO_MATERIALES):
            errores.append("Elija el material del letrero.")
        color = str(opciones.get("color") or "")
        if color not in NOMBRE_COLOR:
            errores.append("Elija el color de las letras del letrero.")
        texto = limpiar_texto(opciones.get("texto"))
        aviso = error_letrero(texto, MAX_POR_TAMANO.get(tamano, MAX_LETRERO))
        if aviso:
            errores.append(aviso)
        limpio = {"tamano": tamano, "material": material, "color": color, "texto": texto}
    elif comp.get("tipo") == "globos":
        arreglo, material = str(opciones.get("arreglo") or ""), str(opciones.get("material") or "")
        if arreglo not in {c for c, _, _ in GLOBOS_ARREGLOS}:
            errores.append("Elija cuántos globos quiere (ramilletes, guirnalda o arco).")
        if material not in {c for c, _, _ in GLOBOS_MATERIALES}:
            errores.append("Elija el material de los globos.")
        crudos = opciones.get("colores") or []
        colores = [c for c in dict.fromkeys(crudos if isinstance(crudos, list) else [crudos]) if c in NOMBRE_COLOR]
        if not colores:
            errores.append("Elija al menos un color para los globos.")
        elif len(colores) > MAX_COLORES_GLOBOS:
            errores.append(f"Elija máximo {MAX_COLORES_GLOBOS} colores para los globos.")
        burbuja = limpiar_texto(opciones.get("burbuja"))
        if burbuja and (len(burbuja) > MAX_BURBUJA or not PATRON_BURBUJA.match(burbuja)):
            errores.append(f"El texto del globo burbuja admite hasta {MAX_BURBUJA} letras, números y espacios.")
        gigantes = limpiar_texto(opciones.get("gigantes")).replace(" ", "").upper()
        if gigantes and (len(gigantes) > MAX_GIGANTES or not PATRON_GIGANTES.match(gigantes)):
            errores.append(f"Los números o letras gigantes admiten hasta {MAX_GIGANTES} caracteres, sin espacios (ej. 15 o XV).")
        limpio = {"arreglo": arreglo, "material": material, "colores": colores[:MAX_COLORES_GLOBOS],
                  "burbuja": burbuja, "gigantes": gigantes}
    else:
        if comp.get("materiales"):
            material = str(opciones.get("material") or "")
            if material not in {m for m, _, _ in comp["materiales"]}:
                errores.append(f"Elija el material de «{comp['nombre']}».")
            limpio["material"] = material
        if comp.get("colores"):
            color = str(opciones.get("color") or "")
            if color not in NOMBRE_COLOR:
                errores.append(f"Elija el {comp['etiqueta_color'].lower()}.")
            limpio["color"] = color
    return limpio, errores


def elegidos() -> dict[str, dict[str, Any]]:
    """Lee la cookie y conserva solo lo que sigue siendo válido (la cookie la puede alterar el navegador).
    {"sin": True} marca que el cliente quitó del paquete el letrero o los globos."""
    try:
        guardado = json.loads(unquote(web.cookies().get(COOKIE, "")) or "{}")
    except ValueError:
        return {}
    if not isinstance(guardado, dict):
        return {}
    seleccion: dict[str, dict[str, Any]] = {}
    for id_comp, opciones in guardado.items():
        if id_comp not in POR_ID or not isinstance(opciones, dict):
            continue
        if opciones.get("sin") is True and id_comp in INCLUIBLES:
            seleccion[id_comp] = {"sin": True}
            continue
        limpio, errores = validar_opciones(id_comp, opciones)
        if not errores:
            seleccion[id_comp] = limpio
    return seleccion


def guardar(seleccion: dict[str, dict[str, Any]]) -> None:
    valor = quote(json.dumps(seleccion, ensure_ascii=False, separators=(",", ":")))
    web.setcookie(COOKIE, valor, 60 * 60 * 24 * 7, path="/", httponly=True, samesite="Lax")


def detalle(id_comp: str, opciones: dict[str, Any]) -> str:
    """«Mediano (90 × 30 cm), Madera, letras doradas, «FELIZ CUMPLE»»: lo que lee el equipo."""
    comp = POR_ID[id_comp]
    partes: list[str] = []
    if comp.get("tipo") == "letrero":
        partes = [nombre_de(LETRERO_TAMANOS, opciones["tamano"]), nombre_de(LETRERO_MATERIALES, opciones["material"]),
                  f"letras {PLURAL_F[opciones['color']]}", f"«{opciones['texto']}»"]
    elif comp.get("tipo") == "globos":
        colores = ", ".join(NOMBRE_COLOR[c].lower() for c in opciones["colores"])
        partes = [nombre_de(GLOBOS_ARREGLOS, opciones["arreglo"]),
                  nombre_de(GLOBOS_MATERIALES, opciones["material"]).split(" (")[0], f"colores: {colores}"]
    else:
        for clave, nombre, _ in comp.get("materiales", ()):
            if clave == opciones.get("material"):
                partes.append(nombre)
        if opciones.get("color"):
            partes.append(f"color {NOMBRE_COLOR[opciones['color']].lower()}")
    return ", ".join(p for p in partes if p)


def faltantes(seleccion: dict[str, dict[str, Any]], paquete: dict[str, Any] | None) -> list[str]:
    """Con paquete, el letrero y los globos se deben personalizar (o quitar) antes de reservar."""
    if not paquete:
        return []
    return [POR_ID[i]["nombre"].lower() for i in INCLUIBLES if i not in seleccion]


def resumen(seleccion: dict[str, dict[str, Any]], paquete: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Renglones de la cotización. Con paquete, letrero y globos llevan solo el ajuste contra lo incluido
    (puede ser negativo); los extras se cobran completos."""
    incluye = incluido_en(paquete)
    lista: list[dict[str, Any]] = []
    for comp in COMPLEMENTOS:
        id_comp = comp["id"]
        if id_comp not in seleccion:
            continue
        opciones = seleccion[id_comp]
        if id_comp in incluye:
            base = costo_base(id_comp, incluye[id_comp])
            if opciones.get("sin"):
                lista.append({"id": id_comp, "nombre": f"Sin {comp['nombre'].lower()} (venía en el paquete)", "precio": -base})
                continue
            lista.append({"id": id_comp, "nombre": f"{comp['nombre']} ({detalle(id_comp, opciones)}) — incluido en el paquete, ajuste",
                          "precio": costo_base(id_comp, opciones) - base})
        elif opciones.get("sin"):
            continue
        else:
            lista.append({"id": id_comp, "nombre": f"{comp['nombre']} ({detalle(id_comp, opciones)})",
                          "precio": costo_base(id_comp, opciones)})
        for nombre, precio in costo_extras(id_comp, opciones):
            lista.append({"id": id_comp, "nombre": nombre, "precio": precio})
    return lista


def precios_para_js() -> str:
    """Tablas de precios para que la página muestre el precio mientras el cliente elige."""
    return json.dumps({
        "letrero": {f"{t}|{m}": p for (t, m), p in PRECIO_LETRERO.items()},
        "maximos": MAX_POR_TAMANO,
        "arreglos": {c: p for c, _, p in GLOBOS_ARREGLOS},
        "factores": {c: f for c, _, f in GLOBOS_MATERIALES},
        "burbuja": PRECIO_BURBUJA, "gigante": PRECIO_GIGANTE,
    })


# ------------------------------------------------------------------------------------------------------
def pantalla(seleccion: dict[str, dict[str, Any]], marcados: set[str], errores: list[str],
             paquete: dict[str, Any] | None) -> Any:
    incluye = incluido_en(paquete)
    return render.complementos({  # type: ignore[attr-defined]
        "items": COMPLEMENTOS, "colores": COLORES, "seleccion": seleccion, "marcados": marcados,
        "errores": errores, "max_letrero": MAX_LETRERO, "letras": LETRAS, "paquete": paquete,
        "incluye": incluye, "incluido": describir_incluido(incluye),
        "tamanos": LETRERO_TAMANOS, "materiales_letrero": LETRERO_MATERIALES, "precio_letrero": PRECIO_LETRERO,
        "arreglos": GLOBOS_ARREGLOS, "materiales_globos": GLOBOS_MATERIALES, "max_colores": MAX_COLORES_GLOBOS,
        "precio_burbuja": PRECIO_BURBUJA, "precio_gigante": PRECIO_GIGANTE,
        "max_burbuja": MAX_BURBUJA, "max_gigantes": MAX_GIGANTES, "precios_js": precios_para_js(),
    })


def paquete_actual() -> dict[str, Any] | None:
    from mvc.controllers.publico.carrito import paquete_del_carrito  # evita la importación circular
    return paquete_del_carrito()


class Complementos:

    def GET(self) -> Any:
        requiere_cliente()
        paquete = paquete_actual()
        seleccion = elegidos()
        marcados = {i for i, o in seleccion.items() if not o.get("sin")}
        if paquete:  # lo que trae el paquete aparece marcado hasta que el cliente lo quite
            marcados |= {i for i in INCLUIBLES if not seleccion.get(i, {}).get("sin")}
        borrador = dict(seleccion)
        for id_comp, base in incluido_en(paquete).items():
            if id_comp not in borrador or borrador[id_comp].get("sin"):
                borrador[id_comp] = dict(base)   # se proponen tamaño/arreglo y material del paquete
        return pantalla(borrador, marcados, [], paquete)

    def POST(self) -> Any:
        requiere_cliente()
        paquete = paquete_actual()
        entrada = web.input(complemento=[], colores_globos=[])
        marcados = {i for i in entrada.complemento if i in POR_ID}
        seleccion: dict[str, dict[str, Any]] = {}
        borrador: dict[str, dict[str, Any]] = {}
        errores: list[str] = []
        for comp in COMPLEMENTOS:
            id_comp = comp["id"]
            opciones = {"material": entrada.get(f"material_{id_comp}", ""), "color": entrada.get(f"color_{id_comp}", ""),
                        "texto": entrada.get(f"texto_{id_comp}", ""), "tamano": entrada.get(f"tamano_{id_comp}", ""),
                        "arreglo": entrada.get(f"arreglo_{id_comp}", ""), "colores": list(entrada.colores_globos),
                        "burbuja": entrada.get("burbuja_globos", ""), "gigantes": entrada.get("gigantes_globos", "")}
            limpio, problemas = validar_opciones(id_comp, opciones)
            borrador[id_comp] = limpio
            if id_comp in marcados:
                errores.extend(problemas)
                seleccion[id_comp] = limpio
            elif paquete and id_comp in INCLUIBLES:
                seleccion[id_comp] = {"sin": True}   # lo quitó del paquete: se descuenta
        if errores:
            # Se vuelve a mostrar lo que escribió el cliente para que solo corrija lo que falta
            return pantalla(borrador, marcados, errores, paquete)
        guardar(seleccion)
        raise web.seeother("/agendamiento")
