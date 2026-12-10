-- Carga de las 12 fuentes verificadas de Crónicas de Resistencia.
-- Se ejecuta DESPUÉS de sql/schema.sql y sql/seed.sql, a mano en el SQL Editor de Supabase.
-- Es idempotente: se puede ejecutar varias veces y deja es_ficticia = false en las 12 fuentes.
-- No modifica tipo, mision_id ni codigo.

begin;

update fuentes set
  titulo = $f$Memoria y balance de Andrés A. Cáceres sobre la resistencia en el Centro$f$,
  autor = $f$Andrés Avelino Cáceres (1883), citado por Aramis López Chang (2024) y Contreras y Cueto (2007)$f$,
  fecha = $f$1881–1883 (Memoria oficial presentada en 1883)$f$,
  lugar = $f$Departamentos del Centro / Sierra central del Perú$f$,
  contenido = $f$Tras la ocupación de Lima en enero de 1881, el mando chileno impuso cupos económicos y envió expediciones al interior, mientras el general Andrés A. Cáceres se internó en la sierra central para organizar la resistencia mediante tropas regulares y guerrillas. En su Memoria de 1883, Cáceres explica las medidas de urgencia que tomó para sostener al ejército (expropiación de tierras fiscales, óbolos patrióticos y vales provisionales) y sostiene que los abusos sufridos despertaron una decidida voluntad de defensa en los pueblos.

Pista crítica: se trata de un informe oficial del propio jefe militar de la campaña, escrito para justificar sus decisiones ante el gobierno.$f$,
  referencia = $f$Cáceres, A. (1883). Memoria que el Jefe Superior, Político y Militar de los departamentos del Centro presenta al Supremo Gobierno (cit. en López Chang, A., 2024, Cátedra Villarreal, 12(2), pp. 53, 57–58); Contreras, C., & Cueto, M. (2007). Historia del Perú contemporáneo (4.ª ed., p. 169). Lima: IEP.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'E-01';

update fuentes set
  titulo = $f$Recuerdos de Antonia Moreno de Cáceres sobre la vida en campaña$f$,
  autor = $f$Antonia Moreno de Cáceres (1976), citada por Aramis López Chang (2024)$f$,
  fecha = $f$Hechos de 1881–1883 (memorias publicadas en 1976)$f$,
  lugar = $f$Sierra central (Ñahuimpuquio, Yauli y valle del Mantaro)$f$,
  contenido = $f$Testimonio en primera persona escrito por la esposa del general Cáceres, quien lo acompañó durante la campaña. Relata el respeto exigido a la tropa hacia la población civil, la llegada de guerrilleros armados con lanzas y rejones (como en Yauli), la crudeza de las represalias en pueblos saqueados (como Ñahuimpuquio) y el papel activo de las mujeres indígenas, quienes seguían al ejército como enfermeras, cocineras y espías que fingían no entender español en los campamentos enemigos.

Pista crítica: es un recuerdo personal escrito años después por alguien directamente comprometida con el liderazgo de Cáceres.$f$,
  referencia = $f$Moreno de Cáceres, A. (1976). Recuerdos de la Campaña de la Breña (1881-1883). Lima: Milla Batres (cit. en López Chang, A., 2024, Cátedra Villarreal, 12(2), pp. 55, 58–59).$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'E-02';

update fuentes set
  titulo = $f$Escenario geográfico de la Campaña de La Breña$f$,
  autor = $f$Elaboración cartográfica académica para uso en aula$f$,
  fecha = $f$1881–1883$f$,
  lugar = $f$Sierra central del Perú (Junín, Pasco, Huancavelica, Ayacucho y zonas de Huánuco y Apurímac)$f$,
  contenido = $f$La campaña se desarrolló en un territorio de cordilleras escarpadas, quebradas profundas y caminos estrechos, con frío intenso de puna, lluvias torrenciales y radiación solar extrema. Esta geografía dificultó el avance y abastecimiento del ejército chileno, acostumbrado a terrenos abiertos, y permitió a las fuerzas peruanas y guerrilleras emplear emboscadas, vigilancia desde las alturas y ataques sorpresa. Al mismo tiempo, la naturaleza impuso enormes sacrificios a los peruanos, como la pérdida de 412 soldados durante una tormenta en la cuesta de Julcamarca.

