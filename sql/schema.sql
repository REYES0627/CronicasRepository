-- =====================================================================
-- CRÓNICAS DE RESISTENCIA · esquema de base de datos (Supabase / PostgreSQL)
-- Ejecutar COMPLETO en Supabase > SQL Editor > New query > Run.
-- Orden de los archivos: 1) schema.sql  2) seed.sql  3) (opcional) prueba.sql
-- Si necesitas empezar de cero, ejecuta antes reiniciar.sql (borra todo).
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. TABLAS
-- ---------------------------------------------------------------------

-- Estado global del juego: una sola fila (id = 1).
create table juego (
  id          int primary key default 1 check (id = 1),
  estado      text not null default 'en_curso' check (estado in ('en_curso', 'cerrado')),
  cerrado_en  timestamptz
);

create table misiones (
  id             int generated always as identity primary key,
  numero         int not null unique check (numero between 1 and 4),
  titulo         text not null,
  capacidad      text not null,
  puntaje_max    int not null check (puntaje_max > 0),
  activa         boolean not null default false,
  mensaje_sombra text
);

create table brigadas (
  id         uuid primary key default gen_random_uuid(),
  nombre     text not null check (length(trim(nombre)) > 0),
  codigo     text not null unique check (codigo = upper(trim(codigo)) and length(codigo) >= 4),
  activa     boolean not null default true,
  creada_en  timestamptz not null default now()
);

create table integrantes (
  id          uuid primary key default gen_random_uuid(),
  brigada_id  uuid not null references brigadas (id) on delete cascade,
  nombre      text not null check (length(trim(nombre)) > 0),
  rol         text check (rol in ('coordinador', 'analista', 'cronista', 'relator', 'verificador')),
  creado_en   timestamptz not null default now()
);
create index integrantes_brigada_idx on integrantes (brigada_id);

create table fuentes (
  id           uuid primary key default gen_random_uuid(),
  mision_id    int not null references misiones (id) on delete cascade,
  codigo       text not null unique,            -- E-01, T-01, A-01...
  tipo         text not null check (tipo in ('documento', 'testimonio', 'imagen', 'mapa', 'evento', 'actor')),
  titulo       text not null,
  autor        text,
  fecha        text,                            -- texto: algunas fechas son aproximadas
  lugar        text,
  contenido    text,
  imagen_url   text,
  referencia   text,
  licencia     text,
  es_ficticia  boolean not null default true    -- true = dato de prueba
);
create index fuentes_mision_idx on fuentes (mision_id);

create table retos (
  id              uuid primary key default gen_random_uuid(),
  mision_id       int not null references misiones (id) on delete cascade,
  fuente_id       uuid references fuentes (id) on delete set null,
  orden           int not null,
  enunciado       text not null,
  tipo_respuesta  text not null check (tipo_respuesta in ('texto', 'orden', 'lugar')),
  opciones        jsonb,                        -- listas cerradas (orden y lugar)
  unique (mision_id, orden)
);

-- Filas de la rúbrica. "clave" solo se usa en criterios automáticos y NUNCA se envía al navegador.
create table criterios (
  id           uuid primary key default gen_random_uuid(),
  reto_id      uuid not null references retos (id) on delete cascade,
  orden        int not null,
  descripcion  text not null,
  puntos_max   int not null check (puntos_max > 0),
  califica     text not null default 'docente' check (califica in ('docente', 'auto')),
  clave        jsonb,
  unique (reto_id, orden)
);

-- Cada envío es una versión nueva (version la asigna un trigger).
create table respuestas (
  id          uuid primary key default gen_random_uuid(),
  brigada_id  uuid not null references brigadas (id) on delete cascade,
  reto_id     uuid not null references retos (id) on delete cascade,
  version     int not null default 0,
  contenido   jsonb not null,
  estado      text not null default 'pendiente' check (estado in ('pendiente', 'calificada', 'por_corregir')),
  creada_en   timestamptz not null default now(),
  unique (brigada_id, reto_id, version)
);
create index respuestas_reto_idx on respuestas (reto_id);
create index respuestas_estado_idx on respuestas (estado);

create table calificaciones (
  id                 uuid primary key default gen_random_uuid(),
  respuesta_id       uuid not null references respuestas (id) on delete cascade,
  criterio_id        uuid not null references criterios (id) on delete cascade,
  puntos             int not null check (puntos >= 0),
  retroalimentacion  text,
  calificada_en      timestamptz not null default now(),
  unique (respuesta_id, criterio_id)
);
create index calificaciones_respuesta_idx on calificaciones (respuesta_id);

