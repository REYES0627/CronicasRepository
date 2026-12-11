# AGENTS.md — Crónicas de Resistencia

Aplicación web para aulas: brigadas de estudiantes resuelven 4 misiones sobre la Campaña de La Breña (1881-1883) y el docente las califica con una rúbrica. Este archivo manda en todas las sesiones.

## 1. Reglas absolutas (nunca romper)

1. PROHIBIDO hacer commits. No ejecutar git add, commit, push, stash, reset, checkout de archivos ni nada que cambie el historial o el índice. Solo git de lectura (status, diff, log, check-ignore). Los commits los hace únicamente el usuario.
2. Nunca imprimir, registrar ni copiar valores del .env (URL de Supabase, claves, clave del docente). Para confirmarlos, mostrar solo "definida" o su longitud.
3. No modificar .env, sql/, pyproject.toml ni uv.lock, ni instalar dependencias, salvo que el prompt lo pida de forma explícita.
4. Nunca ejecutar sql/schema.sql ni sql/seed.sql, ni ninguna DDL (create, alter, drop, revoke, grant), ni NOTIFY pgrst.
5. Escrituras en la base de datos: solo si el prompt las autoriza, solo sobre brigadas con codigo que empiece por PRUEBA- y limpiando lo creado al terminar. Por defecto todo acceso a Supabase es de solo lectura.
6. Hacer solo lo que pide el prompt. Si algo falla fuera del alcance, reportarlo; no arreglarlo por iniciativa propia. Si el prompt contradice este archivo, detenerse y preguntar.
7. Entregar siempre al final: archivos creados o modificados, salida completa de las verificaciones (sin secretos), desviaciones y problemas encontrados.

## 2. Entorno y convenciones

- Python 3.13, gestionado con uv. Ejecutar siempre con uv run (por ejemplo uv run fastapi dev app/main.py).
- El usuario trabaja en Windows con PowerShell: no usar comandos exclusivos de bash en instrucciones ni scripts.
- Archivos: UTF-8 sin BOM, saltos de línea LF. Excepción de lectura: el .env actual tiene BOM, por eso se carga con encoding="utf-8-sig".
- Idioma: comentarios, mensajes de error y textos al usuario en español. Identificadores (variables, funciones, rutas, campos JSON) en español sin tildes ni ñ.
- Frontend: HTML, CSS y JavaScript puros, sin frameworks ni bibliotecas externas ni build.
- Si el prompt incluye una verificación, ejecutarla y reportar el resultado real, incluso si falla.

## 3. Arquitectura