Pista crítica: el mapa muestra el espacio físico y las rutas, pero no explica por sí solo las motivaciones políticas o sociales de los habitantes.$f$,
  referencia = $f$Material cartográfico de uso académico en aula basado en López Chang, A. (2024), Cátedra Villarreal, 12(2), pp. 53, 57–59, y fichas de contexto geográfico de la Campaña de La Breña.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  imagen_url = 'img/mapa-sierra-central.png',
  es_ficticia = false
where codigo = 'E-03';

update fuentes set
  titulo = $f$Ocupación de Lima e inicio de la resistencia en la sierra central (1881)$f$,
  autor = null,
  fecha = $f$1881 (ocupación de Lima en enero; incursiones en la sierra desde abril–mayo de 1881)$f$,
  lugar = $f$Sierra central (de Cerro de Pasco a Ayacucho)$f$,
  contenido = $f$Tras las derrotas de San Juan y Miraflores y la entrada del ejército chileno a Lima (17 de enero de 1881), el gobierno central quedó desarticulado y se impusieron cupos a los notables de la capital. El general Andrés A. Cáceres se internó en la sierra central para reorganizar tropas y formar partidas guerrilleras. Ante las primeras expediciones chilenas (como la de Ambrosio Letelier) y los saqueos en pueblos serranos, comunidades como San Juan de Jarpa manifestaron su disposición a defender el territorio.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 168–169; López Chang, A. (2024), pp. 53–56.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'T-01';

update fuentes set
  titulo = $f$Contraofensiva en el valle del Mantaro y Manifiesto de Montán (1882)$f$,
  autor = null,
  fecha = $f$1882 (combates del 9 de julio de 1882; Manifiesto de Montán el 31 de agosto de 1882)$f$,
  lugar = $f$Valle del Mantaro, Junín (Marcavalle, Pucará, Concepción) y Cajamarca$f$,
  contenido = $f$En 1882, mientras Lizardo Montero ejercía la presidencia de la resistencia, Cáceres lanzó una contraofensiva en el valle del Mantaro. El 9 de julio de 1882, tropas regulares y guerrilleros campesinos atacaron por sorpresa desde los cerros y derrotaron a las guarniciones chilenas en Marcavalle, Pucará y Concepción, obligándolas a replegarse hacia Zapallanga y abandonar armamento. Sin embargo, el 31 de agosto de 1882 el coronel Miguel Iglesias emitió en Cajamarca el Manifiesto de Montán, proponiendo firmar la paz aun con cesión territorial, lo que dividió al bando peruano.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 169, 171–173; López Chang, A. (2024), pp. 53–54, 59; Mendoza Meléndez, E. (1993), La Campaña de la Breña (3.ª ed.), y fichas sobre Marcavalle y Pucará.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'T-02';

update fuentes set
  titulo = $f$Batalla de Huamachuco y firma del Tratado de Ancón (1883)$f$,
  autor = null,
  fecha = $f$1883 (Huamachuco: 10 de julio de 1883; Tratado de Ancón: 20 de octubre de 1883)$f$,
  lugar = $f$Huamachuco, provincia de Sánchez Carrión, La Libertad / Ancón$f$,
  contenido = $f$Tras desplazarse hacia el norte, el ejército de Cáceres enfrentó a las fuerzas chilenas en la batalla de Huamachuco el 10 de julio de 1883, donde fue derrotado tras agotar sus municiones. Debilitada la resistencia militar, el gobierno de Miguel Iglesias suscribió el Tratado de Ancón el 20 de octubre de 1883, mediante el cual el Perú cedió Tarapacá a perpetuidad, dejó Tacna y Arica bajo administración chilena por diez años y asumió obligaciones económicas sobre el guano. Los últimos soldados chilenos dejaron el país en agosto de 1884.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 171–173; López Chang, A. (2024), p. 54.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'T-03';

