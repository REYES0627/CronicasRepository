"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "docente-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.docenteLogica;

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
    "[carga] FALLO — no se expuso Cronicas.docenteLogica"
  );
  process.exit(1);
}

informar(
  "carga",
  typeof logica.validarNombre === "function" &&
    typeof logica.construirBrigada === "function",
  "Cronicas.docenteLogica disponible en el sandbox"
);

informar(
  "etiquetaRol",
  logica.etiquetaRol("coordinador") === "Coordinador" &&
    logica.etiquetaRol("analista") === "Analista" &&
    logica.etiquetaRol("cronista") === "Cronista" &&
    logica.etiquetaRol("relator") === "Relator" &&
    logica.etiquetaRol("verificador") === "Verificador" &&
    logica.etiquetaRol(null) === "Sin rol" &&
    logica.etiquetaRol("") === "Sin rol" &&
    logica.etiquetaRol("rey") === "Sin rol",
  "cinco roles, null, cadena vacía y desconocido"
);

informar(
  "normalizarCodigo",
  logica.normalizarCodigo("  prueba-1 ") === "PRUEBA-1" &&
    logica.normalizarCodigo(123) === "" &&
    logica.normalizarCodigo(null) === "",
  `texto=${logica.normalizarCodigo("  prueba-1 ")}`
);

const nombreVacio = logica.validarNombre("");
const nombreEspacios = logica.validarNombre("   ");
const nombreRecorte = logica.validarNombre("  hola  ");
const nombreOchenta = logica.validarNombre("a".repeat(80));
const nombreOchentaUno = logica.validarNombre("a".repeat(81));
informar(
  "validarNombre",
  nombreVacio.ok === false &&
    nombreEspacios.ok === false &&
    nombreRecorte.ok === true &&
    nombreRecorte.valor === "hola" &&
    nombreOchenta.ok === true &&
    nombreOchentaUno.ok === false &&
    nombreOchentaUno.mensaje ===
      "El nombre supera los 80 caracteres.",
  `vacio=${nombreVacio.ok}, espacios=${nombreEspacios.ok},` +
    ` recorte=${JSON.stringify(nombreRecorte)},` +
    ` ochenta=${nombreOchenta.ok}, ochenta_uno=${nombreOchentaUno.ok}`
);

const codigoVacio = logica.validarCodigo("");
const codigoCorto = logica.validarCodigo("ab");
const codigoEspacio = logica.validarCodigo("abc d");
const codigoTilde = logica.validarCodigo("año-1");
const codigoBueno = logica.validarCodigo("prueba-1");
const codigoVeinte = logica.validarCodigo("A".repeat(20));
const codigoVeintiuno = logica.validarCodigo("A".repeat(21));
informar(
  "validarCodigo",
  codigoVacio.ok === true &&
    codigoVacio.valor === "" &&
    codigoCorto.ok === false &&
    codigoEspacio.ok === false &&
    codigoTilde.ok === false &&
    codigoBueno.ok === true &&
    codigoBueno.valor === "PRUEBA-1" &&
    codigoVeinte.ok === true &&
    codigoVeintiuno.ok === false,
  `vacio=${JSON.stringify(codigoVacio)},` +
    ` corto=${codigoCorto.ok}, espacio=${codigoEspacio.ok},` +
    ` tilde=${codigoTilde.ok},` +
    ` bueno=${JSON.stringify(codigoBueno)},` +
    ` veinte=${codigoVeinte.ok},` +
    ` veintiuno=${codigoVeintiuno.ok}`
);

const conFilaVacia = logica.validarIntegrantes([
  { nombre: "  ", rol: "   " },
  { nombre: " Ana ", rol: " cronista " }
]);
informar(
  "validarIntegrantes:fila_vacia",
  conFilaVacia.ok === true &&
    igual(conFilaVacia.valor, [
      { nombre: "Ana", rol: "cronista" }
    ]),
  JSON.stringify(conFilaVacia)
);

const rolSinNombre = logica.validarIntegrantes([
  { nombre: "", rol: "cronista" }
]);
const rolInvalido = logica.validarIntegrantes([
  { nombre: "Ana", rol: "rey" }
]);
informar(
  "validarIntegrantes:errores",
  rolSinNombre.ok === false &&
    rolSinNombre.mensaje ===
      "Cada integrante necesita un nombre." &&
    rolInvalido.ok === false &&
    rolInvalido.mensaje === "El rol elegido no es válido.",
  `sin_nombre=${JSON.stringify(rolSinNombre)},` +
    ` rol=${JSON.stringify(rolInvalido)}`
);

