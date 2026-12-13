"""Personalización de la mesa: complementos con material, color y texto (se guardan en una cookie).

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
# «letras doradas», «globos rojos»…: el adjetivo en femenino/masculino plural
PLURAL_F = {"blanco": "blancas", "negro": "negras", "rojo": "rojas", "rosa": "rosas", "azul": "azules",
            "verde": "verdes", "amarillo": "amarillas", "dorado": "doradas", "plateado": "plateadas"}

COMPLEMENTOS: list[dict[str, Any]] = [
    {"id": "frascos", "nombre": "Frascos de vidrio", "descripcion": "Para servir dulces a granel.", "precio": 350},
    {"id": "charolas", "nombre": "Charolas y bases", "descripcion": "Pedestales y charolas decorativas.",
     "materiales": (("carton", "Cartón", 350), ("madera", "Madera", 450))},
    {"id": "letrero", "nombre": "Letrero personalizado", "descripcion": "Con el nombre o tema del evento.",
     "materiales": (("carton", "Cartón", 250), ("unicel", "Unicel", 300), ("madera", "Madera", 450)),
     "colores": True, "etiqueta_color": "Color de las letras", "texto": True},
    {"id": "bolsitas", "nombre": "Bolsitas para llevar", "descripcion": "Para que tus invitados se lleven dulces.", "precio": 250},
    {"id": "globos", "nombre": "Globos", "descripcion": "Decoración que acompaña la mesa.",
     "materiales": (("latex", "Látex", 500), ("metalico", "Metálico", 500)),
     "colores": True, "etiqueta_color": "Color de los globos"},
    {"id": "mantel", "nombre": "Mantel y cubremesa", "descripcion": "Para vestir la mesa en el color de tu evento.",
     "materiales": (("tela", "Tela", 200), ("satin", "Satín", 200)),
     "colores": True, "etiqueta_color": "Color del mantel"},
]
POR_ID = {c["id"]: c for c in COMPLEMENTOS}
for _c in COMPLEMENTOS:  # precio «desde» para mostrar en la tarjeta
    _c["desde"] = min(p for _, _, p in _c["materiales"]) if _c.get("materiales") else _c["precio"]

# Letrero: alfabeto español (con vocales acentuadas, Ü y Ñ) y espacios; máximo 27 caracteres
LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
PATRON_LETRERO = re.compile(rf"^[{LETRAS} ]+$")
MAX_LETRERO = 27
COOKIE = "complementos"


def limpiar_texto(texto: str) -> str:
    """Une los espacios repetidos y compone los acentos (una «á» escrita como a + ´ cuenta como 1 letra)."""
    return " ".join(unicodedata.normalize("NFC", str(texto or "")).split())


def error_letrero(texto: str) -> str:
    if not texto:
        return "Escriba el texto del letrero."
    if len(texto) > MAX_LETRERO:
        return f"El texto del letrero puede tener máximo {MAX_LETRERO} caracteres (contando espacios); tiene {len(texto)}."
    if not PATRON_LETRERO.match(texto):
        return "El letrero solo admite letras del alfabeto español (incluidas Ñ y vocales con acento) y espacios."
    return ""


def validar_opciones(id_comp: str, opciones: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    """Revisa material, color y texto de un complemento. Regresa las opciones limpias y los errores."""
    comp = POR_ID[id_comp]
    limpio: dict[str, str] = {}
    errores: list[str] = []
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
    if comp.get("texto"):
        texto = limpiar_texto(opciones.get("texto", ""))
        aviso = error_letrero(texto)
        if aviso:
            errores.append(aviso)
        limpio["texto"] = texto
    return limpio, errores


def elegidos() -> dict[str, dict[str, str]]:
    """Lee la cookie y conserva solo los complementos cuyas opciones siguen siendo válidas
    (la cookie la puede alterar el navegador, así que se revisa en cada lectura)."""
    try:
        guardado = json.loads(unquote(web.cookies().get(COOKIE, "")) or "{}")
    except ValueError:
        return {}
    if not isinstance(guardado, dict):
        return {}
    seleccion: dict[str, dict[str, str]] = {}
    for id_comp, opciones in guardado.items():
        if id_comp in POR_ID and isinstance(opciones, dict):
            limpio, errores = validar_opciones(id_comp, opciones)
            if not errores:
                seleccion[id_comp] = limpio
    return seleccion


def guardar(seleccion: dict[str, dict[str, str]]) -> None:
    valor = quote(json.dumps(seleccion, ensure_ascii=False, separators=(",", ":")))
    web.setcookie(COOKIE, valor, 60 * 60 * 24 * 7, path="/", httponly=True, samesite="Lax")


def precio(id_comp: str, opciones: dict[str, str]) -> int:
    comp = POR_ID[id_comp]
    for clave, _, valor in comp.get("materiales", ()):
        if clave == opciones.get("material"):
            return valor
    return comp.get("precio", comp["desde"])


def detalle(id_comp: str, opciones: dict[str, str]) -> str:
    """«Madera, letras doradas, «FELIZ CUMPLE»»: lo que lee el equipo en la reservación."""
    comp = POR_ID[id_comp]
    partes = []
    for clave, nombre, _ in comp.get("materiales", ()):
        if clave == opciones.get("material"):
            partes.append(nombre)
    if opciones.get("color"):
        if id_comp == "letrero":
            partes.append(f"letras {PLURAL_F[opciones['color']]}")
        else:
            partes.append(f"color {NOMBRE_COLOR[opciones['color']].lower()}")
    if opciones.get("texto"):
        partes.append(f"«{opciones['texto']}»")
    return ", ".join(partes)


def resumen(seleccion: dict[str, dict[str, str]]) -> list[dict[str, Any]]:
    """Complementos elegidos con su precio según el material (los usa la cotización)."""
    lista = []
    for comp in COMPLEMENTOS:
        if comp["id"] in seleccion:
            opciones = seleccion[comp["id"]]
            texto = detalle(comp["id"], opciones)
            lista.append({"id": comp["id"], "nombre": f"{comp['nombre']} ({texto})" if texto else comp["nombre"],
                          "precio": precio(comp["id"], opciones)})
    return lista


def pantalla(seleccion: dict[str, dict[str, str]], marcados: set[str], errores: list[str]) -> Any:
    return render.complementos({  # type: ignore[attr-defined]
        "items": COMPLEMENTOS, "colores": COLORES, "seleccion": seleccion, "marcados": marcados,
        "errores": errores, "max_letrero": MAX_LETRERO, "letras": LETRAS,
    })


class Complementos:

    def GET(self) -> Any:
        requiere_cliente()
        seleccion = elegidos()
        return pantalla(seleccion, set(seleccion), [])

    def POST(self) -> Any:
        requiere_cliente()
        entrada = web.input(complemento=[])
        marcados = {i for i in entrada.complemento if i in POR_ID}
        seleccion: dict[str, dict[str, str]] = {}
        borrador: dict[str, dict[str, str]] = {}
        errores: list[str] = []
        for comp in COMPLEMENTOS:
            id_comp = comp["id"]
            opciones = {"material": entrada.get(f"material_{id_comp}", ""), "color": entrada.get(f"color_{id_comp}", ""),
                        "texto": entrada.get(f"texto_{id_comp}", "")}
            limpio, problemas = validar_opciones(id_comp, opciones)
            borrador[id_comp] = limpio
            if id_comp in marcados:
                errores.extend(problemas)
                seleccion[id_comp] = limpio
        if errores:
            # Se vuelve a mostrar lo que escribió el cliente para que solo corrija lo que falta
            return pantalla(borrador, marcados, errores)
        guardar(seleccion)
        raise web.seeother("/agendamiento")
