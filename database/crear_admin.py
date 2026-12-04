"""Crea (o restablece) un usuario administrador desde la terminal.

Uso:  python -m database.crear_admin
"""
import getpass
import sys

from mvc.models.model_base import hash_password, obtener_cliente


def main() -> None:
    email = input("Correo del administrador: ").strip().lower()
    password = getpass.getpass("Contraseña (mínimo 8 caracteres): ")
    if not email or len(password) < 8:
        sys.exit("Correo vacío o contraseña demasiado corta.")
    tabla = obtener_cliente().table("usuarios")
    existente = tabla.select("id").ilike("email", email).execute().data
    if existente:
        tabla.update({"password_hash": hash_password(password), "rol": "admin"}).eq("id", existente[0]["id"]).execute()
        print("Contraseña actualizada para", email)
    else:
        tabla.insert({"email": email, "password_hash": hash_password(password), "rol": "admin"}).execute()
        print("Administrador creado:", email)


if __name__ == "__main__":
    main()
