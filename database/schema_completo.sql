-- =====================================================================
-- SweetsPot · Script completo de la base de datos (PostgreSQL / Supabase)
-- Crea todas las tablas del sistema. Es seguro ejecutarlo varias veces.
-- =====================================================================

-- Categorías del catálogo (Dulces, Chocolate, Picantes, ...)
create table if not exists public.categorias (
    id      bigint generated always as identity primary key,
    nombre  text not null unique
);

-- Productos del catálogo (RF-05 a RF-08)
create table if not exists public.productos (
    id                 bigint generated always as identity primary key,
    codigo             text,
    nombre             text          not null,
    descripcion        text,
    categoria_id       bigint        not null references public.categorias(id),
    precio             numeric(10,2) not null check (precio >= 0),
    fotografia         text,
    sabores            text,
    ingredientes       text,
    medidas_cantidad   text,
    pedido_minimo      integer       not null default 1 check (pedido_minimo >= 1),
    capacidad_diaria   integer       check (capacidad_diaria >= 0),
    anticipacion_dias  integer       not null default 0 check (anticipacion_dias >= 0),
    disponible         boolean       not null default true,
    created_at         timestamptz   not null default now()
);

-- Paquetes de mesas armadas (RF-09 a RF-12)
create table if not exists public.paquetes (
    id                      bigint generated always as identity primary key,
    codigo                  text,
    nombre                  text          not null,
    descripcion             text,
    precio                  numeric(10,2) not null check (precio >= 0),
    fotografia              text,
    invitados_recomendados  integer       check (invitados_recomendados > 0),
    piezas_por_invitado     integer       check (piezas_por_invitado > 0),
    disponible              boolean       not null default true,
    created_at              timestamptz   not null default now()
);

-- Composición sugerida de cada paquete (relación N:M paquetes-productos)
create table if not exists public.paquete_productos (
    paquete_id   bigint  not null references public.paquetes(id)  on delete cascade,
    producto_id  bigint  not null references public.productos(id) on delete cascade,
    cantidad     integer not null check (cantidad > 0),
    primary key (paquete_id, producto_id)
);

-- Usuarios del panel de administración (RF-01 a RF-04)
create table if not exists public.usuarios (
    id             bigint generated always as identity primary key,
    email          text        not null,
    password_hash  text        not null,
    rol            text        not null default 'admin' check (rol in ('admin', 'empleado')),
    password_temporal_hash  text,          -- recuperación de contraseña (vigencia 30 min)
    temporal_expira         timestamptz,
    created_at     timestamptz not null default now()
);
create unique index if not exists usuarios_email_unico on public.usuarios (lower(email));

-- Tokens de las sesiones activas (RNT01)
create table if not exists public.sesiones_abiertas (
    id          bigint generated always as identity primary key,
    token       text        not null unique,
    usuario_id  bigint      references public.usuarios(id) on delete cascade,
    email       text        not null,
    created_at  timestamptz not null default now(),
    expira      timestamptz not null default (now() + interval '8 hours')
);

-- Horarios disponibles para agendar (RF-13 a RF-16)
create table if not exists public.horarios_disponibles (
    id                bigint generated always as identity primary key,
    fecha             date    not null,
    hora_inicio       time    not null,
    hora_fin          time    not null,
    capacidad_maxima  integer not null default 1 check (capacidad_maxima >= 1),
    pedidos_actuales  integer not null default 0 check (pedidos_actuales >= 0),
    estado            text    not null default 'disponible' check (estado in ('disponible', 'lleno', 'cerrado')),
    created_at        timestamptz not null default now(),
    check (hora_fin > hora_inicio)
);

-- Reservaciones de los clientes (RF-17 a RF-20)
create table if not exists public.reservaciones (
    id                bigint generated always as identity primary key,
    cliente_nombre    text          not null,
    cliente_telefono  text          not null,
    cliente_correo    text,
    nombre_evento     text,
    tipo_evento       text          not null,
    estilo            text,
    fecha_evento      date          not null,
    hora_inicio       time          not null,
    hora_fin          time,
    num_invitados     integer       check (num_invitados > 0),
    ubicacion         text          not null,
    ciudad            text,
    municipio         text,
    recinto           text,
    codigo_postal     text,
    tipo_espacio      text,
    referencias       text,
    paquete_id        bigint        references public.paquetes(id) on delete set null,
    horario_id        bigint        references public.horarios_disponibles(id) on delete set null,
    comentarios       text,
    total_estimado    numeric(12,2) check (total_estimado >= 0),
    estado            text          not null default 'pendiente'
                      check (estado in ('pendiente', 'confirmada', 'rechazada', 'cancelada', 'completada')),
    created_at        timestamptz   not null default now(),
    updated_at        timestamptz   not null default now()
);

-- Días bloqueados en la agenda (reservada para uso futuro)
create table if not exists public.bloqueos (
    id          bigint generated always as identity primary key,
    fecha       date        not null,
    motivo      text,
    alcance     text        not null default 'dia_completo',
    created_at  timestamptz not null default now()
);

-- Datos iniciales
insert into public.categorias (nombre)
values ('Agridulces'), ('Chocolate'), ('Dulces'), ('Picantes'), ('Tradicionales')
on conflict (nombre) do nothing;