const diezIntegrantes = [];
for (let i = 0; i < 10; i += 1) {
  diezIntegrantes.push({ nombre: "N" + i, rol: "analista" });
}
const onceIntegrantes = diezIntegrantes.concat([
  { nombre: "N10", rol: "analista" }
]);
const diezValidos = logica.validarIntegrantes(diezIntegrantes);
const onceValidos = logica.validarIntegrantes(onceIntegrantes);
informar(
  "validarIntegrantes:cupo",
  diezValidos.ok === true &&
    diezValidos.valor.length === 10 &&
    onceValidos.ok === false &&
    onceValidos.mensaje ===
      "Una brigada admite como máximo 10 integrantes.",
  `diez=${diezValidos.ok}/${diezValidos.valor.length},` +
    ` once=${JSON.stringify(onceValidos)}`
);

const rolVacio = logica.validarIntegrantes([
  { nombre: "Ana", rol: "" }
]);
informar(
  "validarIntegrantes:rol_vacio",
  rolVacio.ok === true && rolVacio.valor[0].rol === null,
  JSON.stringify(rolVacio)
);

const integrantesOriginal = [{ nombre: "Ana", rol: null }];
const sinCodigo = logica.construirBrigada(
  "Brigada",
  "",
  integrantesOriginal
);
const conCodigo = logica.construirBrigada(
  "Brigada",
  "PRUEBA-1",
  [{ nombre: "Ana", rol: "cronista" }]
);
const originalIntacto = igual(integrantesOriginal, [
  { nombre: "Ana", rol: null }
]);
informar(
  "construirBrigada",
  !("codigo" in sinCodigo) &&
    !("rol" in sinCodigo.integrantes[0]) &&
    conCodigo.codigo === "PRUEBA-1" &&
    conCodigo.integrantes[0].rol === "cronista" &&
    originalIntacto,
  `sin_codigo=${JSON.stringify(sinCodigo)},` +
    ` con_codigo=${JSON.stringify(conCodigo)},` +
    ` original_intacto=${originalIntacto}`
);

const integranteSinRol = logica.construirIntegrante("Ana", null);
const integranteConRol = logica.construirIntegrante(
  "Ana",
  "cronista"
);
informar(
  "construirIntegrante",
  !("rol" in integranteSinRol) &&
    integranteConRol.rol === "cronista",
  `sin_rol=${JSON.stringify(integranteSinRol)},` +
    ` con_rol=${JSON.stringify(integranteConRol)}`
);

informar(
  "puedeAgregarIntegrante",
  logica.puedeAgregarIntegrante({
    integrantes: new Array(9)
  }) === true &&
    logica.puedeAgregarIntegrante({
      integrantes: new Array(10)
    }) === false,
  "9 -> true, 10 -> false"
);

informar(
  "textoCupo",
  logica.textoCupo(3) === "3 de 10 integrantes",
  logica.textoCupo(3)
);

informar(
  "estados",
  logica.estadoBrigada(true) === "Activa" &&
    logica.estadoBrigada(false) === "Desactivada" &&
    logica.estadoMision(true) === "Activa" &&
    logica.estadoMision(false) === "Cerrada" &&
    logica.accionMision(true) === "Cerrar misión" &&
    logica.accionMision(false) === "Activar misión" &&
    logica.nuevaActiva(true) === false &&
    logica.nuevaActiva(false) === true,
  "estados, acciones y valor contrario correctos"
);

informar(
  "textoMisionesActivas",
  logica.textoMisionesActivas([
    { activa: true },
    { activa: false },
    { activa: true },
    { activa: false }
  ]) === "Misiones activas: 2 de 4",
  logica.textoMisionesActivas([
    { activa: true },
    { activa: false },
    { activa: true },
    { activa: false }
  ])
);

informar(
  "firma",
  logica.firma({ nombre: "A", activa: true }) ===
    logica.firma({ nombre: "A", activa: true }) &&
    logica.firma({ nombre: "A", activa: true }) !==
      logica.firma({ nombre: "A", activa: false }),
  "igual para objetos iguales y distinta si cambia un valor"
);

const textos = [
  logica.etiquetaRol("coordinador"),
  logica.etiquetaRol("analista"),
  logica.etiquetaRol("cronista"),
  logica.etiquetaRol("relator"),
  logica.etiquetaRol("verificador"),
  logica.etiquetaRol(null),
  logica.etiquetaRol("rey"),
  logica.estadoBrigada(true),
  logica.estadoBrigada(false),
  logica.estadoMision(true),
  logica.estadoMision(false),
  logica.accionMision(true),
  logica.accionMision(false),
  logica.textoCupo(3),
  logica.textoMisionesActivas([
    { activa: true },
    { activa: false }
  ]),
  logica.validarNombre("").mensaje,
  logica.validarCodigo("ab").mensaje,
  logica.validarIntegrantes([
    { nombre: "", rol: "cronista" }
  ]).mensaje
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
