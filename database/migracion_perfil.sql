-- Preferencia de "Mi perfil": recibir por correo un aviso de cada reservación nueva.
alter table public.usuarios add column if not exists avisos_correo boolean not null default false;