- Un solo proyecto: FastAPI sirve la API (/api/...) y las páginas de static/. Es el ÚNICO que habla con Supabase, con la clave de servicio. El navegador nunca recibe esa clave.
- app/main.py: crea la app, incluye los 5 routers y monta StaticFiles en "/" AL FINAL (si no, tapa las rutas /api).
- app/config.py (Settings con lru_cache), app/database.py (get_db), app/seguridad.py (dependencias), app/schemas.py (Pydantic), app/routers/{brigadas,misiones,respuestas,docente,ranking}.py (sin prefix; la ruta completa va en cada endpoint; ranking.py atiende también GET /api/final), app/services/puntaje.py (validar_contenido, autocorregir y es_autocorregible, funciones puras), app/services/misiones.py (mezclar_estable y calcular_estado_mision, funciones puras), app/services/calificacion.py (validar_calificacion, función pura), app/services/final.py (textos_nivel, mision_a_reforzar, MENSAJE_CIERRE y NOTA_NIVEL; funciones puras), app/services/listado.py (ultimas_versiones, marcar_y_filtrar, ordenar_listado, paginar; funciones puras), scripts/ (verificaciones), static/ (páginas, css, js, img).
- Frontend ya construido: static/index.html, misiones.html, mision.html, ranking.html, final.html, static/docente/login.html, brigadas.html, misiones.html, pendientes.html, calificar.html, ajustes.html, resultados.html, cierre.html, respuestas.html, css/base.css, css/archivo.css, css/mision.css, css/pantallas.css, css/docente.css, css/calificar.css, css/gestion.css, css/listado.css, css/misiones.css, css/portada.css, js/api.js (Cronicas.api), js/sesion.js (Cronicas.sesion), js/ingreso.js, js/portada.js, js/misiones.js, js/mision.js, js/mision-logica.js (Cronicas.logica: validaciones y utilidades puras), js/ranking.js, js/final.js, js/pantallas-logica.js (Cronicas.pantallas: textos y utilidades puras de ranking y pantalla final), js/docente.js (Cronicas.docente: clave en sessionStorage, requerir, llamar con manejo de 401, navegación), js/docente-logica.js (Cronicas.docenteLogica: validaciones y textos puros), js/docente-login.js, js/docente-brigadas.js, js/docente-misiones.js, js/calificacion-logica.js (Cronicas.calificacionLogica: validación de la calificación, formatos y textos puros), js/docente-pendientes.js, js/docente-calificar.js, js/gestion-logica.js (Cronicas.gestionLogica: validación de ajustes, cupos de bonos y textos de cierre, puros), js/docente-ajustes.js, js/docente-resultados.js, js/docente-cierre.js, js/listado-logica.js (Cronicas.listadoLogica: consulta del listado, paginación y textos de gestión de brigadas, puros), js/docente-respuestas.js, img/sombra.svg, img/sello-404.svg, img/sello-restaurado.svg. scripts/probar_frontend.py revisa el frontend sin navegador y ejecuta scripts/probar_logica_mision.js, scripts/probar_logica_pantallas.js, scripts/probar_logica_docente.js, scripts/probar_logica_calificacion.js, scripts/probar_logica_gestion.js y scripts/probar_logica_listado.js con node. Con esto el frontend de las 4 pantallas de brigada y las 8 páginas del docente está completo; docente-brigadas.js incluye desactivar, reactivar y borrar brigadas, y la navegación del panel tiene 7 secciones.
- Archivos de las mejoras visuales: css/misiones.css, css/portada.css, css/audio.css, css/efectos.css, js/portada.js, js/audio.js (Cronicas.audio), js/efectos.js (Cronicas.efectos), js/voz-sombra.js (Cronicas.vozSombra), static/sonidos/ (LEEME.txt y MP3 opcionales) y scripts/probar_ranking_vista.js. Los HTML enlazan los CSS y JS de static/ con el parámetro `?v=m1`; si se cambia un CSS o JS ya publicado hay que subir la versión (por ejemplo `?v=m2`) en TODAS las páginas que lo carguen, incluidas las del docente cuando compartan base.css, mision.css, pantallas.css o sesion.js. Claves de almacenamiento: localStorage "cronicas_sonido_activo", "cronicas_sonido_volumen" y "cronicas_sellos_vistos"; sessionStorage "cronicas_musica_posicion". scripts/probar_ranking_vista.js prueba las dos vistas del ranking con node y scripts/probar_frontend.py la ejecuta.
- sql/fuentes_verificadas.sql (carga las 12 fuentes reales; se ejecuta a mano en el SQL Editor de Supabase) y scripts/verificar_fuentes.py (modo --archivo sin base; modo normal de solo lectura).
- sql/mision3_opcion_b.sql (cambia la Misión 3 a A-01, A-04 y A-06; se ejecuta a mano en el SQL Editor), scripts/simular_clase.py (simulación de clase con cuatro brigadas y carga ligera; escribe solo sobre brigadas PRUEBA-TMP-S* y limpia todo) y el flag --opcion-b de scripts/verificar_fuentes.py.
- DESPLIEGUE.md (pasos para publicar en Render y lista de la víspera), scripts/probar_despliegue.py (solo lectura contra la URL pública; flag --sin-docs) y scripts/probar_endurecimiento.py (docs, cabeceras y límite de intentos por subprocesos).
- Variables opcionales: DOCS_ACTIVAS (por defecto true; en Render DOCS_ACTIVAS=false apaga /docs, /redoc y /openapi.json) y LIMITE_INTENTOS_DOCENTE (por defecto 10; intentos fallidos con la clave del docente por IP en una ventana de 5 minutos).
- Cabeceras de seguridad en todas las respuestas: X-Content-Type-Options: nosniff, X-Frame-Options: DENY y Referrer-Policy: no-referrer. Content-Security-Policy solo cuando DOCS_ACTIVAS es false (la página /docs usa un CDN). En /api se agrega Cache-Control: no-store. El límite de intentos aplica solo a la clave del docente (429) y nunca a los códigos de brigada.
- Autenticación sin cuentas: la brigada envía su código en la cabecera X-Codigo-Brigada (se normaliza strip().upper()); el docente envía su clave en X-Clave-Docente (comparar con secrets.compare_digest). Dependencias: obtener_brigada y requerir_docente.
- Errores: HTTPException con mensajes en español, sin exponer valores de claves.

