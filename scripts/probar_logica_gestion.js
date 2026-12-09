"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ruta = path.join(
  __dirname,
  "..",
  "static",
  "js",
  "gestion-logica.js"
);
const codigo = fs.readFileSync(ruta, "utf8");
const sandbox = {};
sandbox.window = sandbox;
vm.runInNewContext(codigo, sandbox, { filename: ruta });

const logica = sandbox.Cronicas && sandbox.Cronicas.gestionLogica;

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
    "[carga] FALLO — no se expuso Cronicas.gestionLogica"
  );
  process.exit(1);
}

informar(
  "carga",
  typeof logica.validarAjuste === "function" &&
    typeof logica.textoConfirmacionCierre === "function" &&
    typeof logica.cuposBonos === "function",
  "Cronicas.gestionLogica disponible en el sandbox"
);

const uuid = "123e4567-e89b-12d3-a456-426614174000";

informar(
  "etiquetaTipo",
  logica.etiquetaTipo("desafio") ===
    "Desafío entre brigadas bien sustentado" &&
    logica.etiquetaTipo("archivo") ===
      "Aporte al archivo colectivo" &&
    logica.etiquetaTipo("otro") === "Otro ajuste" &&
    logica.etiquetaTipo("bono") === "Ajuste" &&
    logica.etiquetaTipo(null) === "Ajuste",
  `${logica.etiquetaTipo("desafio")} / ` +
    `${logica.etiquetaTipo("archivo")} / ` +
    `${logica.etiquetaTipo("otro")} / ` +
    `${logica.etiquetaTipo("bono")}`
);

informar(
  "puntosFijos",
  logica.puntosFijos("desafio") === 5 &&
    logica.puntosFijos("archivo") === 5 &&
    logica.puntosFijos("otro") === null &&
    logica.puntosFijos("bono") === null,
  `desafio=${logica.puntosFijos("desafio")}, ` +
    `archivo=${logica.puntosFijos("archivo")}, ` +
    `otro=${JSON.stringify(logica.puntosFijos("otro"))}, ` +
    `desconocido=${JSON.stringify(
      logica.puntosFijos("bono")
    )}`
);

informar(
  "textoAyudaTipo",
  logica.textoAyudaTipo("desafio") ===
    "Vale +5. Máximo 2 por brigada." &&
    logica.textoAyudaTipo("archivo") ===
      "Vale +5. Máximo 1 por brigada." &&
    logica.textoAyudaTipo("otro") ===
      "Suma o resta entre -30 y 30 puntos. Úsalo también para descuentos." &&
    logica.textoAyudaTipo("bono") === "",
  `${logica.textoAyudaTipo("desafio")} / ` +
    `${logica.textoAyudaTipo("archivo")} / ` +
    `${logica.textoAyudaTipo("otro")} / ` +
    JSON.stringify(logica.textoAyudaTipo("bono"))
);

informar(
  "textoTope",
  logica.textoTope() ===
    "El puntaje total de una brigada nunca supera 165 puntos.",
  logica.textoTope()
);

const brigadaVacia = logica.validarAjuste("", "desafio", "", "");
const brigadaMala = logica.validarAjuste("abc", "desafio", "", "");
const tipoMalo = logica.validarAjuste(uuid, "bono", "", "");
const ordenErrores = logica.validarAjuste("", "bono", "", "");
informar(
  "validarAjuste:brigada",
  brigadaVacia.ok === false &&
    brigadaVacia.campo === "brigada" &&
    brigadaMala.ok === false &&
    brigadaMala.campo === "brigada" &&
    ordenErrores.campo === "brigada",
  `vacia=${JSON.stringify(brigadaVacia)}, ` +
    `mala=${JSON.stringify(brigadaMala)}, ` +
    `orden=${JSON.stringify(ordenErrores)}`
);

informar(
  "validarAjuste:tipo",
  tipoMalo.ok === false &&
    tipoMalo.campo === "tipo" &&
    tipoMalo.mensaje === "Elige el tipo de ajuste.",
  JSON.stringify(tipoMalo)
);