-- Bonos y descuentos manuales del docente.
create table ajustes (
  id          uuid primary key default gen_random_uuid(),
  brigada_id  uuid not null references brigadas (id) on delete cascade,
  tipo        text not null check (tipo in ('desafio', 'archivo', 'otro')),
  puntos      int not null check (puntos <> 0),
  motivo      text not null check (length(trim(motivo)) > 0),
  creado_en   timestamptz not null default now()
);
create index ajustes_brigada_idx on ajustes (brigada_id);

insert into juego (id) values (1);

-- ---------------------------------------------------------------------
-- 2. TRIGGERS (reglas que la base de datos garantiza siempre)
-- ---------------------------------------------------------------------

-- 2.1 Número de versión automático por brigada y reto.
create or replace function trg_respuesta_version() returns trigger
language plpgsql as $$
begin
  select coalesce(max(version), 0) + 1
    into new.version
    from respuestas
   where brigada_id = new.brigada_id
     and reto_id = new.reto_id;
  return new;
end $$;

create trigger respuesta_version
  before insert on respuestas
  for each row execute function trg_respuesta_version();

-- 2.2 Una calificación debe corresponder al reto de la respuesta y no superar el máximo del criterio.
create or replace function trg_calificacion_validar() returns trigger
language plpgsql as $$
declare
  v_max        int;
  v_reto_crit  uuid;
  v_reto_resp  uuid;
begin
  select puntos_max, reto_id into v_max, v_reto_crit from criterios where id = new.criterio_id;
  select reto_id into v_reto_resp from respuestas where id = new.respuesta_id;

  if v_reto_crit is distinct from v_reto_resp then
    raise exception 'El criterio no pertenece al reto de esta respuesta';
  end if;
  if new.puntos > v_max then
    raise exception 'El puntaje (%) supera el máximo del criterio (%)', new.puntos, v_max;
  end if;
  return new;
end $$;

create trigger calificacion_validar
  before insert or update on calificaciones
  for each row execute function trg_calificacion_validar();

-- 2.3 Topes de los bonos: desafío +5 (hasta 2 veces) y aporte al archivo colectivo +5 (1 vez).
create or replace function trg_ajuste_validar() returns trigger
language plpgsql as $$
declare
  n int;
begin
  if new.tipo = 'desafio' then
    if new.puntos <> 5 then
      raise exception 'El bono de desafío vale +5';
    end if;
    select count(*) into n from ajustes where brigada_id = new.brigada_id and tipo = 'desafio';
    if n >= 2 then
      raise exception 'La brigada ya tiene 2 bonos de desafío';
    end if;
  elsif new.tipo = 'archivo' then
    if new.puntos <> 5 then
      raise exception 'El bono de aporte al archivo colectivo vale +5';
    end if;
    select count(*) into n from ajustes where brigada_id = new.brigada_id and tipo = 'archivo';
    if n >= 1 then
      raise exception 'La brigada ya tiene el bono de aporte al archivo colectivo';
    end if;
  end if;
  return new;
end $$;

create trigger ajuste_validar
  before insert on ajustes
  for each row execute function trg_ajuste_validar();

-- ---------------------------------------------------------------------
-- 3. VISTAS (la API solo lee estas vistas para puntajes y ranking)
-- ---------------------------------------------------------------------

-- 3.1 Respuesta vigente: por brigada y reto, la última versión que ya tiene calificaciones.
--     Así, mientras una versión reenviada espera corrección, sigue contando la anterior.
create or replace view v_respuestas_vigentes with (security_invoker = true) as
select distinct on (r.brigada_id, r.reto_id) r.*
  from respuestas r
 where exists (select 1 from calificaciones c where c.respuesta_id = r.id)
 order by r.brigada_id, r.reto_id, r.version desc;

-- 3.2 Puntaje, porcentaje y sello por brigada y misión (sello = 70 % o más de los puntos).
create or replace view v_puntaje_mision with (security_invoker = true) as
select b.id as brigada_id,
       m.id as mision_id,
       m.numero,
       m.titulo,
       m.puntaje_max,
       coalesce(sum(c.puntos), 0)::int as puntos,
       round(coalesce(sum(c.puntos), 0) * 100.0 / m.puntaje_max)::int as porcentaje,
       (coalesce(sum(c.puntos), 0) * 100.0 / m.puntaje_max >= 70) as sello
  from brigadas b
 cross join misiones m
  left join retos rt on rt.mision_id = m.id
  left join v_respuestas_vigentes rv on rv.reto_id = rt.id and rv.brigada_id = b.id
  left join calificaciones c on c.respuesta_id = rv.id
 group by b.id, m.id, m.numero, m.titulo, m.puntaje_max;

