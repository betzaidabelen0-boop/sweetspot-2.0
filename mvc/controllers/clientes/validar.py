"""Validación de los datos de contacto de los clientes (registro y agendamiento)."""
import re

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ .'-]{1,79}$")


def normalizar_telefono(valor: str) -> str | None:
    """Teléfono de México a 10 dígitos. Acepta espacios, guiones, paréntesis y la lada +52 / 52 / +521.
    Regresa None si no quedan exactamente 10 dígitos."""
    digitos = re.sub(r"\D", "", str(valor or ""))
    if len(digitos) == 13 and digitos.startswith("521"):
        digitos = digitos[3:]
    elif len(digitos) == 12 and digitos.startswith("52"):
        digitos = digitos[2:]
    if len(digitos) != 10 or len(set(digitos)) == 1:  # 0000000000, 5555555555… no son reales
        return None
    return digitos


def telefono_legible(digitos: str) -> str:
    """7751234567 → 775 123 4567."""
    return f"{digitos[:3]} {digitos[3:6]} {digitos[6:]}" if len(digitos or "") == 10 else str(digitos or "")


def error_nombre(nombre: str) -> str:
    if not nombre:
        return "El nombre es obligatorio."
    if not PATRON_NOMBRE.match(nombre):
        return "El nombre solo puede llevar letras y espacios (de 2 a 80 caracteres)."
    return ""


def error_correo(correo: str) -> str:
    if not correo:
        return "El correo es obligatorio."
    if len(correo) > 254 or not PATRON_CORREO.match(correo):
        return "El correo no tiene un formato válido."
    return ""