## 4. Base de datos (ya creada y poblada en Supabase)

Tablas con RLS sin políticas (solo la clave de servicio accede): juego (una fila, id=1, estado en_curso|cerrado), misiones, brigadas, integrantes, fuentes, retos, criterios, respuestas, calificaciones, ajustes.

- misiones: numero 1-4, puntaje_max 30/30/30/60, activa (inician en false), mensaje_sombra.
- brigadas: id uuid, nombre, codigo único en MAYÚSCULAS (mínimo 4 caracteres), activa. Las de prueba tienen codigo PRUEBA-1 a PRUEBA-4.
- integrantes: brigada_id, nombre, rol (coordinador, analista, cronista, relator, verificador).
- fuentes: codigo único (E-01..E-03, T-01..T-03, A-01..A-06), tipo, titulo, autor, fecha (texto), lugar, contenido, imagen_url, referencia, licencia, es_ficticia (true = dato de prueba). Las fuentes reales se cargan ejecutando sql/fuentes_verificadas.sql después de schema.sql y seed.sql; tras eso es_ficticia = false en las 12. Ningún script debe exigir es_ficticia = true. La imagen del mapa E-03 es static/img/mapa-sierra-central.png (si existe, fuentes.imagen_url = 'img/mapa-sierra-central.png'). La Misión 3 evalúa la Opción B (A-01, A-04, A-06) una vez ejecutado sql/mision3_opcion_b.sql; antes de ejecutarlo, la base tiene la Opción A (A-01, A-02, A-03) del seed. A-01 a A-06 están siempre disponibles como consulta. Los scripts descubren los retos desde la API y no deben fijar códigos A-xx.
- retos: mision_id, fuente_id, orden, enunciado, tipo_respuesta (texto|orden|lugar), opciones jsonb. 10 retos.
- criterios: reto_id, orden, descripcion, puntos_max, califica (docente|auto), clave jsonb. 27 criterios que suman 150. LA COLUMNA clave NUNCA SE ENVÍA A UNA BRIGADA.
- respuestas: brigada_id, reto_id, version, contenido jsonb, estado (pendiente|calificada|por_corregir), creada_en.
- calificaciones: respuesta_id, criterio_id, puntos, retroalimentacion. Única por (respuesta, criterio).
- ajustes: brigada_id, tipo (desafio|archivo|otro, sin tilde), puntos distinto de 0, motivo obligatorio.

Lo que la base ya garantiza (NO reimplementar en Python):

- Un trigger asigna la versión de cada respuesta: al insertar NO enviar version.
- Un trigger valida que el criterio pertenezca al reto de la respuesta y que los puntos no superen puntos_max.
- Un trigger valida los bonos: desafio = +5 (máximo 2 por brigada), archivo = +5 (máximo 1), otro = cualquier valor distinto de 0.
- Vistas (la API lee de ellas, nunca recalcula puntajes): v_respuestas_vigentes (última versión con calificaciones por brigada y reto), v_puntaje_mision (brigada_id, mision_id, numero, titulo, puntaje_max, puntos, porcentaje, sello con umbral 70 %), v_ranking (brigada_id, nombre, puntos_base, puntos_ajustes, puntos_mision4, total con tope 165, nivel solido|consolidacion|por_reforzar, posicion con desempate por Misión 4; solo brigadas activas), v_pendientes (bandeja del docente: respuesta_id, brigada, mision, reto_id, reto_orden, enunciado, version, creada_en).
- Funciones RPC: calificar_respuesta(p_respuesta uuid, p_items jsonb, p_estado text) con items [{criterio_id, puntos, retroalimentacion}] y estado calificada|por_corregir; cerrar_juego(p_cerrado boolean).
- Una versión reenviada pendiente no quita puntos: sigue contando la última versión ya calificada.

