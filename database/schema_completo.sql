-- ---------------------------------------------------------------------
-- 1. Usuarios y sesiones
-- ---------------------------------------------------------------------
create table public.usuarios (
    id                      bigint generated always as identity primary key,
    email                   text        not null,
    password_hash           text        not null,
    rol                     text        not null default 'admin' check (rol in ('admin', 'empleado')),
    created_at              timestamptz not null default now(),
    password_temporal_hash  text,
    temporal_expira         timestamptz,
    avisos_correo           boolean     not null default false,
    nombre                  text,
    foto                    text
);
create unique index usuarios_email_unico on public.usuarios (lower(email));

-- Cuentas de clientes (separadas del personal): verificación por correo y recuperación por enlace
create table public.clientes (
    id                   bigint generated always as identity primary key,
    nombre               text        not null,
    email                text        not null,
    telefono             text        not null check (telefono ~ '^[0-9]{10}$'),
    password_hash        text        not null,
    verificado           boolean     not null default false,
    verificacion_hash    text,
    verificacion_expira  timestamptz,
    recuperacion_hash    text,
    recuperacion_expira  timestamptz,
    created_at           timestamptz not null default now()
);
create unique index clientes_email_unico on public.clientes (lower(email));

create table public.sesiones_abiertas (
    id          bigint generated always as identity primary key,
    token       text        not null unique,
    usuario_id  bigint      references public.usuarios(id),
    email       text        not null,
    created_at  timestamptz not null default now(),
    expira      timestamptz not null default (now() + interval '8 hours')
);

-- ---------------------------------------------------------------------
-- 2. Catálogo: categorías, productos, paquetes y servicios
-- ---------------------------------------------------------------------
create table public.categorias (
    id      bigint generated always as identity primary key,
    nombre  text not null unique
);

create table public.productos (
    id                 bigint generated always as identity primary key,
    codigo             text unique,
    nombre             text        not null,
    descripcion        text,
    categoria_id       bigint      not null references public.categorias(id),
    precio             numeric     not null check (precio >= 0),
    fotografia         text,
    sabores            text,
    ingredientes       text,
    medidas_cantidad   text,
    pedido_minimo      integer     not null default 1 check (pedido_minimo > 0),
    capacidad_diaria   integer     check (capacidad_diaria is null or capacidad_diaria > 0),
    anticipacion_dias  integer     not null default 0 check (anticipacion_dias >= 0),
    disponible         boolean     not null default true,
    created_at         timestamptz not null default now()
);

create table public.paquetes (
    id                      bigint generated always as identity primary key,
    codigo                  text unique,
    nombre                  text        not null,
    descripcion             text,
    precio                  numeric     not null check (precio >= 0),
    ajuste_precio           numeric     not null default 0,
    invitados_recomendados  integer     check (invitados_recomendados is null or invitados_recomendados > 0),
    piezas_por_invitado     integer     check (piezas_por_invitado is null or piezas_por_invitado > 0),
    horas_uso               integer     check (horas_uso is null or horas_uso > 0),
    fotografia              text,
    disponible              boolean     not null default true,
    created_at              timestamptz not null default now()
);

create table public.paquete_productos (
    paquete_id   bigint  not null references public.paquetes(id),
    producto_id  bigint  not null references public.productos(id),
    cantidad     integer not null check (cantidad > 0),
    primary key (paquete_id, producto_id)
);

create table public.servicios (
    id           bigint generated always as identity primary key,
    nombre       text    not null unique,
    descripcion  text,
    precio       numeric not null default 0 check (precio >= 0),
    disponible   boolean not null default true
);

create table public.paquete_servicios (
    paquete_id   bigint not null references public.paquetes(id),
    servicio_id  bigint not null references public.servicios(id),
    primary key (paquete_id, servicio_id)
);

-- ---------------------------------------------------------------------
-- 3. Configuración, disponibilidad y agenda
-- ---------------------------------------------------------------------
create table public.configuracion (
    id                     smallint not null default 1 primary key check (id = 1),
    montajes_max_por_dia   integer  not null default 2 check (montajes_max_por_dia > 0),
    anticipacion_min_dias  integer  not null default 15 check (anticipacion_min_dias >= 0)
);

create table public.bloqueos (
    id          bigint generated always as identity primary key,
    fecha       date        not null,
    motivo      text,
    alcance     text        not null default 'dia_completo' check (alcance in ('dia_completo', 'parcial')),
    created_at  timestamptz not null default now()
);

create table public.horarios_disponibles (
    id                bigint generated always as identity primary key,
    fecha             date        not null,
    hora_inicio       time        not null,
    hora_fin          time        not null,
    capacidad_maxima  integer     not null default 1 check (capacidad_maxima >= 1),
    pedidos_actuales  integer     not null default 0 check (pedidos_actuales >= 0),
    estado            text        not null default 'disponible' check (estado in ('disponible', 'lleno', 'cerrado')),
    created_at        timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- 4. Reservaciones y su detalle
-- ---------------------------------------------------------------------
create table public.reservaciones (
    id                bigint generated always as identity primary key,
    cliente_nombre    text        not null,
    cliente_telefono  text        not null,
    cliente_correo    text,
    nombre_evento     text,
    tipo_evento       text        not null,
    estilo            text,
    fecha_evento      date        not null,
    hora_inicio       time        not null,
    hora_fin          time,
    num_invitados     integer     check (num_invitados > 0),
    ubicacion         text        not null,
    ciudad            text,
    municipio         text,
    recinto           text,
    codigo_postal     text,
    tipo_espacio      text,
    referencias       text,
    paquete_id        bigint      references public.paquetes(id),
    comentarios       text,
    total_estimado    numeric     not null default 0 check (total_estimado >= 0),
    estado            text        not null default 'pendiente'
                      check (estado in ('pendiente', 'en_revision', 'propuesta', 'confirmada',
                                        'rechazada', 'cancelada', 'completada')),
    created_at        timestamptz not null default now(),
    updated_at        timestamptz not null default now(),
    horario_id        bigint      references public.horarios_disponibles(id),
    cliente_id        bigint      references public.clientes(id) on delete set null
);

create table public.reservacion_items (
    id               bigint generated always as identity primary key,
    reservacion_id   bigint  not null references public.reservaciones(id),
    producto_id      bigint  references public.productos(id),
    nombre_producto  text    not null,
    cantidad         integer not null check (cantidad > 0),
    precio_unitario  numeric not null check (precio_unitario >= 0)
);

create table public.reservacion_servicios (
    id               bigint generated always as identity primary key,
    reservacion_id   bigint  not null references public.reservaciones(id),
    servicio_id      bigint  references public.servicios(id),
    nombre_servicio  text    not null,
    precio           numeric not null default 0 check (precio >= 0)
);

create table public.reservacion_historial (
    id               bigint generated always as identity primary key,
    reservacion_id   bigint      not null references public.reservaciones(id) on delete cascade,
    estado_anterior  text,
    estado_nuevo     text        not null,
    autor            text        not null,
    motivo           text,
    created_at       timestamptz not null default now()
);
create index reservacion_historial_idx on public.reservacion_historial (reservacion_id);