const desafio = logica.validarAjuste(uuid, "desafio", "99", "Buen debate");
const archivo = logica.validarAjuste(uuid, "archivo", "", "Aportó al archivo");
informar(
  "validarAjuste:bonos",
  desafio.ok === true &&
    desafio.valor.puntos === 5 &&
    desafio.valor.tipo === "desafio" &&
    archivo.ok === true &&
    archivo.valor.puntos === 5,
  `desafio=${JSON.stringify(desafio)}, ` +
    `archivo=${JSON.stringify(archivo)}`
);

const otroMenos = logica.validarAjuste(uuid, "otro", "-2", "Descuento");
const otroMas = logica.validarAjuste(uuid, "otro", "+3", "Bono");
const otroVacio = logica.validarAjuste(uuid, "otro", "", "Motivo");
const otroCero = logica.validarAjuste(uuid, "otro", "0", "Motivo");
informar(
  "validarAjuste:otro",
  otroMenos.ok === true &&
    otroMenos.valor.puntos === -2 &&
    otroMas.ok === true &&
    otroMas.valor.puntos === 3 &&
    otroVacio.ok === false &&
    otroVacio.campo === "puntos" &&
    otroCero.ok === false &&
    otroCero.campo === "puntos",
  `menos=${JSON.stringify(otroMenos)}, ` +
    `mas=${JSON.stringify(otroMas)}, ` +
    `vacio=${JSON.stringify(otroVacio)}, ` +
    `cero=${JSON.stringify(otroCero)}`
);

const decimal = logica.validarAjuste(uuid, "otro", "2.5", "Motivo");
const texto = logica.validarAjuste(uuid, "otro", "abc", "Motivo");
const arriba = logica.validarAjuste(uuid, "otro", "31", "Motivo");
const abajo = logica.validarAjuste(uuid, "otro", "-31", "Motivo");
informar(
  "validarAjuste:rango",
  decimal.ok === false &&
    decimal.campo === "puntos" &&
    texto.ok === false &&
    texto.mensaje === "Los puntos deben ser un número entero." &&
    arriba.ok === false &&
    arriba.mensaje === "Los puntos deben estar entre -30 y 30." &&
    abajo.ok === false,
  `decimal=${JSON.stringify(decimal)}, ` +
    `texto=${JSON.stringify(texto)}, ` +
    `arriba=${JSON.stringify(arriba)}, ` +
    `abajo=${JSON.stringify(abajo)}`
);

const limiteAlto = logica.validarAjuste(uuid, "otro", "30", "Motivo");
const limiteBajo = logica.validarAjuste(uuid, "otro", "-30", "Motivo");
informar(
  "validarAjuste:limites",
  limiteAlto.ok === true &&
    limiteAlto.valor.puntos === 30 &&
    limiteBajo.ok === true &&
    limiteBajo.valor.puntos === -30,
  `alto=${JSON.stringify(limiteAlto.valor)}, ` +
    `bajo=${JSON.stringify(limiteBajo.valor)}`
);

const motivoVacio = logica.validarAjuste(uuid, "otro", "5", "");
const motivoEspacios = logica.validarAjuste(
  uuid,
  "otro",
  "5",
  "   "
);
const motivoLargo = logica.validarAjuste(
  uuid,
  "otro",
  "5",
  "a".repeat(301)
);
const motivoLimite = logica.validarAjuste(
  uuid,
  "otro",
  "5",
  "a".repeat(300)
);
const motivoRecorte = logica.validarAjuste(
  uuid,
  "otro",
  "5",
  "  Con espacios  "
);
informar(
  "validarAjuste:motivo",
  motivoVacio.ok === false &&
    motivoVacio.campo === "motivo" &&
    motivoEspacios.ok === false &&
    motivoEspacios.campo === "motivo" &&
    motivoLargo.ok === false &&
    motivoLargo.campo === "motivo" &&
    motivoLimite.ok === true &&
    motivoRecorte.ok === true &&
    motivoRecorte.valor.motivo === "Con espacios",
  `vacio=${JSON.stringify(motivoVacio)}, ` +
    `espacios=${JSON.stringify(motivoEspacios)}, ` +
    `largo=${motivoLargo.ok}, ` +
    `limite=${motivoLimite.ok}, ` +
    `recorte=${JSON.stringify(motivoRecorte.valor.motivo)}`
);

