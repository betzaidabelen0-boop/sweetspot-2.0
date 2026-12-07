"""Validaciones compartidas del formulario de usuarios (RF-02 y RF-03)."""
import re
from typing import Any

from mvc.controllers.admin.base import texto
from mvc.controllers.validar_password import errores_password
from mvc.models.model_usuarios import ROLES, ModelUsuarios

PATRON_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar(entrada: Any, nuevo: bool, excepto_id: int | None = None) -> tuple[dict[str, str], list[str]]:
    datos = {"email": texto(entrada, "email").lower(), "rol": texto(entrada, "rol") or "admin",
             "password": str(getattr(entrada, "password", "") or "")}
    errores: list[str] = []
    if not datos["email"]:
        errores.append("El correo es obligatorio.")
    elif not PATRON_CORREO.match(datos["email"]):
        errores.append("El correo no tiene un formato válido.")
    elif ModelUsuarios().correo_existe(datos["email"], excepto_id):
        errores.append("Ya existe un usuario con ese correo.")
    if nuevo and not datos["password"]:
        errores.append("La contraseña es obligatoria.")
    if datos["password"]:
        errores.extend(errores_password(datos["password"], datos["email"]))
    if datos["rol"] not in ROLES:
        errores.append("El rol no es válido.")
    return datos, errores
