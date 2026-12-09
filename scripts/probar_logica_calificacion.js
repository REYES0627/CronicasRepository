"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "calificacion-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.calificacionLogica;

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
    "[carga] FALLO — no se expuso Cronicas.calificacionLogica"
  );
  process.exit(1);
}

informar(
  "carga",
  typeof logica.validarCalificacion === "function" &&
    typeof logica.construirConsulta === "function",
  "Cronicas.calificacionLogica disponible en el sandbox"
);

const uuid = "123e4567-e89b-12d3-a456-426614174000";
informar(
  "esUuid",
  logica.esUuid(uuid) === true &&
    logica.esUuid(uuid.toUpperCase()) === true &&
    logica.esUuid("abc") === false &&
    logica.esUuid("") === false &&
    logica.esUuid(null) === false &&
    logica.esUuid(uuid + "0") === false,
  "válido, mayúsculas, inválidos y carácter de más"
);

informar(
  "resumir",
  logica.resumir("hola", 10) === "hola" &&
    logica.resumir("  hola \n  mundo  ", 50) ===
      "hola mundo" &&
    logica.resumir(123, 10) === "" &&
    (function () {
      const resultado = logica.resumir("a".repeat(200), 20);
      return (
        resultado.length === 20 &&
        resultado.endsWith("…")
      );
    })(),
  `corto=${logica.resumir("hola", 10)},` +
    ` colapsado=${JSON.stringify(
      logica.resumir("  hola \n  mundo  ", 50)
    )}, largo=${JSON.stringify(
      logica.resumir("a".repeat(200), 20)
    )}`
);

const fecha = new Date(2026, 11, 8, 14, 5).toISOString();
informar(
  "formatearFechaHora",
  logica.formatearFechaHora(fecha) === "08/12/2026 14:05" &&
    logica.formatearFechaHora("no-es-fecha") === "",
  `${logica.formatearFechaHora(fecha)} /` +
    ` inválida=${JSON.stringify(
      logica.formatearFechaHora("no-es-fecha")
    )}`
);

informar(
  "construirConsulta",
  logica.construirConsulta(null, null) ===
    "/api/docente/pendientes" &&
    logica.construirConsulta(2, null) ===
      "/api/docente/pendientes?mision=2" &&
    logica.construirConsulta(null, "abc-123") ===
      "/api/docente/pendientes?brigada_id=abc-123" &&
    logica.construirConsulta(2, "abc-123") ===
      "/api/docente/pendientes?mision=2&brigada_id=abc-123" &&
    logica.construirConsulta("", null) ===
      "/api/docente/pendientes" &&
    logica.construirConsulta("todas", "todas") ===
      "/api/docente/pendientes" &&
    logica.construirConsulta("2", "a b") ===
      "/api/docente/pendientes?mision=2&brigada_id=a%20b",
  `${logica.construirConsulta(2, "abc-123")} /` +
    ` ${logica.construirConsulta("todas", "todas")}`
);

informar(
  "etiquetaEnvio",
  logica.etiquetaEnvio(1) === "Primer envío" &&
    logica.etiquetaEnvio(3) === "Reenvío (versión 3)",
  `${logica.etiquetaEnvio(1)} / ${logica.etiquetaEnvio(3)}`
);

informar(
  "tituloPagina",
  logica.tituloPagina(0) ===
    "Por calificar · Panel del docente" &&
    logica.tituloPagina(5) ===
      "(5) Por calificar · Panel del docente",
  `${logica.tituloPagina(0)} / ${logica.tituloPagina(5)}`
);

informar(
  "anuncioPendientes",
  logica.anuncioPendientes(null, 3) === null &&
    logica.anuncioPendientes(3, 3) === null &&
    logica.anuncioPendientes(3, 2) === null &&
    logica.anuncioPendientes(2, 3) ===
      "Llegó 1 respuesta nueva por calificar" &&
    logica.anuncioPendientes(1, 4) ===
      "Llegaron 3 respuestas nuevas por calificar",
  `(null,3)=${logica.anuncioPendientes(null, 3)},` +
    ` (2,3)=${logica.anuncioPendientes(2, 3)},` +
    ` (1,4)=${logica.anuncioPendientes(1, 4)}`
);

