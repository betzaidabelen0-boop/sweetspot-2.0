"""Validación de los datos de contacto de los clientes (registro y agendamiento)."""
import re

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ .'-]{1,79}$")


def normalizar_telefono(valor: str) -> str | None:
    """Teléfono de México: exactamente 10 dígitos (solo se ignoran espacios y guiones).
    No acepta lada internacional (+52), letras ni otros signos. Regresa None si no es válido."""
    texto = re.sub(r"[\s-]", "", str(valor or ""))
    if not re.fullmatch(r"[0-9]{10}", texto) or len(set(texto)) == 1:  # 0000000000, 5555555555… no son reales
        return None
    return texto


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
