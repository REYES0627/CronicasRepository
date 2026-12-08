"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "mision-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.logica;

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
  console.log("[carga] FALLO — no se expuso Cronicas.logica");
  process.exit(1);
}

informar(
  "carga",
  typeof logica.validarTexto === "function" &&
    typeof logica.moverElemento === "function",
  "Cronicas.logica disponible en el sandbox"
);

const vacio = logica.validarTexto("");
const espacios = logica.validarTexto("   ");
informar(
  "validarTexto:vacio",
  vacio.ok === false &&
    espacios.ok === false &&
    vacio.mensaje === "Escribe tu respuesta antes de enviar.",
  `vacio=${JSON.stringify(vacio)}, espacios=${JSON.stringify(espacios)}`
);

const recorte = logica.validarTexto("  hola  ");
const maximo = logica.validarTexto("a".repeat(5000));
const exceso = logica.validarTexto("a".repeat(5001));
informar(
  "validarTexto:limites",
  recorte.ok === true &&
    recorte.valor === "hola" &&
    maximo.ok === true &&
    exceso.ok === false &&
    exceso.mensaje === "Tu respuesta supera los 5000 caracteres.",
  `recorte=${JSON.stringify(recorte)}, maximo_ok=${maximo.ok},` +
    ` exceso_ok=${exceso.ok}`
);

const disponibles = ["E-01", "E-02", "T-02"];
const evidenciasOk = logica.validarEvidencias(
  ["e-01", "t-02"],
  disponibles
);
informar(
  "validarEvidencias:normaliza",
  evidenciasOk.ok === true && igual(evidenciasOk.valor, ["E-01", "T-02"]),
  `resultado=${JSON.stringify(evidenciasOk)}`
);

const unaEvidencia = logica.validarEvidencias(["E-01"], disponibles);
const repetidas = logica.validarEvidencias(
  ["E-01", "e-01"],
  disponibles
);
const cincoEvidencias = logica.validarEvidencias(
  ["E-01", "E-02", "T-02", "T-01", "A-01"],
  disponibles
);
const ajena = logica.validarEvidencias(
  ["E-01", "ZZ-99"],
  disponibles
);
informar(
  "validarEvidencias:errores",
  unaEvidencia.ok === false &&
    unaEvidencia.mensaje === "Elige al menos 2 evidencias." &&
    repetidas.ok === false &&
    cincoEvidencias.ok === false &&
    cincoEvidencias.mensaje === "Elige como máximo 4 evidencias." &&
    ajena.ok === false &&
    ajena.mensaje ===
      "Una de las evidencias elegidas no está disponible.",
  `una=${JSON.stringify(unaEvidencia)},` +
    ` repetidas=${JSON.stringify(repetidas)},` +
    ` cinco=${JSON.stringify(cincoEvidencias)},` +
    ` ajena=${JSON.stringify(ajena)}`
);

const lugaresCompletos = logica.validarLugares(
  ["T-01", "T-02"],
  { "T-01": "sierra_central", "T-02": "valle_mantaro" }
);
const lugarVacio = logica.validarLugares(
  ["T-01", "T-02"],
  { "T-01": "sierra_central", "T-02": "" }
);
const lugarFaltante = logica.validarLugares(
  ["T-01", "T-02"],
  { "T-01": "sierra_central" }
);
informar(
  "validarLugares",
  lugaresCompletos.ok === true &&
    lugarVacio.ok === false &&
    lugarFaltante.ok === false &&
    lugarVacio.mensaje === "Elige un lugar para cada acontecimiento.",
  `completo=${JSON.stringify(lugaresCompletos)},` +
    ` vacio=${JSON.stringify(lugarVacio)},` +
    ` faltante=${JSON.stringify(lugarFaltante)}`
);

const original = ["A", "B", "C"];
const arriba = logica.moverElemento(original, 1, -1);
const abajo = logica.moverElemento(original, 1, 1);
const extremoArriba = logica.moverElemento(original, 0, -1);
const extremoAbajo = logica.moverElemento(original, 2, 1);
informar(
  "moverElemento:movimientos",
  igual(arriba, ["B", "A", "C"]) &&
    igual(abajo, ["A", "C", "B"]) &&
    igual(extremoArriba, ["A", "B", "C"]) &&
    igual(extremoAbajo, ["A", "B", "C"]) &&
    extremoArriba !== original &&
    extremoAbajo !== original &&
    igual(original, ["A", "B", "C"]),
  `arriba=${JSON.stringify(arriba)}, abajo=${JSON.stringify(abajo)},` +
    ` extremo_arriba=${JSON.stringify(extremoArriba)},` +
    ` extremo_abajo=${JSON.stringify(extremoAbajo)},` +
    ` original=${JSON.stringify(original)}`
);