const entradaConstruir = {
  brigada_id: uuid,
  tipo: "otro",
  puntos: 4,
  motivo: "Motivo"
};
const copiaConstruir = logica.construirAjuste(entradaConstruir);
copiaConstruir.motivo = "Cambiado";
informar(
  "construirAjuste",
  igual(copiaConstruir, {
    brigada_id: uuid,
    tipo: "otro",
    puntos: 4,
    motivo: "Cambiado"
  }) && entradaConstruir.motivo === "Motivo",
  `copia=${JSON.stringify(copiaConstruir)}, ` +
    `original=${JSON.stringify(entradaConstruir)}`
);

informar(
  "formatoPuntos",
  logica.formatoPuntos(5) === "+5" &&
    logica.formatoPuntos(-2) === "-2" &&
    logica.formatoPuntos(0) === "0" &&
    logica.formatoPuntos("x") === "",
  `${logica.formatoPuntos(5)} / ${logica.formatoPuntos(-2)} / ` +
    `${logica.formatoPuntos(0)} / ` +
    JSON.stringify(logica.formatoPuntos("x"))
);

informar(
  "claseAjuste",
  logica.claseAjuste(5) === "ajuste--positivo" &&
    logica.claseAjuste(-2) === "ajuste--negativo" &&
    logica.claseAjuste(0) === "ajuste--neutro",
  `${logica.claseAjuste(5)} / ${logica.claseAjuste(-2)} / ` +
    `${logica.claseAjuste(0)}`
);

const listaAjustes = [
  { brigada_id: uuid, tipo: "desafio", puntos: 5 },
  { brigada_id: "otra", tipo: "archivo", puntos: 5 },
  { brigada_id: uuid, tipo: "otro", puntos: -2 }
];
const copiaLista = listaAjustes.slice();
const filtradosTodos = logica.filtrarAjustes(listaAjustes, "");
const filtradosNulo = logica.filtrarAjustes(listaAjustes, null);
const filtradosTodas = logica.filtrarAjustes(
  listaAjustes,
  "todas"
);
const filtradosBrigada = logica.filtrarAjustes(
  listaAjustes,
  uuid
);
informar(
  "filtrarAjustes",
  filtradosTodos.length === 3 &&
    filtradosNulo.length === 3 &&
    filtradosTodas.length === 3 &&
    filtradosBrigada.length === 2 &&
    igual(logica.filtrarAjustes("x", uuid), []) &&
    igual(listaAjustes, copiaLista) &&
    filtradosTodos !== listaAjustes,
  `todos=${filtradosTodos.length}, ` +
    `nulo=${filtradosNulo.length}, ` +
    `todas=${filtradosTodas.length}, ` +
    `brigada=${filtradosBrigada.length}, ` +
    `no_lista=${JSON.stringify(
      logica.filtrarAjustes("x", uuid)
    )}, ` +
    `original_intacta=${igual(listaAjustes, copiaLista)}`
);

const mezcla = [
  { tipo: "desafio", puntos: 5 },
  { tipo: "desafio", puntos: 5 },
  { tipo: "archivo", puntos: 5 },
  { tipo: "otro", puntos: 1 },
  { tipo: "otro", puntos: 2 },
  { tipo: "otro", puntos: 3 }
];
const cupos = logica.cuposBonos(mezcla);
const cuposVacios = logica.cuposBonos([]);
informar(
  "cuposBonos",
  igual(cupos, { desafio: 2, archivo: 1 }) &&
    igual(cuposVacios, { desafio: 0, archivo: 0 }) &&
    logica.textoCupos(cupos) ===
      "Desafío: 2 de 2 · Archivo: 1 de 1",
  `mezcla=${JSON.stringify(cupos)}, ` +
    `vacia=${JSON.stringify(cuposVacios)}, ` +
    `texto=${logica.textoCupos(cupos)}`
);

const conteo = {
  solido: 2,
  consolidacion: 3,
  por_reforzar: 4
};
informar(
  "conteo",
  logica.textoConteoNiveles(conteo) ===
    "Sólidos: 2 · En consolidación: 3 · Por reforzar: 4" &&
    logica.totalConteo(conteo) === 9 &&
    logica.totalConteo({ solido: 1 }) === 1 &&
    logica.totalConteo(null) === 0,
  `${logica.textoConteoNiveles(conteo)} / ` +
    `total=${logica.totalConteo(conteo)}, ` +
    `parcial=${logica.totalConteo({ solido: 1 })}, ` +
    `nulo=${logica.totalConteo(null)}`
);

