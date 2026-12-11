"use strict";

/*
 * Prueba del comportamiento de las dos vistas del ranking.
 * Ejecutar con: node scripts/probar_ranking_vista.js
 *
 * Carga static/js/ranking.js en un entorno falso mínimo y comprueba
 * que los botones cambian solo lo que deben cambiar.
 */

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const RAIZ = path.resolve(__dirname, "..");
const RUTA_HTML = path.join(RAIZ, "static", "ranking.html");
const RUTA_RANKING = path.join(RAIZ, "static", "js", "ranking.js");
const RUTA_PANTALLAS = path.join(
  RAIZ,
  "static",
  "js",
  "pantallas-logica.js"
);

let pasadas = 0;
let fallidas = 0;

function comprobar(nombre, condicion, detalle) {
  if (condicion) {
    pasadas += 1;
    console.log("PASS " + nombre);
    return;
  }
  fallidas += 1;
  console.log(
    "FAIL " +
      nombre +
      (detalle ? " -> " + detalle : "")
  );
}

function esperar(ms) {
  return new Promise(function (resolver) {
    setTimeout(resolver, ms);
  });
}

function clasesDe(elemento) {
  if (!elemento.className) {
    return [];
  }
  return String(elemento.className)
    .split(/\s+/)
    .filter(function (clase) {
      return clase !== "";
    });
}

function crearListaClases(elemento) {
  return {
    add: function (clase) {
      const lista = clasesDe(elemento);
      if (lista.indexOf(clase) === -1) {
        lista.push(clase);
      }
      elemento.className = lista.join(" ");
    },
    remove: function (clase) {
      const lista = clasesDe(elemento);
      const indice = lista.indexOf(clase);
      if (indice !== -1) {
        lista.splice(indice, 1);
      }
      elemento.className = lista.join(" ");
    },
    toggle: function (clase, forzar) {
      const lista = clasesDe(elemento);
      const tiene = lista.indexOf(clase) !== -1;
      const debe =
        typeof forzar === "boolean" ? forzar : !tiene;
      if (debe && !tiene) {
        lista.push(clase);
      }
      if (!debe && tiene) {
        lista.splice(lista.indexOf(clase), 1);
      }
      elemento.className = lista.join(" ");
      return debe;
    },
    contains: function (clase) {
      return clasesDe(elemento).indexOf(clase) !== -1;
    }
  };
}

function Elemento(etiqueta) {
  this.tagName = String(etiqueta || "").toUpperCase();
  this.id = "";
  this.className = "";
  this.children = [];
  this.parentNode = null;
  this.hidden = false;
  this.attributes = {};
  this.oyentes = {};
  this._texto = "";
  this.classList = crearListaClases(this);
}

Object.defineProperty(Elemento.prototype, "textContent", {
  get: function () {
    return this._texto;
  },
  set: function (valor) {
    this._texto =
      valor === null || valor === undefined
        ? ""
        : String(valor);
    this.children.forEach(function (hijo) {
      if (hijo && typeof hijo === "object") {
        hijo.parentNode = null;
      }
    });
    this.children = [];
  }
});

Elemento.prototype.appendChild = function (hijo) {
  this.children.push(hijo);
  if (hijo && typeof hijo === "object") {
    hijo.parentNode = this;
  }
  return hijo;
};

Elemento.prototype.addEventListener = function (tipo, oyente) {
  if (!this.oyentes[tipo]) {
    this.oyentes[tipo] = [];
  }
  this.oyentes[tipo].push(oyente);
};

Elemento.prototype.setAttribute = function (nombre, valor) {
  this.attributes[nombre] = String(valor);
  if (nombre === "hidden") {
    this.hidden = true;
  }
  if (nombre === "id") {
    this.id = String(valor);
  }
};

Elemento.prototype.dispatch = function (tipo) {
  const lista = this.oyentes[tipo] || [];
  lista.slice().forEach(function (oyente) {
    oyente({ type: tipo, target: this });
  });
};

Elemento.prototype.contarOyentes = function (tipo) {
  return (this.oyentes[tipo] || []).length;
};

function textoDe(nodo) {
  if (!nodo) {
    return "";
  }
  if (typeof nodo === "string") {
    return nodo;
  }
  let texto = nodo.textContent || "";
  (nodo.children || []).forEach(function (hijo) {
    texto += " " + textoDe(hijo);
  });
  return texto;
}

function buscarPorClase(nodo, clase) {
  if (!nodo || typeof nodo !== "object") {
    return null;
  }
  if (
    nodo.classList &&
    nodo.classList.contains(clase)
  ) {
    return nodo;
  }
  const hijos = nodo.children || [];
  for (let i = 0; i < hijos.length; i += 1) {
    const encontrado = buscarPorClase(hijos[i], clase);
    if (encontrado) {
      return encontrado;
    }
  }
  return null;
}

