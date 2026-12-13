"""Construye la rejilla de un mes para los calendarios (agendamiento y panel)."""
import calendar
from datetime import date, datetime, timedelta, timezone
from typing import Any

try:
    from zoneinfo import ZoneInfo
    ZONA = ZoneInfo("America/Mexico_City")
except Exception:  # sin base de datos de zonas horarias: centro de México, UTC-6 todo el año
    ZONA = timezone(timedelta(hours=-6), "CST")

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def ahora() -> datetime:
    """Hora local del negocio (Tulancingo). El servidor (Render) corre en UTC: con date.today(),
    después de las 18:00 en México ya «era mañana» y desaparecían los horarios del día."""
    return datetime.now(ZONA)


def hoy() -> date:
    return ahora().date()


def leer_mes(valor: str) -> date:
    """Convierte "2026-12" en el primer día del mes; si no es válido usa el mes actual."""
    try:
        anio, mes = valor.split("-")
        return date(int(anio), int(mes), 1)
    except (ValueError, AttributeError):
        actual = hoy()
        return date(actual.year, actual.month, 1)


def mes_vecino(primero: date, delta: int) -> str:
    total = primero.year * 12 + primero.month - 1 + delta
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def rejilla(primero: date) -> dict[str, Any]:
    """Semanas del mes (lunes a domingo). Los huecos son None."""
    semanas = calendar.Calendar(firstweekday=0).monthdatescalendar(primero.year, primero.month)
    dias = [[d if d.month == primero.month else None for d in semana] for semana in semanas]
    ultimo = calendar.monthrange(primero.year, primero.month)[1]
    return {
        "titulo": f"{MESES[primero.month - 1]} {primero.year}",
        "semanas": dias,
        "anterior": mes_vecino(primero, -1),
        "siguiente": mes_vecino(primero, 1),
        "clave": f"{primero.year:04d}-{primero.month:02d}",
        "desde": primero.isoformat(),
        "hasta": date(primero.year, primero.month, ultimo).isoformat(),
        "hoy": hoy(),
    }


def fecha_larga(valor: str) -> str:
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    try:
        f = date.fromisoformat(str(valor)[:10])
        return f"{dias[f.weekday()]} {f.day} de {MESES[f.month - 1]} de {f.year}"
    except ValueError:
        return str(valor or "")
