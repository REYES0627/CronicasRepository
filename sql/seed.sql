-- =====================================================================
-- CRÓNICAS DE RESISTENCIA · datos iniciales
-- Ejecutar DESPUÉS de schema.sql (una sola vez).
-- Carga: 4 misiones, la rúbrica completa (27 criterios = 150 puntos) y las fuentes.
-- Los textos de las fuentes son de PRUEBA (es_ficticia = true): hay que
-- reemplazarlos por los fragmentos verificados (ver la nota final).
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. MISIONES (todas inician cerradas: el docente las activa desde su panel)
-- ---------------------------------------------------------------------
insert into misiones (numero, titulo, capacidad, puntaje_max, activa, mensaje_sombra) values
(1, 'El archivo de La Breña',
    'Interpreta críticamente fuentes diversas', 30, false,
    'Borré quién escribió estos documentos y cuándo. Sin su origen, nada de lo que dicen puede creerse. Devuélvanselo, si pueden.'),
(2, 'Tras las huellas de la resistencia',
    'Comprende el tiempo histórico', 30, false,
    'Mezclé el orden de los hechos y borré los lugares del mapa. Veamos si logran ordenar lo que desordené.'),
(3, 'Las voces de la resistencia',
    'Interpreta fuentes y elabora explicaciones', 30, false,
    'Dejé en el relato solo a unos pocos protagonistas. ¿Se atreven a recuperar a todos los demás?'),
(4, 'Reconstruyendo La Breña',
    'Elabora explicaciones sobre procesos históricos', 60, false,
    'Reescribí el desenlace. Solo una explicación sustentada con evidencias podrá deshacerlo.');

-- ---------------------------------------------------------------------
-- 2. FUENTES (títulos del banco de fuentes; contenido de PRUEBA)
-- ---------------------------------------------------------------------
insert into fuentes (mision_id, codigo, tipo, titulo, autor, fecha, lugar, contenido, referencia, licencia, es_ficticia)
select m.id, v.codigo, v.tipo, v.titulo, v.autor, v.fecha, v.lugar, v.contenido, v.referencia, v.licencia, true
from (values
  -- Misión 1: documentos
  (1, 'E-01', 'documento',  'Primera memoria de Cáceres sobre la campaña', 'AUTOR DE PRUEBA', '1883', 'Tarma',
      'TEXTO DE PRUEBA. Reemplazar por el fragmento verificado (máximo 150 palabras).', 'REFERENCIA DE PRUEBA', 'LICENCIA DE PRUEBA'),
  (1, 'E-02', 'testimonio', 'Memorias de Antonia Moreno de Cáceres', 'AUTOR DE PRUEBA', 'FECHA DE PRUEBA', 'LUGAR DE PRUEBA',
      'TEXTO DE PRUEBA. Reemplazar por el fragmento verificado (máximo 150 palabras).', 'REFERENCIA DE PRUEBA', 'LICENCIA DE PRUEBA'),
  (1, 'E-03', 'mapa',       'Mapa de la campaña de la Breña', 'AUTOR DE PRUEBA', 'FECHA DE PRUEBA', 'Sierra central',
      'DESCRIPCIÓN DE PRUEBA. Reemplazar por la nota de contexto y subir la imagen (imagen_url).', 'REFERENCIA DE PRUEBA', 'LICENCIA DE PRUEBA'),
  -- Misión 2: acontecimientos
  (2, 'T-01', 'evento',     'Organización de la resistencia (1881)', null, '1881', 'Sierra central',
      'TEXTO DE PRUEBA. Reemplazar por el resumen verificado de la tarjeta T-01.', null, null),
  (2, 'T-02', 'evento',     'Resistencia en el valle del Mantaro (1882)', null, '1882', 'Valle del Mantaro, Junín',
      'TEXTO DE PRUEBA. Reemplazar por el resumen verificado de la tarjeta T-02.', null, null),
  (2, 'T-03', 'evento',     'Huamachuco y el desenlace (1883)', null, '1883', 'Huamachuco, La Libertad',
      'TEXTO DE PRUEBA. Reemplazar por el resumen verificado de la tarjeta T-03.', null, null),
  -- Misión 3: actores
  (3, 'A-01', 'actor',      'Comunidades campesinas del centro', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hicieron / no se puede afirmar).', null, null),
  (3, 'A-02', 'actor',      'Guerrillas y soldados de la resistencia', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hicieron / no se puede afirmar).', null, null),
  (3, 'A-03', 'actor',      'Andrés Avelino Cáceres, jefe de la resistencia', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hizo / no se puede afirmar).', null, null),
  (3, 'A-04', 'actor',      'Antonia Moreno de Cáceres', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hizo / no se puede afirmar).', null, null),
  (3, 'A-05', 'actor',      'Fuerzas chilenas de ocupación', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hicieron / no se puede afirmar).', null, null),
  (3, 'A-06', 'actor',      'Miguel Iglesias y los sectores que buscaban la paz', null, null, null,
      'TEXTO DE PRUEBA. Reemplazar por la tarjeta verificada (qué hicieron / no se puede afirmar).', null, null)
) as v(mision, codigo, tipo, titulo, autor, fecha, lugar, contenido, referencia, licencia)
join misiones m on m.numero = v.mision;