informar(
  "estadoJuego",
  logica.textoEstadoJuego(true) === "El juego está cerrado." &&
    logica.textoEstadoJuego(false) ===
      "El juego está en curso." &&
    logica.accionJuego(true) === "Reabrir el juego" &&
    logica.accionJuego(false) === "Cerrar el juego" &&
    logica.nuevoCerrado(true) === false &&
    logica.nuevoCerrado(false) === true,
  `${logica.textoEstadoJuego(true)} / ` +
    `${logica.textoEstadoJuego(false)} / ` +
    `${logica.accionJuego(true)} / ` +
    `${logica.accionJuego(false)} / ` +
    `contrario=${logica.nuevoCerrado(true)},` +
    `${logica.nuevoCerrado(false)}`
);

informar(
  "textoAdvertenciaPendientes",
  logica.textoAdvertenciaPendientes(0) === "" &&
    logica.textoAdvertenciaPendientes(-1) === "" &&
    logica.textoAdvertenciaPendientes("x") === "" &&
    logica.textoAdvertenciaPendientes(null) === "" &&
    logica.textoAdvertenciaPendientes(1) ===
      "Hay 1 respuesta por calificar." &&
    logica.textoAdvertenciaPendientes(4) ===
      "Hay 4 respuestas por calificar.",
  `0=${JSON.stringify(
    logica.textoAdvertenciaPendientes(0)
  )}, ` +
    `-1=${JSON.stringify(
      logica.textoAdvertenciaPendientes(-1)
    )}, ` +
    `x=${JSON.stringify(
      logica.textoAdvertenciaPendientes("x")
    )}, ` +
    `null=${JSON.stringify(
      logica.textoAdvertenciaPendientes(null)
    )}, ` +
    `1=${logica.textoAdvertenciaPendientes(1)}, ` +
    `4=${logica.textoAdvertenciaPendientes(4)}`
);

const cierreSinPendientes = logica.textoConfirmacionCierre(
  true,
  0
);
const cierreConPendientes = logica.textoConfirmacionCierre(
  true,
  3
);
const reapertura = logica.textoConfirmacionCierre(false, 3);
informar(
  "textoConfirmacionCierre",
  cierreSinPendientes.startsWith(
    "Las brigadas pasarán a su pantalla final"
  ) &&
    cierreSinPendientes.endsWith("¿Cerrar el juego?") &&
    cierreConPendientes.startsWith(
      "Hay 3 respuestas por calificar."
    ) &&
    cierreConPendientes.endsWith("¿Cerrar el juego?") &&
    reapertura.endsWith("¿Reabrir el juego?") &&
    !reapertura.includes("respuestas por calificar"),
  `cerrar0=${cierreSinPendientes}, ` +
    `cerrar3=${cierreConPendientes}, ` +
    `reabrir=${reapertura}`
);

informar(
  "textoResultadoCierre",
  logica.textoResultadoCierre(true) ===
    "El juego quedó cerrado. Las brigadas verán su pantalla final en unos 5 segundos." &&
    logica.textoResultadoCierre(false) ===
      "El juego se reabrió. Las brigadas volverán a sus misiones en unos 5 segundos.",
  `${logica.textoResultadoCierre(true)} / ` +
    `${logica.textoResultadoCierre(false)}`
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
  logica.etiquetaTipo("desafio"),
  logica.etiquetaTipo("archivo"),
  logica.etiquetaTipo("otro"),
  logica.etiquetaTipo("bono"),
  logica.textoAyudaTipo("desafio"),
  logica.textoAyudaTipo("archivo"),
  logica.textoAyudaTipo("otro"),
  logica.textoTope(),
  logica.textoCupos(cupos),
  logica.textoConteoNiveles(conteo),
  logica.textoEstadoJuego(true),
  logica.textoEstadoJuego(false),
  logica.accionJuego(true),
  logica.accionJuego(false),
  logica.textoAdvertenciaPendientes(1),
  logica.textoAdvertenciaPendientes(4),
  cierreSinPendientes,
  cierreConPendientes,
  reapertura,
  logica.textoResultadoCierre(true),
  logica.textoResultadoCierre(false)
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