const creados = [];
const oyentesDocumento = {};
let llamadasRequest = 0;
let llamadasExit = 0;

function dispararDocumento(tipo) {
  const lista = oyentesDocumento[tipo] || [];
  lista.slice().forEach(function (oyente) {
    oyente({ type: tipo });
  });
}

function estaConectado(elemento) {
  let actual = elemento;
  while (actual) {
    if (actual === documento.body) {
      return true;
    }
    actual = actual.parentNode;
  }
  return false;
}

const documento = {
  readyState: "complete",
  fullscreenElement: null,
  documentElement: null,
  body: null,
  createElement: function (etiqueta) {
    const elemento = new Elemento(etiqueta);
    creados.push(elemento);
    return elemento;
  },
  createTextNode: function (texto) {
    return { textContent: String(texto), children: [] };
  },
  getElementById: function (id) {
    for (let i = 0; i < creados.length; i += 1) {
      if (
        creados[i].id === id &&
        estaConectado(creados[i])
      ) {
        return creados[i];
      }
    }
    return null;
  },
  querySelector: function (selector) {
    if (selector && selector.charAt(0) === ".") {
      const clase = selector.slice(1);
      for (let i = 0; i < creados.length; i += 1) {
        if (creados[i].classList.contains(clase)) {
          return creados[i];
        }
      }
    }
    return null;
  },
  addEventListener: function (tipo, oyente) {
    if (!oyentesDocumento[tipo]) {
      oyentesDocumento[tipo] = [];
    }
    oyentesDocumento[tipo].push(oyente);
  }
};

documento.documentElement = new Elemento("html");
documento.documentElement.requestFullscreen = function () {
  llamadasRequest += 1;
  documento.fullscreenElement = documento.documentElement;
  dispararDocumento("fullscreenchange");
  return Promise.resolve();
};
documento.exitFullscreen = function () {
  llamadasExit += 1;
  documento.fullscreenElement = null;
  dispararDocumento("fullscreenchange");
  return Promise.resolve();
};

documento.body = new Elemento("body");
documento.body.className = "modo-proyector";

const html = fs.readFileSync(RUTA_HTML, "utf8");
const ids = [];
const patron = /id="([^"]+)"/g;
let coincidencia = patron.exec(html);
while (coincidencia !== null) {
  if (ids.indexOf(coincidencia[1]) === -1) {
    ids.push(coincidencia[1]);
  }
  coincidencia = patron.exec(html);
}

ids.forEach(function (id) {
  const elemento = new Elemento("div");
  elemento.id = id;
  creados.push(elemento);
  documento.body.appendChild(elemento);
});

function datosConBrigadas(extra) {
  const suma = Number(extra) || 0;
  const avance = [
    { numero: 1, porcentaje: 80, sello: true },
    { numero: 2, porcentaje: 60, sello: false },
    { numero: 3, porcentaje: 90, sello: true },
    { numero: 4, porcentaje: 40, sello: false }
  ];
  return {
    juego_cerrado: false,
    brigadas: [
      {
        posicion: 1,
        nombre: "Brigada Alfa",
        total: 160 + suma,
        nivel: "solido",
        es_mia: false,
        avance: avance.slice()
      },
      {
        posicion: 2,
        nombre: "Brigada Beta",
        total: 150 + suma,
        nivel: "solido",
        es_mia: false,
        avance: avance.slice()
      },
      {
        posicion: 3,
        nombre: "Brigada Gamma",
        total: 140 + suma,
        nivel: "consolidacion",
        es_mia: false,
        avance: avance.slice()
      },
      {
        posicion: 4,
        nombre: "Brigada Delta",
        total: 110 + suma,
        nivel: "consolidacion",
        es_mia: false,
        avance: avance.slice()
      },
      {
        posicion: 5,
        nombre: "Brigada Mía",
        total: 95 + suma,
        nivel: "consolidacion",
        es_mia: true,
        avance: avance.slice()
      }
    ]
  };
}

function datosConPosiciones(posiciones, indiceMia, nombres) {
  const avance = [
    { numero: 1, porcentaje: 80, sello: true },
    { numero: 2, porcentaje: 60, sello: false },
    { numero: 3, porcentaje: 90, sello: true },
    { numero: 4, porcentaje: 40, sello: false }
  ];
  return {
    juego_cerrado: false,
    brigadas: posiciones.map(function (posicion, indice) {
      return {
        posicion: posicion,
        nombre:
          nombres && nombres[indice]
            ? nombres[indice]
            : "Brigada " + (indice + 1),
        total: 150 - indice * 5,
        nivel: "consolidacion",
        es_mia: indice === indiceMia,
        avance: avance.slice()
      };
    })
  };
}

