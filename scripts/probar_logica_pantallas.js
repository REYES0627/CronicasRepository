"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "pantallas-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.pantallas;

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
    "[carga] FALLO — no se expuso Cronicas.pantallas"
  );
  process.exit(1);
}

informar(
  "carga",
  typeof logica.etiquetaNivel === "function" &&
    typeof logica.estadoSombra === "function",
  "Cronicas.pantallas disponible en el sandbox"
);

informar(
  "etiquetaNivel",
  logica.etiquetaNivel("solido") === "Expediente sólido" &&
    logica.etiquetaNivel("consolidacion") === "En consolidación" &&
    logica.etiquetaNivel("por_reforzar") === "Por reforzar" &&
    logica.etiquetaNivel("otro") === "Sin nivel",
  `solido=${logica.etiquetaNivel("solido")},` +
    ` consolidacion=${logica.etiquetaNivel("consolidacion")},` +
    ` por_reforzar=${logica.etiquetaNivel("por_reforzar")},` +
    ` otro=${logica.etiquetaNivel("otro")}`
);

informar(
  "claseNivel",
  logica.claseNivel("solido") === "insignia--solido" &&
    logica.claseNivel("consolidacion") ===
      "insignia--consolidacion" &&
    logica.claseNivel("por_reforzar") ===
      "insignia--reforzar" &&
    logica.claseNivel("otro") === "insignia--sinnivel",
  `solido=${logica.claseNivel("solido")},` +
    ` consolidacion=${logica.claseNivel("consolidacion")},` +
    ` por_reforzar=${logica.claseNivel("por_reforzar")},` +
    ` otro=${logica.claseNivel("otro")}`
);

const desaparece = logica.estadoSombra("desaparece");
const seDebilita = logica.estadoSombra("se_debilita");
const sigue = logica.estadoSombra("sigue");
const desconocido = logica.estadoSombra("otro");
informar(
  "estadoSombra:desaparece",
  desaparece.sombra === false &&
    desaparece.selloDorado === true &&
    desaparece.clase === "sombra--ausente",
  JSON.stringify(desaparece)
);
informar(
  "estadoSombra:se_debilita",
  seDebilita.sombra === true &&
    seDebilita.selloDorado === false &&
    seDebilita.clase === "sombra--debil",
  JSON.stringify(seDebilita)
);
informar(
  "estadoSombra:sigue_y_desconocido",
  sigue.sombra === true &&
    sigue.selloDorado === false &&
    sigue.clase === "sombra--presente" &&
    desconocido.sombra === true &&
    desconocido.selloDorado === false &&
    desconocido.clase === "sombra--presente",
  `sigue=${JSON.stringify(sigue)},` +
    ` desconocido=${JSON.stringify(desconocido)}`
);

const original = [
  { numero: 3 },
  { numero: 1 },
  { numero: 2 }
];
const ordenada = logica.ordenarPorNumero(original);
informar(
  "ordenarPorNumero",
  igual(ordenada, [
    { numero: 1 },
    { numero: 2 },
    { numero: 3 }
  ]) &&
    igual(original, [
      { numero: 3 },
      { numero: 1 },
      { numero: 2 }
    ]) &&
    ordenada !== original,
  `ordenada=${JSON.stringify(ordenada)},` +
    ` original=${JSON.stringify(original)}`
);

informar(
  "textoAvance",
  logica.textoAvance({
    numero: 1,
    porcentaje: 50,
    sello: false
  }) === "M1 50 %" &&
    logica.textoAvance({
      numero: 4,
      porcentaje: 17,
      sello: true
    }) === "M4 17 % ✔",
  `${logica.textoAvance({
    numero: 1,
    porcentaje: 50,
    sello: false
  })} / ${logica.textoAvance({
    numero: 4,
    porcentaje: 17,
    sello: true
  })}`
);

informar(
  "textoMision",
  logica.textoMision({
    numero: 2,
    titulo: "Los acontecimientos"
  }) === "Misión 2: Los acontecimientos",
  logica.textoMision({
    numero: 2,
    titulo: "Los acontecimientos"
  })
);

informar(
  "textoReforzar",
  logica.textoReforzar(null) ===
    "Lograron el sello en todas las misiones." &&
    logica.textoReforzar({
      numero: 3,
      titulo: "Los actores"
    }) ===
      "La misión que más conviene reforzar es la Misión 3: Los actores.",
  `${logica.textoReforzar(null)} / ` +
    logica.textoReforzar({ numero: 3, titulo: "Los actores" })
);

informar(
  "etiquetaSello",
  logica.etiquetaSello(true) ===
    "Sello de misión conseguido" &&
    logica.etiquetaSello(false) ===
      "Sello de misión pendiente",
  `${logica.etiquetaSello(true)} / ${logica.etiquetaSello(false)}`
);

const conPropia = [
  { posicion: 1, es_mia: false },
  { posicion: 2, es_mia: true },
  { posicion: 3, es_mia: false }
];
const sinPropia = [
  { posicion: 1, es_mia: false },
  { posicion: 2, es_mia: false }
];
informar(
  "posicionPropia",
  logica.posicionPropia(conPropia) === 2 &&
    logica.posicionPropia(sinPropia) === null,
  `con_propia=${logica.posicionPropia(conPropia)},` +
    ` sin_propia=${logica.posicionPropia(sinPropia)}`
);

informar(
  "anuncioPosicion",
  logica.anuncioPosicion(null, 3) === null &&
    logica.anuncioPosicion(3, 3) === null &&
    logica.anuncioPosicion(3, 2) ===
      "Tu brigada está ahora en la posición 2" &&
    logica.anuncioPosicion(3, null) === null,
  `(null,3)=${logica.anuncioPosicion(null, 3)},` +
    ` (3,3)=${logica.anuncioPosicion(3, 3)},` +
    ` (3,2)=${logica.anuncioPosicion(3, 2)},` +
    ` (3,null)=${logica.anuncioPosicion(3, null)}`
);

informar(
  "firma",
  logica.firma({ total: 10, nivel: "solido" }) ===
    logica.firma({ total: 10, nivel: "solido" }) &&
    logica.firma({ total: 10, nivel: "solido" }) !==
      logica.firma({ total: 11, nivel: "solido" }),
  "igual para objetos iguales y distinta al cambiar el total"
);

const textos = [
  logica.etiquetaNivel("solido"),
  logica.etiquetaNivel("consolidacion"),
  logica.etiquetaNivel("por_reforzar"),
  logica.etiquetaNivel("otro"),
  logica.claseNivel("solido"),
  logica.claseNivel("consolidacion"),
  logica.claseNivel("por_reforzar"),
  logica.claseNivel("otro"),
  desaparece.clase,
  seDebilita.clase,
  sigue.clase,
  logica.textoAvance({
    numero: 1,
    porcentaje: 0,
    sello: false
  }),
  logica.textoAvance({
    numero: 1,
    porcentaje: 100,
    sello: true
  }),
  logica.textoMision({ numero: 1, titulo: "Prueba" }),
  logica.textoReforzar(null),
  logica.textoReforzar({ numero: 1, titulo: "Prueba" }),
  logica.etiquetaSello(true),
  logica.etiquetaSello(false),
  logica.anuncioPosicion(3, 2)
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