-- ---------------------------------------------------------------------
-- 3. RETOS
--    Nota: la rúbrica evalúa 3 tarjetas de actores en la Misión 3. Se dejaron
--    A-01, A-02 y A-03 como retos; A-04 a A-06 quedan cargadas por si se usan.
-- ---------------------------------------------------------------------
insert into retos (mision_id, fuente_id, orden, enunciado, tipo_respuesta, opciones)
select m.id, f.id, v.orden, v.enunciado, v.tipo, v.opciones::jsonb
from (values
  (1, 'E-01', 1, 'Analiza la fuente E-01: ¿quién la produjo y cuándo? ¿Qué información ofrece (distingue lo que dice de lo que se infiere)? ¿Qué limitaciones tiene?', 'texto', null),
  (1, 'E-02', 2, 'Analiza la fuente E-02: ¿quién la produjo y cuándo? ¿Qué información ofrece (distingue lo que dice de lo que se infiere)? ¿Qué limitaciones tiene?', 'texto', null),
  (1, 'E-03', 3, 'Analiza la fuente E-03: ¿quién la produjo y cuándo? ¿Qué información ofrece (distingue lo que dice de lo que se infiere)? ¿Qué limitaciones tiene?', 'texto', null),
  (2, null, 1, 'Ordena cronológicamente las tarjetas T-01, T-02 y T-03, del primer al último acontecimiento.', 'orden',
      '["T-01","T-02","T-03"]'),
  (2, null, 2, 'Ubica en el mapa el lugar donde ocurrió cada acontecimiento.', 'lugar',
      '[{"id":"sierra_central","etiqueta":"Sierra central (de Cerro de Pasco a Ayacucho)"},{"id":"valle_mantaro","etiqueta":"Valle del Mantaro, Junín (Pucará, Marcavalle, Concepción)"},{"id":"huamachuco","etiqueta":"Huamachuco, provincia de Sánchez Carrión, La Libertad"}]'),
  (2, null, 3, 'Explica al menos una relación entre dos acontecimientos (causa, consecuencia, simultaneidad o cambio).', 'texto', null),
  (3, 'A-01', 1, 'Analiza la tarjeta A-01: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.', 'texto', null),
  (3, 'A-02', 2, 'Analiza la tarjeta A-02: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.', 'texto', null),
  (3, 'A-03', 3, 'Analiza la tarjeta A-03: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.', 'texto', null),
  (4, null, 1, '¿Qué factores y actores hicieron posible la resistencia de La Breña entre 1881 y 1883, y hasta qué punto la derrota de Huamachuco determinó su desenlace? Redacta tu expediente: tesis, dos evidencias (con su código), la relación causal y la participación de comunidades o guerrillas.', 'texto', null)
) as v(mision, fuente, orden, enunciado, tipo, opciones)
join misiones m on m.numero = v.mision
left join fuentes f on f.codigo = v.fuente;

-- ---------------------------------------------------------------------
-- 4. CRITERIOS (la rúbrica del proyecto: 9 + 7 + 6 + 5 = 27 criterios, 150 puntos)
-- ---------------------------------------------------------------------

-- Misión 1: por cada documento, procedencia 4 + información 3 + limitaciones 3 (= 30)
insert into criterios (reto_id, orden, descripcion, puntos_max, califica, clave)
select r.id, c.orden, c.descripcion, c.puntos, 'docente', null
from retos r
join misiones m on m.id = r.mision_id
cross join (values
  (1, 'Procedencia: quién produjo la fuente y cuándo', 4),
  (2, 'Información que ofrece, distinguiendo lo explícito de lo inferido', 3),
  (3, 'Limitaciones de la fuente (punto de vista, propósito, información ausente)', 3)
) as c(orden, descripcion, puntos)
where m.numero = 1;

