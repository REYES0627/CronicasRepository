"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "listado-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.listadoLogica;

let fallos = 0;
let total = 0;

function informar(nombre, correcto, detalle) {
  total += 1;
  if (correcto) {
    console.log(`[${nombre}] OK — ${detalle}`);
  } else {
    fallos += 1;
    console.log(`[${nombre}] FALLO — ${detalle}`);
  }
}

function igual(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

if (!logica) {
  console.log(
    "[carga] FALLO — no se expuso Cronicas.listadoLogica"
  );
  process.exit(1);
}

informar(
  "carga",
  typeof logica.construirConsultaRespuestas === "function" &&
    typeof logica.textoRango === "function",
  "Cronicas.listadoLogica disponible en el sandbox"
);

const uuid = "123e4567-e89b-12d3-a456-426614174000";
const base = "/api/docente/respuestas";

informar(
  "consulta:por_defecto",
  logica.construirConsultaRespuestas({}) ===
    base + "?limite=20",
  logica.construirConsultaRespuestas({})
);

const completa = logica.construirConsultaRespuestas({
  mision: "2",
  brigadaId: uuid,
  estado: "por_corregir",
  soloUltimas: false,
  limite: 20,
  desplazamiento: 40
});
const esperadaCompleta =
  base +
  "?mision=2&brigada_id=" +
  uuid +
  "&estado=por_corregir&solo_ultimas=false&limite=20" +
  "&desplazamiento=40";
informar(
  "consulta:completa",
  completa === esperadaCompleta,
  completa
);

const ignorados = [
  logica.construirConsultaRespuestas({ mision: 0 }),
  logica.construirConsultaRespuestas({ mision: 5 }),
  logica.construirConsultaRespuestas({ mision: "abc" }),
  logica.construirConsultaRespuestas({ estado: "revisar" }),
  logica.construirConsultaRespuestas({ brigadaId: "" }),
  logica.construirConsultaRespuestas({ brigadaId: null }),
  logica.construirConsultaRespuestas({ brigadaId: "todas" }),
  logica.construirConsultaRespuestas({ soloUltimas: true }),
  logica.construirConsultaRespuestas({ soloUltimas: undefined }),
  logica.construirConsultaRespuestas({ limite: 0 }),
  logica.construirConsultaRespuestas({ limite: 101 }),
  logica.construirConsultaRespuestas({ desplazamiento: 0 }),
  logica.construirConsultaRespuestas({ desplazamiento: -5 })
];
informar(
  "consulta:ignorados",
  ignorados.every((valor) => valor === base + "?limite=20"),
  `valores=${JSON.stringify(ignorados)}`
);

informar(
  "textoRango",
  logica.textoRango(0, 20, 0) ===
    "No hay respuestas con estos filtros." &&
    logica.textoRango(57, 20, 0) ===
      "Mostrando 1 a 20 de 57" &&
    logica.textoRango(57, 20, 40) ===
      "Mostrando 41 a 57 de 57" &&
    logica.textoRango("x", 20, 0) ===
      "No hay respuestas con estos filtros.",
  `${logica.textoRango(57, 20, 0)} / ` +
    `${logica.textoRango(57, 20, 40)}`
);

informar(
  "hayAnterior",
  logica.hayAnterior(0) === false &&
    logica.hayAnterior(20) === true,
  `0=${logica.hayAnterior(0)}, 20=${logica.hayAnterior(20)}`
);

informar(
  "haySiguiente",
  logica.haySiguiente(57, 20, 40) === false &&
    logica.haySiguiente(57, 20, 0) === true &&
    logica.haySiguiente(20, 20, 0) === false,
  `(57,20,40)=${logica.haySiguiente(57, 20, 40)},` +
    ` (57,20,0)=${logica.haySiguiente(57, 20, 0)},` +
    ` (20,20,0)=${logica.haySiguiente(20, 20, 0)}`
);

informar(
  "desplazamientos",
  logica.desplazamientoAnterior(20, 20) === 0 &&
    logica.desplazamientoAnterior(10, 20) === 0 &&
    logica.desplazamientoAnterior(40, 20) === 20 &&
    logica.desplazamientoSiguiente(0, 20) === 20 &&
    logica.desplazamientoSiguiente(20, 20) === 40,
  `anterior=${logica.desplazamientoAnterior(40, 20)},` +
    ` siguiente=${logica.desplazamientoSiguiente(20, 20)}`
);

informar(
  "textoPuntos",
  logica.textoPuntos(null, 10) === "Sin calificar" &&
    logica.textoPuntos(undefined, 10) === "Sin calificar" &&
    logica.textoPuntos(7, 10) === "7 de 10 puntos" &&
    logica.textoPuntos(0, 10) === "0 de 10 puntos",
  `${logica.textoPuntos(null, 10)} / ` +
    `${logica.textoPuntos(7, 10)} / ` +
    `${logica.textoPuntos(0, 10)}`
);

informar(
  "etiquetaVersion",
  logica.etiquetaVersion({
    version: 3,
    es_ultima_version: true
  }) === "Versión 3" &&
    logica.etiquetaVersion({
      version: 1,
      es_ultima_version: false
    }) === "Versión 1 (anterior)",
  `${logica.etiquetaVersion({
    version: 3,
    es_ultima_version: true
  })} / ${logica.etiquetaVersion({
    version: 1,
    es_ultima_version: false
  })}`
);

informar(
  "etiquetaFiltroEstado",
  logica.etiquetaFiltroEstado("") === "Todos" &&
    logica.etiquetaFiltroEstado("pendiente") ===
      "Pendiente de calificar" &&
    logica.etiquetaFiltroEstado("calificada") ===
      "Calificada" &&
    logica.etiquetaFiltroEstado("por_corregir") ===
      "Por corregir" &&
    logica.etiquetaFiltroEstado("otro") === "Todos",
  `${logica.etiquetaFiltroEstado("")} / ` +
    `${logica.etiquetaFiltroEstado("pendiente")} / ` +
    `${logica.etiquetaFiltroEstado("calificada")} / ` +
    `${logica.etiquetaFiltroEstado("por_corregir")} / ` +
    `${logica.etiquetaFiltroEstado("otro")}`
);

informar(
  "ayudaYAcciones",
  logica.textoAyudaRespuestas() ===
    "Aquí puedes llegar a cualquier respuesta, incluidas las corregidas automáticamente o ya calificadas, para reabrirlas o recalificarlas. Elige una para abrirla." &&
    logica.accionActivaBrigada(true) === "Desactivar brigada" &&
    logica.accionActivaBrigada(false) ===
      "Reactivar brigada" &&
    logica.nuevaActivaBrigada(true) === false &&
    logica.nuevaActivaBrigada(false) === true,
  `${logica.accionActivaBrigada(true)} / ` +
    `${logica.accionActivaBrigada(false)} / ` +
    `nueva=${logica.nuevaActivaBrigada(true)},` +
    `${logica.nuevaActivaBrigada(false)}`
);

informar(
  "confirmaciones",
  logica.textoConfirmacionDesactivar().endsWith("?") &&
    logica.textoConfirmacionDesactivar().includes(
      "¿Desactivar la brigada?"
    ) &&
    logica.textoConfirmacionBorrar().endsWith("?") &&
    logica.textoConfirmacionBorrar().includes(
      "¿Borrar la brigada?"
    ),
  `${logica.textoConfirmacionDesactivar()} / ` +
    `${logica.textoConfirmacionBorrar()}`
);

informar(
  "resultados",
  logica.textoResultadoActiva(false, "Brigada Uno") ===
    "Brigada desactivada: Brigada Uno." &&
    logica.textoResultadoActiva(true, "Brigada Uno") ===
      "Brigada reactivada: Brigada Uno." &&
    logica.textoResultadoBorrado("Brigada Uno") ===
      "Brigada borrada: Brigada Uno.",
  `${logica.textoResultadoActiva(false, "Brigada Uno")} / ` +
    `${logica.textoResultadoActiva(true, "Brigada Uno")} / ` +
    `${logica.textoResultadoBorrado("Brigada Uno")}`
);

informar(
  "firma",
  logica.firma({ a: 1, b: 2 }) ===
    logica.firma({ a: 1, b: 2 }) &&
    logica.firma({ a: 1, b: 2 }) !==
      logica.firma({ a: 1, b: 3 }),
  `igual=${logica.firma({ a: 1, b: 2 })}, ` +
    `distinta=${logica.firma({ a: 1, b: 3 })}`
);

const textos = [
  logica.textoRango(0, 20, 0),
  logica.textoRango(57, 20, 0),
  logica.textoPuntos(null, 10),
  logica.textoPuntos(7, 10),
  logica.etiquetaVersion({ version: 2, es_ultima_version: false }),
  logica.etiquetaFiltroEstado("pendiente"),
  logica.etiquetaFiltroEstado("calificada"),
  logica.etiquetaFiltroEstado("por_corregir"),
  logica.textoAyudaRespuestas(),
  logica.accionActivaBrigada(true),
  logica.accionActivaBrigada(false),
  logica.textoConfirmacionDesactivar(),
  logica.textoConfirmacionBorrar(),
  logica.textoResultadoActiva(true, "Brigada Uno"),
  logica.textoResultadoActiva(false, "Brigada Uno"),
  logica.textoResultadoBorrado("Brigada Uno")
];
const apariciones = textos.filter((texto) =>
  texto.toLowerCase().includes("perdiste")
).length;
informar(
  "sin_perdiste",
  apariciones === 0,
  `textos revisados=${textos.length}, apariciones=${apariciones}`
);

console.log("-".repeat(60));
console.log(
  `Resumen: ${total - fallos} de ${total} comprobaciones correctas.`
);
process.exit(fallos === 0 ? 0 : 1);
