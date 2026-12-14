"""RF-18 / RF-19: validación de los datos de una reservación (público y panel)."""
from typing import Any

from mvc.controllers.admin.base import fecha_valida, hora_valida, numero, texto
from mvc.controllers.clientes.validar import error_correo, normalizar_telefono
from mvc.models.model_reservaciones import ESTADOS

TIPOS_EVENTO = ("Boda", "XV años", "Cumpleaños", "Bautizo", "Baby shower", "Graduación", "Corporativo", "Otro")
ESTILOS = ("Romántico", "Elegante", "Infantil", "Rústico", "Moderno", "Temático")
TIPOS_ESPACIO = ("Salón cerrado", "Jardín con área techada", "Jardín al aire libre", "Casa particular", "Otro")

MAX_INVITADOS = 1000

OBLIGATORIOS = (("cliente_nombre", "El nombre es obligatorio."), ("cliente_telefono", "El teléfono es obligatorio."),
                ("tipo_evento", "El tipo de evento es obligatorio."), ("ubicacion", "La ubicación es obligatoria."))


def validar(entrada: Any, con_estado: bool = False) -> tuple[dict[str, Any], list[str]]:
    errores: list[str] = []
    invitados = numero(texto(entrada, "num_invitados"), entero=True)
    datos: dict[str, Any] = {campo: texto(entrada, campo) for campo in (
        "cliente_nombre", "cliente_telefono", "cliente_correo", "nombre_evento", "tipo_evento", "estilo",
        "fecha_evento", "hora_inicio", "hora_fin", "ubicacion", "ciudad", "municipio", "recinto",
        "codigo_postal", "tipo_espacio", "referencias", "comentarios", "paquete_id")}
    datos["num_invitados"] = invitados
    for campo, aviso in OBLIGATORIOS:
        if not datos[campo]:
            errores.append(aviso)
    if datos["cliente_telefono"]:
        # Teléfono de México: se guarda con 10 dígitos para poder marcar o escribir por WhatsApp sin dudas
        telefono = normalizar_telefono(datos["cliente_telefono"])
        if telefono is None:
            errores.append("El teléfono debe tener exactamente 10 dígitos, sin lada (ej. 7751234567).")
        else:
            datos["cliente_telefono"] = telefono
    if datos["cliente_correo"] and error_correo(datos["cliente_correo"]):
        errores.append("El correo no tiene un formato válido.")
    if not fecha_valida(datos["fecha_evento"]):
        errores.append("La fecha es obligatoria.")
    if not hora_valida(datos["hora_inicio"]):
        errores.append("La hora es obligatoria.")
    if datos["hora_fin"] and not hora_valida(datos["hora_fin"]):
        errores.append("La hora de fin no es válida.")
    if invitados is None or invitados <= 0:
        errores.append("El número de invitados debe ser mayor a cero.")
    elif invitados > MAX_INVITADOS:
        errores.append(f"El número de invitados no puede ser mayor a {MAX_INVITADOS}. Para eventos más grandes, escríbanos.")
    if con_estado:
        datos["estado"] = texto(entrada, "estado") or "pendiente"
        if datos["estado"] not in ESTADOS:
            errores.append("El estado no es válido.")
        total = numero(texto(entrada, "total_estimado") or "0")
        if total is None or total < 0:
            errores.append("El total estimado debe ser mayor o igual a cero.")
        datos["total_estimado"] = total
    for campo in list(datos):
        if datos[campo] == "":
            datos[campo] = None
    return datos, errores
