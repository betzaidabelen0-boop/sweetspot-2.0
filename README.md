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
   (crea `sesiones_abiertas` y `horarios_disponibles`, **sin** horarios de ejemplo: solo existen los que
   el administrador da de alta en el panel) y después `database/migracion_clientes.sql` (cuentas de clientes).
   Si tu base tiene horarios de ejemplo de una versión anterior, revisa `database/limpiar_horarios_ejemplo.sql`.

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

## Cuentas de clientes

- Para ver el catálogo, armar el carrito, personalizar la mesa y reservar se necesita una cuenta **con el correo
  confirmado** (`/registro` → enlace por correo válido 24 h → `/entrar`). El inicio (`/`) sigue siendo público.
- **¿Olvidó su contraseña?** (`/olvide_password`): manda un enlace de un solo uso (30 min) para crear una nueva.
- Al reservar, el correo es siempre el de la cuenta (verificado) y el teléfono debe tener 10 dígitos.
- Los clientes están en la tabla `clientes`; el personal sigue en `usuarios` y entra por `/login`
  («Acceso del personal» en el pie de página).
- Requiere el envío de correos (Brevo, ver abajo). Pon `SITIO_URL` (p. ej. `https://tu-sitio.onrender.com`)
  para que los enlaces de los correos apunten al dominio correcto.

## Zona de servicio y personalización

- El sitio informa (sin bloquear pedidos) que la entrega y el montaje son solo en el municipio de Tulancingo, Hidalgo.
- Precios estimados (MXN, ficticios pero realistas); todos están en `mvc/controllers/publico/complementos.py`.
  - Letrero (letras del alfabeto español y espacios; 9 colores):

    | Tamaño | Letras | Cartón | Unicel | Madera |
    |---|---|---|---|---|
    | Chico 60 × 20 cm | 15 | 200 | 240 | 360 |
    | Mediano 90 × 30 cm | 27 | 250 | 300 | 450 |
    | Grande 120 × 40 cm | 27 | 380 | 450 | 680 |

  - Globos (1 a 3 colores; metálico cromado +40 %): 12 globos 180, 25 globos 350, 50 globos 650,
    guirnalda 2 m 750, guirnalda 3 m 1,050, arco 5 m 1,650. Extras: globo burbuja con nombre 180,
    número o letra gigante 150 c/u (máx. 4).
  - Frascos 350, charolas (cartón 350, madera 450), bolsitas 250, mantel (tela o satín 200, con color).
- Lo que trae cada paquete según sus invitados recomendados: hasta 30 → letrero chico de cartón + 25 globos;
  hasta 80 → letrero mediano de unicel + guirnalda de 2 m; más de 80 → letrero grande de madera + guirnalda de 3 m.
  El cliente puede cambiarlos: paga o se le descuenta solo la diferencia; si quita uno, se descuenta su valor.
  Debe elegir texto y colores antes de agendar.

## Capacidad

- Invitados: con paquete alcanza para sus invitados recomendados más 1 por cada 3 piezas extra; se acepta hasta
  10 % más (con aviso al equipo en los comentarios). Solo con productos: mínimo 1 pieza por invitado
  (se recomiendan 3). Máximo 1000 invitados.
- Montajes por día: tabla `configuracion` (`database/migracion_capacidad.sql`, por defecto 2). Los días que llegan
  al límite se muestran «Lleno». Si la tabla no existe se usa 2.
- Horarios: no se pueden encimar en un mismo día; la capacidad de cada horario es cuántos montajes caben en él.
- Una reservación registrada desde el panel ocupa el horario que cubre su hora de inicio.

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