## 5. Reglas del juego

- Puntaje de brigada = suma de criterios de la última versión calificada de cada reto (150 base) + ajustes del docente (máximo 15), tope 165. La app solo suma; no hay fórmulas ocultas.
- Niveles: 135 o más = solido; 90 a 134 = consolidacion; menos de 90 = por_reforzar. Empate: gana quien tiene más puntos en la Misión 4.
- Autocorrección (solo Misión 2): retos de tipo orden y lugar, criterios con califica = auto, comparados con criterios.clave. Todo lo demás lo puntúa el docente.
- Si todos los criterios de un reto son auto, la respuesta nace calificada (pasa por calificar_respuesta); si no, nace pendiente y entra a la bandeja.
- No aceptar respuestas si la misión está inactiva o si el juego está cerrado.
- Reenvío: cada envío es una versión nueva; nunca se borran versiones anteriores. Solo se acepta una versión nueva si no hay envío previo o si la última versión está por_corregir; pendiente → 409 "Tu respuesta está en revisión"; calificada → 409 "Esta respuesta ya fue calificada". Las respuestas autocorregidas (orden y lugar de la Misión 2) son de un solo intento salvo que el docente las reabra con por_corregir.
- La retroalimentación automática solo dice Correcto o Incorrecto y nunca revela la clave.
- El docente solo puede calificar la última versión de un reto (409 si es una anterior). Calificar exige un item por cada criterio de docente; por_corregir exige al menos una retroalimentación. El docente puede reabrir una respuesta autocorregida con por_corregir e items vacío. Cerrar el juego no impide calificar.
- Los mensajes y pantallas nunca dicen "perdiste" (tono de ánimo).
- Desactivar una brigada es reversible (no puede entrar y sale del ranking; sus datos se conservan). Borrar una brigada solo se permite si no tiene respuestas ni ajustes (409 en otro caso).

## 6. Formatos del campo respuestas.contenido (fijos)

- tipo_respuesta = texto: {"texto": "..."}. En el reto de la Misión 4 se agrega {"evidencias": ["E-01", "T-02"]}; el backend verifica que cada código exista en fuentes.
- tipo_respuesta = orden: {"orden": ["T-02", "T-01", "T-03"]}; debe ser una permutación exacta de las opciones del reto.
- tipo_respuesta = lugar: {"lugares": {"T-01": "sierra_central", "T-02": "valle_mantaro", "T-03": "huamachuco"}}; los valores deben ser ids de las opciones del reto.
- Claves de criterios auto: orden -> {"fuente": "T-01", "posicion": 1}; lugar -> {"fuente": "T-01", "lugar": "sierra_central"}.
- Misión 4: evidencias de 2 a 4 códigos distintos, todos existentes en fuentes.

## 7. API (23 operaciones)

Brigada (cabecera X-Codigo-Brigada): POST /api/ingreso; GET /api/misiones (devuelve {"juego_cerrado": bool, "misiones": [...]} con las 4 misiones y su estado: cerrada|abierta|enviada|calificada); GET /api/misiones/{id} (fuentes y retos con criterios SIN clave; responde 403 si la misión está inactiva; las opciones de los retos orden y lugar salen MEZCLADAS de forma estable por brigada y el orden correcto nunca sale del servidor; en la Misión 4 incluye evidencias_disponibles con fuentes de misiones activas distintas de la 4); POST /api/respuestas (cuerpo {reto_id, contenido}; 201; 403 si el juego está cerrado o la misión está inactiva; 404 si el reto no existe; 409 si el reenvío no está permitido; 422 si el contenido es inválido); GET /api/respuestas?mision={id} (todas las versiones de la brigada con es_vigente, puntos, puntos_max y calificaciones); GET /api/final (brigada; 403 mientras el juego esté en curso; devuelve nombre, total, nivel, titulo, mensaje, sombra_estado, sombra_texto, misiones con puntos y sello, mision_a_reforzar, mensaje_cierre y nota_nivel).