-- Misión 2: orden (3 x 5, automático) + lugar en el mapa (3 x 3, automático) + relación (6, docente) (= 30)
insert into criterios (reto_id, orden, descripcion, puntos_max, califica, clave)
select r.id, v.orden, v.descripcion, v.puntos, v.califica, v.clave::jsonb
from (values
  (1, 1, 'Posición correcta de T-01 (1.º)',  5, 'auto',    '{"fuente":"T-01","posicion":1}'),
  (1, 2, 'Posición correcta de T-02 (2.º)',  5, 'auto',    '{"fuente":"T-02","posicion":2}'),
  (1, 3, 'Posición correcta de T-03 (3.º)',  5, 'auto',    '{"fuente":"T-03","posicion":3}'),
  (2, 1, 'Lugar correcto de T-01 en el mapa', 3, 'auto',   '{"fuente":"T-01","lugar":"sierra_central"}'),
  (2, 2, 'Lugar correcto de T-02 en el mapa', 3, 'auto',   '{"fuente":"T-02","lugar":"valle_mantaro"}'),
  (2, 3, 'Lugar correcto de T-03 en el mapa', 3, 'auto',   '{"fuente":"T-03","lugar":"huamachuco"}'),
  (3, 1, 'Explica una relación entre acontecimientos (causa, consecuencia, simultaneidad o cambio)', 6, 'docente', null)
) as v(reto_orden, orden, descripcion, puntos, califica, clave)
join misiones m on m.numero = 2
join retos r on r.mision_id = m.id and r.orden = v.reto_orden;

-- Misión 3: por cada tarjeta, papel 5 + sustento 5 (= 30)
insert into criterios (reto_id, orden, descripcion, puntos_max, califica, clave)
select r.id, c.orden, c.descripcion, c.puntos, 'docente', null
from retos r
join misiones m on m.id = r.mision_id
cross join (values
  (1, 'Explica el papel o la forma de participación del actor', 5),
  (2, 'Sustenta su explicación con la información de la tarjeta', 5)
) as c(orden, descripcion, puntos)
where m.numero = 3;

-- Misión 4: tesis 15 + dos evidencias 10 c/u + relación causal 15 + comunidades o guerrillas 10 (= 60)
insert into criterios (reto_id, orden, descripcion, puntos_max, califica, clave)
select r.id, c.orden, c.descripcion, c.puntos, 'docente', null
from retos r
join misiones m on m.id = r.mision_id
cross join (values
  (1, 'Tesis clara', 15),
  (2, 'Primera evidencia pertinente', 10),
  (3, 'Segunda evidencia pertinente', 10),
  (4, 'Relación causal o consecuencia explicada', 15),
  (5, 'Incorpora la participación de comunidades o guerrillas', 10)
) as c(orden, descripcion, puntos)
where m.numero = 4;

-- ---------------------------------------------------------------------
-- 5. COMPROBACIÓN: la suma de criterios de cada misión debe igualar su puntaje máximo
-- ---------------------------------------------------------------------
do $$
declare
  malas int;
begin
  select count(*) into malas
    from misiones m
   where m.puntaje_max <> (select coalesce(sum(c.puntos_max), 0)
                             from retos r join criterios c on c.reto_id = r.id
                            where r.mision_id = m.id);
  if malas > 0 then
    raise exception 'La suma de criterios no coincide con el puntaje máximo en % misión(es)', malas;
  end if;
end $$;

-- Resultado esperado: 4 filas (30, 30, 30, 60) y 27 criterios en total.
select m.numero,
       m.puntaje_max,
       coalesce(sum(c.puntos_max), 0) as suma_criterios,
       count(c.id)                    as criterios
  from misiones m
  left join retos r on r.mision_id = m.id
  left join criterios c on c.reto_id = r.id
 group by m.numero, m.puntaje_max
 order by m.numero;

-- ---------------------------------------------------------------------
-- NOTA: cuando tengas los fragmentos verificados, actualiza cada fuente así
-- (o edítalas en Supabase > Table Editor > fuentes):
--   update fuentes
--      set autor = '...', fecha = '...', lugar = '...', contenido = '...',
--          referencia = '...', licencia = '...', imagen_url = null, es_ficticia = false
--    where codigo = 'E-01';
-- ---------------------------------------------------------------------
-- =====================================================================
-- CRÓNICAS DE RESISTENCIA · brigadas de prueba (SON DATOS DE PRUEBA, solo para desarrollo)
-- Ejecutar después de seed.sql. Antes de usar la app en clase, bórralas con:
--   delete from brigadas where codigo like 'PRUEBA-%'; 
-- =====================================================================
insert into brigadas (nombre, codigo) values
  ('Archivistas',         'PRUEBA-1'),
  ('Cronistas',           'PRUEBA-2'),
  ('Intérpretes',         'PRUEBA-3'),
  ('Reconstruccionistas', 'PRUEBA-4');
-- =====================================================================
-- ACTUALIZACION QUE SE HIZO
-- =====================================================================
  update criterios
   set descripcion = regexp_replace(descripcion, ' \(\d\.[^)]\)$', '')
 where califica = 'auto'
   and descripcion ~ ' \(\d\.[^)]\)$';