let datosActuales = datosConBrigadas(0);
let sondeo = null;
let promesaSondeo = null;
const sandbox = {
  console: console,
  document: documento,
  setTimeout: setTimeout,
  clearTimeout: clearTimeout,
  Promise: Promise
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
sandbox.Cronicas = {
  api: {
    llamar: function () {
      return Promise.resolve(datosActuales);
    },
    iniciarSondeo: function (callback) {
      sondeo = callback;
      promesaSondeo = callback();
      return { detener: function () {} };
    }
  },
  sesion: {
    hayDeBrigada: function () {
      return true;
    }
  }
};

async function ejecutar() {
  vm.createContext(sandbox);
  vm.runInContext(
    fs.readFileSync(RUTA_PANTALLAS, "utf8"),
    sandbox,
    { filename: "pantallas-logica.js" }
  );
  vm.runInContext(
    fs.readFileSync(RUTA_RANKING, "utf8"),
    sandbox,
    { filename: "ranking.js" }
  );

  await promesaSondeo;
  await esperar(0);

  const tabla = documento.getElementById("tabla-general");
  const podio = documento.getElementById("podio-ranking");
  const botonVista = documento.getElementById("boton-proyector");
  const botonCompleta = documento.getElementById(
    "boton-pantalla-completa"
  );
  const estado = documento.getElementById("estado-ranking");

  console.log("Prueba de las dos vistas del ranking");
  console.log("-".repeat(60));

  const puestos = buscarPorClase(podio, "podio__puestos");
  const menciones = documento.getElementById("menciones-podio");
  const textoMenciones = textoDe(menciones);

  comprobar(
    "1.1 al arrancar manda el podio (tabla oculta)",
    tabla.hidden === true &&
      documento.body.classList.contains("modo-proyector")
  );
  comprobar(
    "1.2 podio con 3 columnas",
    Boolean(puestos) && puestos.children.length === 3,
    puestos ? "columnas=" + puestos.children.length : "sin puestos"
  );
  comprobar(
    "1.3 menciones con 4.º y 5.º puesto",
    Boolean(menciones) &&
      textoMenciones.indexOf("4.º puesto") !== -1 &&
      textoMenciones.indexOf("5.º puesto") !== -1,
    textoMenciones
  );
  comprobar(
    "1.4 botones Ver tabla general y Pantalla completa visibles",
    botonVista.textContent === "Ver tabla general" &&
      botonVista.hidden === false &&
      botonCompleta.textContent === "Pantalla completa" &&
      botonCompleta.hidden === false
  );
  comprobar(
    "1.5 no se pide pantalla completa al arrancar",
    llamadasRequest === 0,
    "request=" + llamadasRequest
  );

  botonVista.dispatch("click");
  comprobar(
    "2.1 Ver tabla general muestra la tabla",
    tabla.hidden === false
  );
  comprobar(
    "2.2 podio y menciones ocultos en tabla",
    podio.hidden === true && menciones.hidden === true
  );
  comprobar(
    "2.3 botón Pantalla completa oculto en tabla",
    botonCompleta.hidden === true
  );
  comprobar(
    "2.4 único botón visible: Ver podio",
    botonVista.textContent === "Ver podio" &&
      botonVista.hidden === false &&
      botonCompleta.hidden === true
  );
  comprobar(
    "2.5 Ver tabla general no pide pantalla completa",
    llamadasRequest === 0,
    "request=" + llamadasRequest
  );

  botonVista.dispatch("click");
  comprobar(
    "3.1 Ver podio regresa al podio",
    tabla.hidden === true &&
      podio.hidden === false &&
      menciones.hidden === false &&
      botonVista.textContent === "Ver tabla general"
  );
  comprobar(
    "3.2 regresar al podio no pide pantalla completa",
    llamadasRequest === 0,
    "request=" + llamadasRequest
  );

  const antesRequest = llamadasRequest;
  botonCompleta.dispatch("click");
  comprobar(
    "4.1 Pantalla completa pide una sola vez",
    llamadasRequest === antesRequest + 1,
    "request=" + llamadasRequest
  );
  comprobar(
    "4.2 Pantalla completa no cambia la vista",
    tabla.hidden === true && podio.hidden === false
  );
  comprobar(
    "4.3 rótulo Salir de pantalla completa",
    botonCompleta.textContent ===
      "Salir de pantalla completa"
  );

  const antesExit = llamadasExit;
  botonVista.dispatch("click");
  comprobar(
    "5.1 al pasar a tabla se sale de pantalla completa",
    llamadasExit === antesExit + 1,
    "exit=" + llamadasExit
  );
  comprobar(
    "5.2 la vista pasa a tabla",
    tabla.hidden === false && podio.hidden === true
  );
  comprobar(
    "5.3 documento fuera de pantalla completa",
    documento.fullscreenElement === null
  );

  datosActuales = datosConBrigadas(5);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  comprobar(
    "6.1 el repintado conserva la vista tabla",
    tabla.hidden === false &&
      botonVista.textContent === "Ver podio"
  );
  comprobar(
    "6.2 un solo oyente por botón tras el repintado",
    botonVista.contarOyentes("click") === 1 &&
      botonCompleta.contarOyentes("click") === 1,
    "vista=" +
      botonVista.contarOyentes("click") +
      " completa=" +
      botonCompleta.contarOyentes("click")
  );
  botonVista.dispatch("click");
  const antes6 = llamadasRequest;
  botonCompleta.dispatch("click");
  comprobar(
    "6.3 un clic, una sola llamada a pantalla completa",
    llamadasRequest === antes6 + 1 && tabla.hidden === true,
    "request=" + llamadasRequest
  );

  datosActuales = { juego_cerrado: false, brigadas: [] };
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  comprobar(
    "7.1 sin brigadas: mensaje en podio y tabla oculta",
    textoDe(estado).indexOf(
      "Aún no hay brigadas en el ranking."
    ) !== -1 &&
      estado.classList.contains("oculto") === false &&
      tabla.hidden === true &&
      podio.hidden === false
  );
  botonVista.dispatch("click");
  comprobar(
    "7.2 sin brigadas: mensaje en tabla y sin tabla vacía",
    textoDe(estado).indexOf(
      "Aún no hay brigadas en el ranking."
    ) !== -1 &&
      tabla.hidden === true &&
      podio.hidden === true
  );

  // Casos 8: menciones honrosas solo de 4.º y 5.º
  botonVista.dispatch("click");

  datosActuales = datosConPosiciones([1, 1, 1, 1, 5, 6], -1);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  const menciones81 = documento.getElementById("menciones-podio");
  const texto81 = textoDe(menciones81);
  comprobar(
    "8.1 empate en 1.º fuera del podio no entra en menciones",
    Boolean(menciones81) &&
      texto81.indexOf("5.º puesto") !== -1 &&
      texto81.indexOf("1.º puesto") === -1,
    texto81
  );

  datosActuales = datosConPosiciones([1, 2, 3, 4, 5, 6], -1);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  const texto82 = textoDe(
    documento.getElementById("menciones-podio")
  );
  comprobar(
    "8.2 solo menciones de 4.º y 5.º (sin 6.º)",
    texto82.indexOf("4.º puesto") !== -1 &&
      texto82.indexOf("5.º puesto") !== -1 &&
      texto82.indexOf("6.º puesto") === -1 &&
      documento.getElementById("propia-podio") === null,
    texto82
  );

  datosActuales = datosConPosiciones([1, 1, 1, 1, 1], -1);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  comprobar(
    "8.3 sin puestos 4 o 5 no hay bloque ni título",
    documento.getElementById("menciones-podio") === null &&
      textoDe(documento.getElementById("podio-ranking"))
        .indexOf("Menciones honrosas") === -1
  );

  datosActuales = datosConPosiciones([1, 2, 3, 4, 5, 6], 5);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  const propia84 = documento.getElementById("propia-podio");
  comprobar(
    "8.4 brigada propia en puesto 6 muestra su línea",
    Boolean(propia84) &&
      textoDe(propia84).indexOf("Tu brigada: puesto 6") !== -1,
    textoDe(propia84)
  );

  datosActuales = datosConPosiciones([1, 1, 1, 1, 5, 6], 3);
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  comprobar(
    "8.5 brigada propia empatada en 1.º fuera del podio sin línea",
    documento.getElementById("propia-podio") === null
  );

  datosActuales = datosConPosiciones(
    [1, 2, 3, 4, 4, 6],
    -1,
    ["Brigada 1", "Brigada 2", "Brigada 3", "A", "B", "Brigada 6"]
  );
  promesaSondeo = sondeo();
  await promesaSondeo;
  await esperar(0);
  const texto86 = textoDe(
    documento.getElementById("menciones-podio")
  );
  comprobar(
    "8.6 empate en 4.º se junta en una línea",
    texto86.indexOf("4.º puesto: A y B") !== -1,
    texto86
  );

  console.log("-".repeat(60));
  console.log(
    "Resumen: " +
      pasadas +
      " correctas, " +
      fallidas +
      " fallidas."
  );
  process.exitCode = fallidas === 0 ? 0 : 1;
}

ejecutar().catch(function (error) {
  console.error("Error inesperado en la prueba:", error);
  process.exitCode = 1;
});