update fuentes set
  titulo = $f$Comunidades campesinas de la sierra central$f$,
  autor = null,
  fecha = $f$1881–1883$f$,
  lugar = $f$Sierra central (Junín, Pasco, Huancavelica, Ayacucho)$f$,
  contenido = $f$Papel histórico: Abastecieron de víveres, ganado y recursos a la resistencia, vigilaron caminos y participaron activamente en la defensa de sus pueblos frente a los saqueos y cupos impuestos por las expediciones chilenas. Los historiadores debaten sus motivaciones: mientras algunos destacan un despertar patriótico frente al invasor, otros señalan la defensa de sus tierras, familias y ganado, sus vínculos mercantiles previos (minas de Pasco y fundos de Chanchamayo) y el rechazo a terratenientes colaboracionistas.

Límite de interpretación (no se puede afirmar): No se puede afirmar que todas las comunidades indígenas del Perú actuaran del mismo modo ni que compartieran una única motivación uniforme.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 171, 176, 183–184; López Chang, A. (2024), pp. 54–58; Roldán, J. (1986), Manrique, N. y Bonilla, H. (en fichas de debate historiográfico).$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-01';

update fuentes set
  titulo = $f$Guerrillas y soldados regulares de la resistencia$f$,
  autor = null,
  fecha = $f$1881–1883$f$,
  lugar = $f$Sierra central y sierra norte$f$,
  contenido = $f$Papel histórico: Combinaron un núcleo de soldados sobrevivientes del ejército regular y voluntarios urbanos con partidas de guerrilleros campesinos. Actuaron como espías, cortaron caminos y puentes, lanzaron piedras («galgas») desde las alturas y combatieron en acciones como Sierralumi, Marcavalle, Pucará, Concepción y Huamachuco. Vivieron bajo frío extremo, escasez de municiones, uniformes improvisados de tocuyo y severa disciplina militar.

Límite de interpretación (no se puede afirmar): No se puede afirmar que contaran con armamento moderno suficiente ni que todos se enlistaran voluntariamente, pues también existió reclutamiento forzado y deserción.$f$,
  referencia = $f$López Chang, A. (2024), pp. 53–59; Mendoza Meléndez, E. (1993) y fichas sobre Marcavalle y Pucará.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-02';

update fuentes set
  titulo = $f$Andrés Avelino Cáceres, jefe de la resistencia$f$,
  autor = null,
  fecha = $f$1881–1886$f$,
  lugar = $f$Sierra central, sierra norte y gobierno nacional$f$,
  contenido = $f$Papel histórico: Convaleciente de su herida en Miraflores, se internó en los Andes en 1881 como Jefe Político y Militar del Centro. Articuló tropas regulares con guerrillas comunales, se comunicó en quechua con los pobladores —quienes lo llamaban «taita»—, organizó el cobro de recursos de emergencia y rechazó firmar una paz con cesión territorial. Tras Ancón desconoció a Iglesias, venció en la guerra civil de 1885 y asumió la presidencia en 1886.

Límite de interpretación (no se puede afirmar): No se puede afirmar que su campaña lograra revertir la derrota internacional del Perú ni que resolviera el problema agrario indígena durante su gobierno posterior.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 169, 171–174, 184; López Chang, A. (2024), pp. 53–58.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-03';