Pública: GET /api/ranking (público, cabecera X-Codigo-Brigada opcional para marcar es_mia; devuelve {juego_cerrado, brigadas:[{posicion, nombre, total, nivel, es_mia, avance:[{numero, porcentaje, sello}]}]} sin ids ni códigos).

Docente (cabecera X-Clave-Docente): GET /api/docente/misiones; GET y POST /api/docente/brigadas; PATCH /api/docente/misiones/{id}; GET /api/docente/pendientes; GET /api/docente/respuestas/{id}; PUT /api/docente/respuestas/{id}/calificacion; GET y POST /api/docente/ajustes; DELETE /api/docente/ajustes/{id}; POST /api/docente/cierre.

Docente (detalle): GET /api/docente/pendientes (filtros mision y brigada_id); GET /api/docente/respuestas/{id} (detalle con criterios sin clave, fuente, evidencias_detalle e historial de versiones); PUT /api/docente/respuestas/{id}/calificacion (cuerpo {estado, items:[{criterio_id, puntos, retroalimentacion}]}; 404, 409, 422); POST /api/docente/ajustes (cuerpo {brigada_id, tipo, puntos, motivo}; 201; 404 brigada; 409 por topes); GET /api/docente/ajustes (filtro brigada_id); DELETE /api/docente/ajustes/{id} (204; 404); POST /api/docente/cierre (cuerpo {cerrado: bool}; devuelve {estado, cerrado_en}).

Docente: POST /api/docente/brigadas/{id}/integrantes (agrega un integrante; máximo 10 por brigada). La API tiene 23 operaciones.

Docente (listado y brigadas): GET /api/docente/respuestas (filtros mision 1-4, brigada_id y estado; solo_ultimas por defecto true; limite 1-100 por defecto 50; desplazamiento; devuelve {total, limite, desplazamiento, respuestas:[{respuesta_id, brigada_id, brigada, mision, reto_id, reto_orden, enunciado, tipo_respuesta, version, estado, creada_en, es_ultima_version, puntos, puntos_max}]}; el estado se filtra después de determinar la última versión); PATCH /api/docente/brigadas/{id} (cuerpo {activa: bool}; 404); DELETE /api/docente/brigadas/{id} (204; 404; 409 si tiene respuestas o ajustes).

Docente (resultados): GET /api/docente/resultados (ranking completo con códigos, desglose de puntos, avance por misión y conteo por nivel). sombra_estado vale desaparece, se_debilita o sigue.

## 8. Frontend (resumen)

