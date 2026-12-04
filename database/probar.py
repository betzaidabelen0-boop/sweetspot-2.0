"""Prueba rápida de conexión: python -m database.probar"""
from mvc.models.model_base import obtener_cliente

if __name__ == "__main__":
    for tabla in ("categorias", "productos", "paquetes", "usuarios", "horarios_disponibles", "sesiones_abiertas", "reservaciones"):
        try:
            obtener_cliente().table(tabla).select("*", count="exact").limit(0).execute()  # type: ignore[arg-type]
            print("OK   ", tabla)
        except Exception as error:
            print("FALLA", tabla, "->", error)