const pendientes = [
  { respuesta_id: "a", brigada: "A" },
  { respuesta_id: "b", brigada: "B" }
];
informar(
  "siguientePendiente",
  logica.siguientePendiente(pendientes, "a").respuesta_id ===
    "b" &&
    logica.siguientePendiente(
      [{ respuesta_id: "a" }],
      "a"
    ) === null &&
    logica.siguientePendiente([], "a") === null,
  "primera distinta, sólo la actual y lista vacía"
);

informar(
  "etiquetaEstadoRespuesta",
  logica.etiquetaEstadoRespuesta("pendiente") ===
    "Pendiente de calificar" &&
    logica.etiquetaEstadoRespuesta("calificada") ===
      "Calificada" &&
    logica.etiquetaEstadoRespuesta("por_corregir") ===
      "Por corregir" &&
    logica.etiquetaEstadoRespuesta("otro") === "Sin estado",
  "tres estados y desconocido"
);

informar(
  "claseEstadoRespuesta",
  logica.claseEstadoRespuesta("pendiente") ===
    "insignia--enviada" &&
    logica.claseEstadoRespuesta("calificada") ===
      "insignia--calificada" &&
    logica.claseEstadoRespuesta("por_corregir") ===
      "insignia--corregir" &&
    logica.claseEstadoRespuesta("otro") ===
      "insignia--cerrada",
  "tres estados y desconocido"
);

const criteriosMixtos = [
  {
    id: "c3",
    orden: 3,
    descripcion: "Limitaciones",
    puntos_max: 3,
    califica: "docente"
  },
  {
    id: "a1",
    orden: 4,
    descripcion: "Auto",
    puntos_max: 5,
    califica: "auto"
  },
  {
    id: "c1",
    orden: 1,
    descripcion: "Procedencia",
    puntos_max: 4,
    califica: "docente"
  },
  {
    id: "c2",
    orden: 2,
    descripcion: "Información",
    puntos_max: 3,
    califica: "docente"
  }
];
const docentes = logica.criteriosDocente(criteriosMixtos);
const autos = logica.criteriosAuto(criteriosMixtos);
informar(
  "criterios",
  igual(
    docentes.map(function (c) {
      return c.id;
    }),
    ["c1", "c2", "c3"]
  ) &&
    igual(
      autos.map(function (c) {
        return c.id;
      }),
      ["a1"]
    ) &&
    logica.maximoDocente(criteriosMixtos) === 10 &&
    igual(
      criteriosMixtos.map(function (c) {
        return c.id;
      }),
      ["c3", "a1", "c1", "c2"]
    ),
  `docentes=${docentes.map((c) => c.id)},` +
    ` autos=${autos.map((c) => c.id)},` +
    ` maximo=${logica.maximoDocente(criteriosMixtos)}`
);

informar(
  "validarPuntos",
  logica.validarPuntos("", 4, "Procedencia").ok === false &&
    logica.validarPuntos("3.5", 4, "Procedencia").ok ===
      false &&
    logica.validarPuntos("-1", 4, "Procedencia").ok ===
      false &&
    logica.validarPuntos("abc", 4, "Procedencia").ok ===
      false &&
    logica.validarPuntos("5", 4, "Procedencia").ok ===
      false &&
    logica.validarPuntos("4", 4, "Procedencia").ok ===
      true &&
    logica.validarPuntos("4", 4, "Procedencia").valor ===
      4 &&
    logica.validarPuntos(" 3 ", 4, "Procedencia").valor ===
      3 &&
    logica.validarPuntos("0", 4, "Procedencia").valor ===
      0,
  "vacíos, decimales, negativos, letras, límite y recorte"
);