const datosTexto = { texto: "  hola  ", evidencias: ["E-01"] };
const textoSinM4 = logica.construirContenido("texto", datosTexto, false);
const textoConM4 = logica.construirContenido("texto", datosTexto, true);
const datosOrden = { orden: ["A", "B"] };
const contenidoOrden = logica.construirContenido("orden", datosOrden, false);
contenidoOrden.orden.push("C");
const datosLugares = { lugares: { "T-01": "sierra_central" } };
const contenidoLugares = logica.construirContenido(
  "lugar",
  datosLugares,
  false
);
contenidoLugares.lugares["T-02"] = "valle_mantaro";
let errorTipo = null;
try {
  logica.construirContenido("otro", {}, false);
} catch (error) {
  errorTipo = error;
}
informar(
  "construirContenido",
  igual(textoSinM4, { texto: "hola" }) &&
    igual(textoConM4, {
      texto: "hola",
      evidencias: ["E-01"]
    }) &&
    igual(datosOrden, { orden: ["A", "B"] }) &&
    igual(datosLugares, { lugares: { "T-01": "sierra_central" } }) &&
    errorTipo !== null &&
    errorTipo.name === "Error",
  `sin_m4=${JSON.stringify(textoSinM4)},` +
    ` con_m4=${JSON.stringify(textoConM4)},` +
    ` orden_original=${JSON.stringify(datosOrden)},` +
    ` lugares_original=${JSON.stringify(datosLugares)},` +
    ` error=${errorTipo ? errorTipo.message : "ninguno"}`
);

const respuestas = [
  { reto_id: "r1", version: 1, estado: "calificada" },
  { reto_id: "r2", version: 4, estado: "pendiente" },
  { reto_id: "r1", version: 2, estado: "por_corregir" }
];
const ultima = logica.ultimaVersion(respuestas, "r1");
const ninguna = logica.ultimaVersion(respuestas, "r3");
informar(
  "ultimaVersion",
  ultima !== null &&
    ultima.version === 2 &&
    ninguna === null,
  `r1=${JSON.stringify(ultima)}, r3=${ninguna}`
);

informar(
  "modoReto",
  logica.modoReto(null) === "editable" &&
    logica.modoReto({ estado: "por_corregir" }) === "editable" &&
    logica.modoReto({ estado: "pendiente" }) === "revision" &&
    logica.modoReto({ estado: "calificada" }) === "calificada",
  "null/por_corregir/pendiente/calificada correctos"
);

const versionUno = {
  version: 1,
  estado: "por_corregir",
  puntos: 5,
  calificaciones: [
    {
      criterio_id: "c1",
      puntos: 3,
      retroalimentacion: "Corrige la fuente"
    }
  ]
};
const versionDos = {
  version: 2,
  estado: "pendiente",
  puntos: 0,
  calificaciones: []
};
const mismaFirmaZona = {
  version: 1,
  estado: "por_corregir",
  puntos: 9,
  calificaciones: [
    {
      criterio_id: "c1",
      puntos: 5,
      retroalimentacion: "Otra retroalimentación"
    }
  ]
};
const otraRetro = {
  version: 1,
  estado: "por_corregir",
  puntos: 5,
  calificaciones: [
    {
      criterio_id: "c1",
      puntos: 3,
      retroalimentacion: "Retroalimentación distinta"
    }
  ]
};
informar(
  "firmaZona",
  logica.firmaZona(versionUno) !== logica.firmaZona(versionDos) &&
    logica.firmaZona(versionUno) === logica.firmaZona(mismaFirmaZona),
  `v1=${logica.firmaZona(versionUno)},` +
    ` v2=${logica.firmaZona(versionDos)},` +
    ` misma=${logica.firmaZona(mismaFirmaZona)}`
);
informar(
  "firmaEstado",
  logica.firmaEstado(versionUno) !== logica.firmaEstado(otraRetro) &&
    logica.firmaEstado(versionUno) === logica.firmaEstado(versionUno),
  "firmaEstado cambia con la retroalimentación y se mantiene igual"
);

informar(
  "etiquetaEstado",
  logica.etiquetaEstado(null) === "Sin enviar" &&
    logica.etiquetaEstado({ estado: "pendiente" }) === "En revisión" &&
    logica.etiquetaEstado({ estado: "calificada" }) === "Calificada" &&
    logica.etiquetaEstado({ estado: "por_corregir" }) ===
      "Por corregir",
  "las cuatro etiquetas son correctas"
);

informar(
  "claveBorrador",
  logica.claveBorrador("PRUEBA-1", "reto-abc", 3) ===
    "cronicas_borrador_PRUEBA-1_reto-abc_v3",
  `clave=${logica.claveBorrador("PRUEBA-1", "reto-abc", 3)}`
);

console.log("-".repeat(60));
console.log(
  `Resumen: ${total - fallos} de ${total} comprobaciones correctas.`
);
process.exit(fallos === 0 ? 0 : 1);