update fuentes set
  titulo = $f$Antonia Moreno de Cáceres y las mujeres de la resistencia$f$,
  autor = null,
  fecha = $f$1881–1883$f$,
  lugar = $f$Sierra central (valle del Mantaro, Comas, Muquiyauyo)$f$,
  contenido = $f$Papel histórico: Antonia Moreno acompañó la campaña y documentó en sus memorias las condiciones de vida de las tropas y el apoyo comunal. Junto con ella, numerosas mujeres indígenas y locales desempeñaron roles decisivos: atendieron heridos como enfermeras, prepararon alimentos, obtuvieron información en campamentos enemigos y participaron en acciones de defensa y conducción guerrillera (como Candelaria Estrada en Comas o Leonor Ordóñez en Muquiyauyo).

Límite de interpretación (no se puede afirmar): No se puede afirmar que la participación femenina se limitara únicamente a tareas domésticas o de acompañamiento.$f$,
  referencia = $f$López Chang, A. (2024), pp. 55, 58–60 (citando a Moreno de Cáceres, 1976, y testimonios regionales).$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-04';

update fuentes set
  titulo = $f$Fuerzas chilenas de ocupación$f$,
  autor = null,
  fecha = $f$1881–1884$f$,
  lugar = $f$Lima, costa y expediciones a la sierra$f$,
  contenido = $f$Papel histórico: Ocuparon Lima desde enero de 1881, impusieron cupos económicos para financiar al ejército de ocupación, deportaron al presidente Francisco García Calderón por negarse a ceder Tarapacá y enviaron tres expediciones principales a la sierra (Letelier, Del Canto y Arriagada) para destruir la resistencia de Cáceres y forzar un tratado de paz. Sus incursiones y requisas provocaron una fuerte reacción defensiva en las comunidades serranas. Se retiraron en agosto de 1884.

Límite de interpretación (no se puede afirmar): No se puede afirmar que controlaran de manera permanente los pueblos y quebradas de la sierra interior durante la campaña.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 168–173; López Chang, A. (2024), pp. 53–59.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-05';

update fuentes set
  titulo = $f$Miguel Iglesias y los sectores partidarios de negociar la paz$f$,
  autor = null,
  fecha = $f$1882–1885$f$,
  lugar = $f$Cajamarca, Lima y negociación diplomática$f$,
  contenido = $f$Papel histórico: Hacendado cajamarquino que, tras combatir en Lima, consideró que prolongar una guerra perdida destruía al país. El 31 de agosto de 1882 lanzó el Manifiesto de Montán llamando a negociar la paz aun aceptando la cesión territorial. Contó con respaldo de sectores propietarios afectados por los cupos y fue reconocido por el mando chileno para firmar el Tratado de Ancón (octubre de 1883). Gobernó hasta diciembre de 1885, cuando fue derrotado por Cáceres.

Límite de interpretación (no se puede afirmar): No se puede afirmar que su postura contara con respaldo popular en la sierra central ni que evitara un conflicto interno posterior.$f$,
  referencia = $f$Contreras, C., & Cueto, M. (2007), pp. 171–174.$f$,
  licencia = $f$Uso educativo en aula / síntesis basada en fuente académica$f$,
  es_ficticia = false
where codigo = 'A-06';

do $$
declare
  ficticias integer;
  total integer;
begin
  select count(*) into ficticias from fuentes where es_ficticia = true;
  if ficticias > 0 then
    raise exception 'Quedaron % fuentes marcadas como ficticias; revisa la carga antes de confirmar.', ficticias;
  end if;

  select count(*) into total
  from fuentes
  where codigo in (
    'E-01', 'E-02', 'E-03',
    'T-01', 'T-02', 'T-03',
    'A-01', 'A-02', 'A-03', 'A-04', 'A-05', 'A-06'
  );
  if total <> 12 then
    raise exception 'Se esperaban 12 fuentes verificadas y se encontraron %; la transacción se cancela.', total;
  end if;
end
$$;

commit;

select codigo, es_ficticia, left(titulo, 60) as titulo
from fuentes
order by codigo;