informar(
  "validarRetroalimentacion",
  logica.validarRetroalimentacion("  hola  ").valor ===
    "hola" &&
    logica.validarRetroalimentacion("a".repeat(1000)).ok ===
      true &&
    logica.validarRetroalimentacion("a".repeat(1001)).ok ===
      false,
  "recorte y límite de 1000"
);

const criterios = [
  {
    id: "c1",
    orden: 1,
    descripcion: "Procedencia",
    puntos_max: 4,
    califica: "docente"
  },
  {
    id: "c2",
    orden: 2,
    descripcion: "Información",
    puntos_max: 3,
    califica: "docente"
  },
  {
    id: "c3",
    orden: 3,
    descripcion: "Limitaciones",
    puntos_max: 3,
    califica: "docente"
  }
];
const entradasValidas = {
  c1: { puntos: "4", retroalimentacion: "  Bien  " },
  c2: { puntos: "3", retroalimentacion: "" },
  c3: { puntos: "3" }
};
const valida = logica.validarCalificacion(
  "calificada",
  criterios,
  entradasValidas
);
informar(
  "validarCalificacion:valida",
  valida.ok === true &&
    igual(
      valida.items.map(function (item) {
        return item.criterio_id;
      }),
      ["c1", "c2", "c3"]
    ) &&
    igual(
      valida.items.map(function (item) {
        return item.puntos;
      }),
      [4, 3, 3]
    ) &&
    valida.items[0].retroalimentacion === "Bien" &&
    !("retroalimentacion" in valida.items[1]) &&
    !("retroalimentacion" in valida.items[2]),
  JSON.stringify(valida)
);

const excedido = logica.validarCalificacion(
  "calificada",
  criterios,
  {
    c1: { puntos: "5" },
    c2: { puntos: "3" },
    c3: { puntos: "3" }
  }
);
const vacio = logica.validarCalificacion(
  "calificada",
  criterios,
  {
    c1: { puntos: "" },
    c2: { puntos: "3" },
    c3: { puntos: "3" }
  }
);
informar(
  "validarCalificacion:errores_puntos",
  excedido.ok === false &&
    excedido.criterio_id === "c1" &&
    excedido.mensaje ===
      'El puntaje de "Procedencia" no puede superar 4.' &&
    vacio.ok === false &&
    vacio.criterio_id === "c1",
  `excedido=${JSON.stringify(excedido)},` +
    ` vacio=${JSON.stringify(vacio)}`
);

const sinRetro = logica.validarCalificacion(
  "por_corregir",
  criterios,
  {
    c1: { puntos: "4" },
    c2: { puntos: "3" },
    c3: { puntos: "3" }
  }
);
const conRetro = logica.validarCalificacion(
  "por_corregir",
  criterios,
  {
    c1: { puntos: "4" },
    c2: { puntos: "3", retroalimentacion: "Corrige" },
    c3: { puntos: "3" }
  }
);
const estadoMalo = logica.validarCalificacion(
  "revisar",
  criterios,
  entradasValidas
);
informar(
  "validarCalificacion:correccion",
  sinRetro.ok === false &&
    sinRetro.mensaje ===
      "Para pedir una corrección escribe al menos una retroalimentación." &&
    sinRetro.criterio_id === "c1" &&
    conRetro.ok === true &&
    conRetro.items[1].retroalimentacion === "Corrige" &&
    estadoMalo.ok === false &&
    estadoMalo.mensaje ===
      "Elige si guardas la calificación o pides una corrección.",
  `sin_retro=${JSON.stringify(sinRetro)},` +
    ` con_retro=${JSON.stringify(conRetro)},` +
    ` estado=${JSON.stringify(estadoMalo)}`
);

