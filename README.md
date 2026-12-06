# SweetsPot 2.0

Aplicación web para cotizar y reservar mesas de dulces. Python + web.py (patrón MVC) + Supabase.

## Cómo correrlo

1. Instala las dependencias (Python 3.12 o superior):

   ```bash
   pip install -r requirements.txt
   ```

2. Copia `.env.example` como `.env` y llena `SUPABASE_URL`, `SUPABASE_KEY` y `SECRET_KEY`.
   **Las llaves nunca van en este README ni en ningún archivo que se suba a GitHub.**

3. Solo la primera vez: en Supabase → SQL Editor, ejecuta `database/schema.sql`
   (crea `sesiones_abiertas` y `horarios_disponibles`).

4. Crea tu usuario administrador:

   ```bash
   python -m database.crear_admin
   ```

5. Arranca el servidor y abre http://localhost:8080:

   ```bash
   python app.py
   ```

   El panel está en `/login` (enlace «Mi cuenta»).

Para comprobar la conexión con cada tabla: `python -m database.probar`.

## Roles y recuperación de contraseña

- **admin**: todo el panel, incluido «Usuarios». **empleado**: todo menos «Usuarios» (recibe 403 si entra por el enlace).
- **Recuperar contraseña** (`/recuperar_password`): manda al correo una contraseña temporal de un solo uso (30 min);
  al entrar con ella el sistema obliga a crear una nueva. La contraseña anterior sigue sirviendo hasta que se cambie.
  1. Ejecuta una vez `database/migracion_recuperar_password.sql` en Supabase → SQL Editor.
  2. Crea una cuenta gratis en [Brevo](https://www.brevo.com) (300 correos/día), verifica tu correo en
     *Senders* y crea una llave en *SMTP & API → API Keys*.
  3. Agrega `BREVO_API_KEY` y `CORREO_REMITENTE` (el correo verificado) al `.env` y a Render → Environment.

## Estructura

```
app.py                         rutas y sesión de web.py
mvc/models/                    acceso a Supabase (un modelo por tabla) y seguridad (hash)
mvc/controllers/publico/       lo que ve el cliente
mvc/controllers/admin/         login, cerrar_sesion, index y un controlador por acción:
    usuarios/  productos/  paquetes/  horarios/  reservaciones/
        lista_*.py  ver_*.py  insertar_*.py  actualizar_*.py  borrar_*.py
mvc/views/publico/  mvc/views/admin/    plantillas (web.template.render)
static/css/                    base, componentes, público, admin
static/fotos/                  fotos que sube el administrador (no se versionan)
database/                      schema.sql, crear_admin.py, probar.py
docs/                          casos de uso (PDF) y capturas de las interfaces
```

## Seguridad

- **Rutas privadas:** todo `/admin/*` valida en cada petición que la sesión de web.py tenga un token vigente
  en la tabla `sesiones_abiertas`. Sin sesión, redirige a `/login` aunque se conozca el enlace.
- **URLs firmadas (anti-IDOR):** ningún id viaja solo; las URL llevan `id:HMAC-SHA256`. Si alguien cambia
  el número o la firma, el sistema responde «no encontrado».
- **Contraseñas** guardadas con PBKDF2-SHA256 y sal aleatoria.
- **Formularios del panel** con token anti-CSRF; cookies `httponly` y `SameSite=Lax`.
- **Antes de publicar:** usa la llave secreta (`sb_secret_…`) en el `.env`, activa RLS en todas las tablas
  y pon `COOKIE_SEGURA=1` cuando el sitio esté en HTTPS.
