-- Pasa la Misión 3 de la Opción A (A-01, A-02, A-03) a la Opción B (A-01, A-04, A-06).
-- Se ejecuta DESPUÉS de sql/schema.sql, sql/seed.sql y sql/fuentes_verificadas.sql,
-- a mano en el SQL Editor de Supabase.
-- Es idempotente: se puede ejecutar varias veces.
-- No toca criterios ni respuestas.

begin;

update retos set
  fuente_id = (select id from fuentes where codigo = 'A-01'),
  enunciado = $f$Analiza la tarjeta A-01: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.$f$
where orden = 1
  and mision_id = (select id from misiones where numero = 3);

update retos set
  fuente_id = (select id from fuentes where codigo = 'A-04'),
  enunciado = $f$Analiza la tarjeta A-04: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.$f$
where orden = 2
  and mision_id = (select id from misiones where numero = 3);

update retos set
  fuente_id = (select id from fuentes where codigo = 'A-06'),
  enunciado = $f$Analiza la tarjeta A-06: explica el papel o la forma de participación del actor y sustenta tu explicación con la información de la tarjeta.$f$
where orden = 3
  and mision_id = (select id from misiones where numero = 3);

do $$
declare
  enlazados integer;
  con_codigo integer;
  criterios integer;
begin
  select count(*) into enlazados
  from retos r
  join fuentes f on f.id = r.fuente_id
  join misiones m on m.id = r.mision_id
  where m.numero = 3
    and (
      (r.orden = 1 and f.codigo = 'A-01')
      or (r.orden = 2 and f.codigo = 'A-04')
      or (r.orden = 3 and f.codigo = 'A-06')
    );
  if enlazados <> 3 then
    raise exception 'Los tres retos de la Misión 3 no quedaron enlazados a A-01, A-04 y A-06 en el orden esperado.';
  end if;

  select count(*) into con_codigo
  from retos r
  join fuentes f on f.id = r.fuente_id
  join misiones m on m.id = r.mision_id
  where m.numero = 3
    and position(f.codigo in r.enunciado) > 0;
  if con_codigo <> 3 then
    raise exception 'El enunciado de algún reto de la Misión 3 no contiene el código de su fuente.';
  end if;

  select count(*) into criterios
  from criterios c
  join retos r on r.id = c.reto_id
  join misiones m on m.id = r.mision_id
  where m.numero = 3;
  if criterios <> 6 then
    raise exception 'Los retos de la Misión 3 no suman exactamente 6 criterios.';
  end if;
end
$$;

commit;

select r.orden, f.codigo, left(r.enunciado, 50) as enunciado
from retos r
join fuentes f on f.id = r.fuente_id
join misiones m on m.id = r.mision_id
where m.numero = 3
order by r.orden;