const mixtos = criterios.concat([
  {
    id: "a1",
    orden: 4,
    descripcion: "Auto",
    puntos_max: 5,
    califica: "auto"
  }
]);
const conAuto = logica.validarCalificacion(
  "calificada",
  mixtos,
  entradasValidas
);
const soloAuto = logica.validarCalificacion(
  "por_corregir",
  [
    {
      id: "a1",
      orden: 1,
      descripcion: "Auto",
      puntos_max: 5,
      califica: "auto"
    }
  ],
  {}
);
informar(
  "validarCalificacion:auto",
  conAuto.ok === true &&
    conAuto.items.length === 3 &&
    conAuto.items.every(function (item) {
      return item.criterio_id !== "a1";
    }) &&
    soloAuto.ok === true &&
    igual(soloAuto.items, []),
  `con_auto=${JSON.stringify(conAuto)},` +
    ` solo_auto=${JSON.stringify(soloAuto)}`
);

const itemsOriginal = [
  {
    criterio_id: "c1",
    puntos: 3,
    retroalimentacion: "x"
  }
];
const cuerpo = logica.construirCalificacion(
  "calificada",
  itemsOriginal
);
cuerpo.items[0].puntos = 99;
informar(
  "construirCalificacion",
  cuerpo.estado === "calificada" &&
    itemsOriginal[0].puntos === 3 &&
    cuerpo.items !== itemsOriginal,
  JSON.stringify(cuerpo)
);

informar(
  "sumarPuntos",
  logica.sumarPuntos([{ puntos: 1 }, { puntos: 2 }]) === 3 &&
    logica.sumarPuntos([]) === 0 &&
    logica.sumarPuntos(null) === 0,
  "suma con elementos, vacía y null"
);

informar(
  "textoSuma",
  logica.textoSuma(5, 10) ===
    "Suma de lo que escribiste: 5 de 10 (vista previa; el puntaje oficial lo calcula el servidor)",
  logica.textoSuma(5, 10)
);

informar(
  "textoConfirmacion",
  logica.textoConfirmacion("calificada") ===
    "La brigada verá el puntaje en unos 5 segundos y no podrá reenviar esta respuesta, salvo que pidas una corrección. ¿Guardar la calificación?" &&
    logica.textoConfirmacion("por_corregir") ===
      "La brigada verá tu retroalimentación y podrá corregir y reenviar. ¿Pedir la corrección?" &&
    logica.textoConfirmacion("otro") === "",
  "dos estados y otro"
);

informar(
  "textoReabrir",
  logica.textoReabrir() ===
    "Esta respuesta se corrigió automáticamente. Si quieres que la brigada vuelva a intentarlo, puedes reabrirla.",
  logica.textoReabrir()
);

informar(
  "firma",
  logica.firma({ total: 1 }) === logica.firma({ total: 1 }) &&
    logica.firma({ total: 1 }) !== logica.firma({ total: 2 }),
  "igual para objetos iguales y distinta si cambia un valor"
);

const textos = [
  logica.etiquetaEnvio(1),
  logica.etiquetaEnvio(3),
  logica.tituloPagina(0),
  logica.tituloPagina(5),
  logica.anuncioPendientes(2, 3),
  logica.etiquetaEstadoRespuesta("pendiente"),
  logica.etiquetaEstadoRespuesta("calificada"),
  logica.etiquetaEstadoRespuesta("por_corregir"),
  logica.etiquetaEstadoRespuesta("otro"),
  logica.validarPuntos("", 4, "Procedencia").mensaje,
  logica.validarPuntos("abc", 4, "Procedencia").mensaje,
  logica.validarRetroalimentacion("a".repeat(1001)).mensaje,
  sinRetro.mensaje,
  estadoMalo.mensaje,
  logica.textoSuma(0, 10),
  logica.textoConfirmacion("calificada"),
  logica.textoConfirmacion("por_corregir"),
  logica.textoReabrir()
];
const sinPerdiste = textos.every(function (texto) {
  return String(texto).toLowerCase().indexOf("perdiste") === -1;
});
informar(
  "sin_perdiste",
  sinPerdiste,
  `textos revisados=${textos.length},` +
    ` apariciones=${sinPerdiste ? 0 : 1}`
);

console.log("-".repeat(60));
console.log(
  `Resumen: ${total - fallos} de ${total} comprobaciones correctas.`
);
process.exit(fallos === 0 ? 0 : 1);