- Páginas: index, misiones, mision, ranking, final (brigada) y static/docente/* (login, brigadas, misiones, pendientes, calificar, respuestas, ajustes, resultados, cierre).
- La brigada guarda su código en el navegador y lo envía en cada consulta. Misiones y ranking consultan la API cada 5 s con fetch y se pausan si la pestaña no está visible.
- Misión 2: orden con botones subir/bajar (sin arrastrar y soltar); ubicación elegida de una lista junto al mapa. Misión 4: evidencias elegidas por código.
- Paleta: carbón #202124, marrón #76543B, pergamino #E8D9B5, rojo oscuro #8C3030, oro #B99A56. Títulos en serif, textos largos en sans serif clara.
- La Sombra: personaje abstracto (silueta SVG sin rostro), sin rasgos de personas, países o bandos reales.

### Convenciones técnicas del frontend (obligatorias)

- Scripts clásicos con `defer`, sin módulos ES.
- Objeto global `window.Cronicas` con `api` y `sesion`.
- Prohibido `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` y `eval`.
- Sin scripts en línea ni atributos `on*`.
- Todo texto del servidor se inserta con `textContent`.
- Sin recursos externos.
- Código de brigada en `localStorage` ("cronicas_codigo", "cronicas_nombre") y clave del docente en `sessionStorage` ("cronicas_clave_docente").
- El navegador no calcula puntajes ni niveles.
- Rojo #8C3030 solo como fondo con texto pergamino o como texto sobre pergamino (nunca como texto sobre carbón).
- Sondeo con `Cronicas.api.iniciarSondeo` (5 s, se pausa con la pestaña oculta, repintar solo si cambian los datos).
- Cada prompt de frontend debe pasar `scripts/probar_frontend.py`.
- La lógica pura (validar, construir contenido, mover elementos, firmas) vive en `js/mision-logica.js` y se prueba con node; `mision.js` solo maneja el DOM.
- En la pantalla de misión, la zona de respuesta de un reto solo se reconstruye cuando cambia (versión, estado) de su última versión, para no borrar lo que la brigada escribe.
- Los borradores de texto se guardan en `localStorage` con clave `cronicas_borrador_{codigo}_{reto}_v{n}`.
- `imagen_url` solo se muestra si es una ruta local (`img/...`).
- El envío pide confirmación dentro de la página (sin `window.confirm`).
- El ranking es público y NO redirige a la pantalla final (misiones y mision sí lo hacen cuando `juego_cerrado` es true).
- `final.html` vuelve a `misiones.html` solo cuando `/api/final` responde 403 "El juego aún no ha terminado".
- Los textos de nivel, mensaje y sombra de la pantalla final vienen del servidor y se muestran tal cual.
- Los niveles usan oro, pergamino y marrón, nunca rojo.
- El sello dorado de archivo restaurado solo se muestra sobre fondo carbón.
- Los "reconocimientos" del PDF no están definidos y no se inventan.
- La clave del docente solo se guarda en `sessionStorage` ("cronicas_clave_docente") y nunca en `localStorage`, la URL, el DOM ni la consola.
- Las páginas del docente usan `Cronicas.docente.llamar`, que borra la clave y vuelve a `login.html?motivo=clave` ante un 401.
- La navegación del panel se construye con `Cronicas.docente.pintarNavegacion`.
- El panel del docente no usa sondeo, salvo `pendientes.html` (5 s, con `Cronicas.api.iniciarSondeo`); el resto se actualiza al cargar, con botón "Actualizar" y tras cada acción.
- Cerrar una misión pide confirmación dentro de la página.
- Las páginas del docente llevan `noindex`.
- El código de brigada recién creado se muestra una vez en grande y se puede copiar e imprimir.
- `calificar.html` no sondea y maneja el 409 de versión reemplazada ofreciendo volver a la bandeja.
- La suma que muestra `calificar.html` es solo una vista previa de lo escrito (el puntaje oficial lo calcula el servidor).
- Guardar una calificación o pedir una corrección pide confirmación dentro de la página.
- La pantalla de calificar muestra "Dato de prueba" cuando la fuente tiene `es_ficticia`.
- Los enlaces de la bandeja llevan el id de la respuesta en la URL (`calificar.html?id=...`), nunca la clave ni el código de la brigada.
- `respuestas.html` lista cualquier respuesta (incluidas las autocorregidas y las ya calificadas) con filtros y paginación de 20, no sondea y enlaza a `calificar.html?id=...`.
- Desactivar y borrar una brigada piden confirmación dentro de la página; reactivar actúa directo.
- El 409 al borrar una brigada con datos se muestra tal cual (el navegador no decide si tiene datos).
- Los botones destructivos usan `.boton-peligro` (fondo rojo con texto pergamino).
- El orden de scripts de `brigadas.html` incluye `listado-logica.js` después de `docente-logica.js`.
- En ajustes, desafío y archivo fijan +5 (campo de solo lectura) y los topes los decide el servidor (el 409 se muestra tal cual).
- Eliminar un ajuste pide confirmación y libera el tope del bono.
- Resultados y cierre no sondean (botón "Actualizar").
- El cierre del juego pide confirmación dentro de la página y advierte cuántas respuestas siguen por calificar.
- Cerrar el juego no impide calificar ni aplicar ajustes.
- Las tres páginas del docente de esta etapa usan el mismo orden de hojas y scripts (base, archivo, mision, pantallas, docente, gestion / sesion, api, docente-logica, calificacion-logica, pantallas-logica, gestion-logica, docente, propio).
- Resultados usa body.pagina-resultados para su vista de impresión.
- Los "reconocimientos" del PDF siguen sin definirse y no se inventan.

## 9. Forma de trabajo

El usuario trabaja con un supervisor que redacta prompts por etapas. Cada prompt es pequeño y verificable. Antes de empezar, leer este archivo y los archivos que el prompt mencione. No avanzar a la siguiente etapa por cuenta propia.

## 10. Estado actual

- Prompt 1 (base: config, database, seguridad, main, routers vacíos, scripts/verificar_base.py): validado contra Supabase con 13/13 (la causa del 503 PGRST002 era la Data API desactivada en el panel de Supabase, ya activada).
- Prompt 2 (brigadas e ingreso): hecho.
- Prompt 3 (misiones): hecho.
- Prompt 4 (respuestas y autocorrección): hecho.
- Prompt 5 (docente): hecho.
- Prompt 6 (ranking, final y resultados) hecho: backend completo con 20 operaciones.
- Prompt 7 (base visual, ingreso y misiones) hecho.
- Prompt 8 (pantalla de misión) hecho.
- Prompt 9 (ranking y pantalla final) hecho.
- Prompt 10 (login, brigadas y misiones del docente) hecho.
- Prompt 11 (bandeja y calificar) hecho.
- Prompt 12 (ajustes, resultados y cierre) hecho: frontend completo.
- Prompt 13 (listado de respuestas y gestión de brigadas) hecho: backend con 23 operaciones.
- Prompt 14 (todas las respuestas y gestión de brigadas) hecho: frontend completo con 8 páginas del docente (login, brigadas, misiones, por calificar, calificar, respuestas, ajustes, resultados, cierre; la navegación tiene 7 secciones).
- Prompt 15 (fuentes verificadas) hecho: SQL ejecutado y verificado.
- Prompt 16 hecho: SQL de la Opción B generado y simulación de clase creada; PENDIENTE que el usuario ejecute sql/mision3_opcion_b.sql en Supabase y vuelva a correr scripts/verificar_fuentes.py y scripts/simular_clase.py.
- Prompt 17 hecho: código listo para desplegar. PENDIENTE (lo hace el usuario): comprobar secretos, hacer push, crear el servicio en Render siguiendo DESPLIEGUE.md y ejecutar scripts/probar_despliegue.py contra la URL pública.
- Pendientes: prueba real con brigadas reales o un ensayo con estudiantes; revisar la región de Render frente a la de Supabase si el p95 supera 2 s; borrar PRUEBA-1 a PRUEBA-4 al final; comprobar Supabase la víspera.

## 11. Mejoras visuales (rama mejoras-visuales)

- Colores de acento por misión (variables en css/base.css y clase `.mision-1` a `.mision-4` que define `--acento-mision`):
  - Misión 1: `--mision-1: #1D6972` (azul petróleo).
  - Misión 2: `--mision-2: #436927` (verde musgo).
  - Misión 3: `--mision-3: #7A3B78` (ciruela).
  - Misión 4: `--mision-4: #9A4310` (naranja quemado).
  - Cada acento se usa solo como fondo con texto pergamino o como borde, y todos superan 4.5:1 de contraste con `--pergamino`. El rojo `#8C3030` mantiene su regla.
- El recuadro de pista de una fuente usa fondo carbón `#202124`, texto oro `#B99A56`, borde izquierdo grueso oro y la etiqueta "PISTA".
- Carpeta `static/sonidos/` (todos opcionales; si falta un archivo, la app sigue funcionando): `musica-fondo.mp3`, `sombra-portada.mp3`, `sombra-mision-1.mp3`, `sombra-mision-2.mp3`, `sombra-mision-3.mp3`, `sombra-mision-4.mp3`, `efecto-enviar.mp3`, `efecto-correcto.mp3`, `efecto-sello.mp3`.
- Música de fondo opcional en index, misiones, mision, ranking y final (no en el panel del docente): `js/audio.js` (expone `Cronicas.audio`) y `css/audio.css`. El control de sonido (botón fijo abajo a la izquierda y deslizador de volumen) solo aparece si `static/sonidos/musica-fondo.mp3` carga; si falta, la app funciona igual y no se muestra nada.
- Claves de almacenamiento del audio: `localStorage` "cronicas_sonido_activo" ("1" o "0", activo por defecto), `localStorage` "cronicas_sonido_volumen" (0 a 1, 0.3 por defecto) y `sessionStorage` "cronicas_musica_posicion" (segundo actual, para retomar al cambiar de página).
- API pública `Cronicas.audio`: `reproducirEfecto(nombre)` reproduce una vez `sonidos/<nombre>.mp3` (solo nombres que cumplan `/^[a-z0-9-]+$/`), `bajarMusica(bajar)` baja la música al 25 % del volumen guardado sin cambiar lo guardado y `estaActivo()` devuelve si el sonido está activo.
- Sellos y efectos (misiones.html y mision.html): `css/efectos.css` y `js/efectos.js` (`Cronicas.efectos.revisarSellos`). Cuando una misión pasa a calificada con sello se muestra una sola vez una capa "Misión N restaurada" (3 s, se cierra con clic o Escape), con el sello animado y el sonido `efecto-sello` si existe `Cronicas.audio`. Los sellos ya mostrados se recuerdan en `localStorage` "cronicas_sellos_vistos" (lista de números de misión); si no hay clave se guarda el estado actual sin animar y solo se animan los cambios posteriores. La clave se borra al salir de la brigada y al ingresar con un código distinto.
- La franja superior de mision.html dice "DOCUMENTOS ALTERADOS" con un glitch leve, o "DOCUMENTOS RESTAURADOS" con el sello pequeño cuando la misión ya lo consiguió; usa el acento de la misión.
- La Sombra de la cabecera de misiones.html cambia de frase y de opacidad y tamaño según cuántas misiones traen sello (0 a 4): "Sigo aquí. El archivo es mío.", "Recuperaron algo… no se confíen.", "Mi alteración se agrieta.", "Casi no me queda sombra." y "El archivo vuelve a hablar… me desvanezco." (opacidad de 100 % a 30 %). El punto de enganche para el botón de voz es `#boton-voz-sombra-hueco`.
- Insignias de la pantalla final, una por misión y con SVG propio: Misión 1 "Lector de fuentes", Misión 2 "Guardián del tiempo", Misión 3 "Voz de la resistencia" y Misión 4 "Arquitecto de la historia". Las que tienen sello se ven con el acento de su misión; las demás, en tono apagado con "Por conseguir".
- Ranking con dos vistas: abre en "podio" (clase `modo-proyector` en el HTML, sin parpadeo de la tabla) con el podio de las 3 primeras posiciones en orden visual 2.º, 1.º, 3.º, el bloque "Menciones honrosas" solo para los puestos 4 y 5 y la línea "Tu brigada: puesto N · nombre" cuando la brigada propia queda fuera de ambos y su puesto es mayor que 5. "Ver tabla general" muestra la tabla completa con su avance y "(tu brigada)"; "Ver podio" vuelve al podio. La pantalla completa es un botón aparte que solo se intenta desde el podio, nunca al cargar, y se oculta si el navegador no la soporta. La vista es una variable del módulo y cada recarga empieza en "podio"; el sondeo no la cambia y los paneles y botones se controlan solo con `aplicarVista()` y el atributo `hidden`.
- Voz de La Sombra: `js/voz-sombra.js` expone `Cronicas.vozSombra.crearBoton({ texto, archivo })` (devuelve un botón que el llamador inserta) y `detener()`. Primero intenta el MP3 `sonidos/<archivo>.mp3` y, si no existe o falla, habla con `speechSynthesis` con una voz en español (preferencia es-PE, es-MX, es-US, es-419, es-ES y luego cualquier "es"; pitch 0.4, rate 0.85, volume 1). La Sombra nunca habla sola: solo al pulsar el botón. Archivos de voz: "sombra-portada", "sombra-mision-N" (N de 1 a 4) y "sombra-estado-0" a "sombra-estado-4"; si no hay MP3 ni voz en español, el botón no aparece.
- Enlaces con versión: todos los CSS y JS de static/ se cargan con `?v=m1`; al publicar un cambio en un CSS o JS ya publicado hay que subir el valor (por ejemplo `?v=m2`) en todas las páginas que lo carguen, incluidas las del docente para los archivos compartidos.