-- 3.3 Ranking: base + ajustes, tope de 165, nivel de credibilidad y desempate por la Misión 4.
create or replace view v_ranking with (security_invoker = true) as
with base as (
  select brigada_id,
         sum(puntos)::int as puntos_base,
         coalesce(sum(puntos) filter (where numero = 4), 0)::int as puntos_mision4
    from v_puntaje_mision
   group by brigada_id
), aj as (
  select brigada_id, sum(puntos)::int as puntos_ajustes
    from ajustes
   group by brigada_id
), t as (
  select b.id as brigada_id,
         b.nombre,
         coalesce(base.puntos_base, 0)    as puntos_base,
         coalesce(aj.puntos_ajustes, 0)   as puntos_ajustes,
         coalesce(base.puntos_mision4, 0) as puntos_mision4,
         least(165, greatest(0, coalesce(base.puntos_base, 0) + coalesce(aj.puntos_ajustes, 0))) as total
    from brigadas b
    left join base on base.brigada_id = b.id
    left join aj on aj.brigada_id = b.id
   where b.activa
)
select brigada_id,
       nombre,
       puntos_base,
       puntos_ajustes,
       puntos_mision4,
       total::int as total,
       case when total >= 135 then 'solido'
            when total >= 90  then 'consolidacion'
            else 'por_reforzar' end as nivel,
       rank() over (order by total desc, puntos_mision4 desc)::int as posicion
  from t;

-- 3.4 Bandeja del docente: la última versión de cada reto que sigue pendiente.
create or replace view v_pendientes with (security_invoker = true) as
select r.id as respuesta_id,
       r.brigada_id,
       b.nombre as brigada,
       m.numero as mision,
       rt.id as reto_id,
       rt.orden as reto_orden,
       rt.enunciado,
       r.version,
       r.creada_en
  from respuestas r
  join brigadas b on b.id = r.brigada_id
  join retos rt on rt.id = r.reto_id
  join misiones m on m.id = rt.mision_id
 where r.estado = 'pendiente'
   and r.version = (select max(x.version) from respuestas x
                     where x.brigada_id = r.brigada_id and x.reto_id = r.reto_id);

-- ---------------------------------------------------------------------
-- 4. FUNCIONES (el backend las llama con rpc)
-- ---------------------------------------------------------------------

-- 4.1 Califica una respuesta de forma atómica.
--     p_items = [{"criterio_id": "...", "puntos": 3, "retroalimentacion": "..."}, ...]
--     p_estado = 'calificada' o 'por_corregir'
create or replace function calificar_respuesta(p_respuesta uuid, p_items jsonb, p_estado text)
returns void
language plpgsql as $$
declare
  it jsonb;
begin
  if p_estado not in ('calificada', 'por_corregir') then
    raise exception 'Estado no válido: %', p_estado;
  end if;
  if not exists (select 1 from respuestas where id = p_respuesta) then
    raise exception 'La respuesta no existe';
  end if;

  for it in select * from jsonb_array_elements(p_items) loop
    insert into calificaciones (respuesta_id, criterio_id, puntos, retroalimentacion)
    values (p_respuesta,
            (it ->> 'criterio_id')::uuid,
            (it ->> 'puntos')::int,
            it ->> 'retroalimentacion')
    on conflict (respuesta_id, criterio_id) do update
      set puntos = excluded.puntos,
          retroalimentacion = excluded.retroalimentacion,
          calificada_en = now();
  end loop;

  update respuestas set estado = p_estado where id = p_respuesta;
end $$;

-- 4.2 Cierra o reabre el juego.
create or replace function cerrar_juego(p_cerrado boolean)
returns void
language sql as $$
  update juego
     set estado = case when p_cerrado then 'cerrado' else 'en_curso' end,
         cerrado_en = case when p_cerrado then now() else null end
   where id = 1;
$$;

-- ---------------------------------------------------------------------
-- 5. SEGURIDAD
--    Solo el backend (clave secreta / service_role) puede usar estas tablas.
--    RLS activado sin políticas + permisos retirados a anon y authenticated.
-- ---------------------------------------------------------------------
alter table juego           enable row level security;
alter table misiones        enable row level security;
alter table brigadas        enable row level security;
alter table integrantes     enable row level security;
alter table fuentes         enable row level security;
alter table retos           enable row level security;
alter table criterios       enable row level security;
alter table respuestas      enable row level security;
alter table calificaciones  enable row level security;
alter table ajustes         enable row level security;

revoke all on all tables    in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke all on all functions in schema public from public, anon, authenticated;

alter default privileges in schema public revoke all on tables    from anon, authenticated;
alter default privileges in schema public revoke all on sequences from anon, authenticated;
alter default privileges in schema public revoke all on functions from public, anon, authenticated;

grant all on all tables    in schema public to service_role;
grant all on all sequences in schema public to service_role;
grant execute on all functions in schema public to service_role;