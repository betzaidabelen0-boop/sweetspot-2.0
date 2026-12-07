"""Reglas mínimas para una contraseña nueva: sin exigir símbolos, solo evitar las obvias (12345678, password…)."""

COMUNES = {
    "password", "contraseña", "contrasena", "qwerty", "qwertyuiop", "asdfghjkl", "iloveyou", "sweetspot",
    "admin123", "abc12345", "password1", "12345678a", "a1234567", "qwerty123", "11111111a", "mexico123",
}
SECUENCIAS = "0123456789 9876543210 abcdefghijklmnopqrstuvwxyz zyxwvutsrqponmlkjihgfedcba qwertyuiop asdfghjkl"


def es_secuencia(texto: str) -> bool:
    """True si es una tira de la misma letra o una secuencia (12345678, abcdefgh, qwerty…)."""
    t = texto.lower()
    return len(set(t)) <= 2 or any(t in s for s in SECUENCIAS.split())


def errores_password(password: str, email: str = "") -> list[str]:
    errores = []
    if len(password) < 8:
        errores.append("La contraseña debe tener al menos 8 caracteres.")
        return errores
    base = password.lower().rstrip("0123456789!.")
    if password.lower() in COMUNES or base in COMUNES or es_secuencia(password) or (base and es_secuencia(base)):
        errores.append("Esa contraseña es muy fácil de adivinar; elige otra.")
    elif not any(c.isalpha() for c in password) or not any(not c.isalpha() for c in password):
        errores.append("La contraseña debe combinar letras con números o símbolos.")
    usuario = email.split("@")[0].lower()
    if len(usuario) >= 4 and usuario in password.lower():
        errores.append("La contraseña no debe contener tu correo.")
    return errores
