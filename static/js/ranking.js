(function () {
  "use strict";

  var firmaAnterior = null;
  var juegoCerradoAnterior = false;
  var posicionAnterior = null;
  var avisoActual = "ninguno";
  var vista = "podio";
  var soportePantallaCompleta = false;
  var ultimasBrigadas = [];
  var elementos = {};

  function crear(etiqueta, clase, texto) {
    var elemento = document.createElement(etiqueta);
    if (clase) {
      elemento.className = clase;
    }
    if (texto !== undefined && texto !== null) {
      elemento.textContent = String(texto);
    }
    return elemento;
  }

  function mostrarReconectando() {
    if (juegoCerradoAnterior) {
      return;
    }
    elementos.avisos.textContent = "Reconectando con el archivo…";
    elementos.avisos.classList.remove("oculto");
  }

  function mostrarJuegoCerrado() {
    elementos.avisos.textContent =
      "El juego terminó. Estos son los resultados finales.";
    if (Cronicas.sesion.hayDeBrigada()) {
      elementos.avisos.appendChild(document.createTextNode(" "));
      var enlace = crear(
        "a",
        "boton-secundario",
        "Ver mi pantalla final"
      );
      enlace.href = "final.html";
      elementos.avisos.appendChild(enlace);
    }
    elementos.avisos.classList.remove("oculto");
  }

  function ocultarAviso() {
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function crearFila(brigada) {
    var fila = document.createElement("tr");
    if (brigada.es_mia === true) {
      fila.className = "fila-propia";
    }

    fila.appendChild(crear("td", null, brigada.posicion));

    var celdaNombre = crear("td");
    celdaNombre.textContent = brigada.nombre;
    if (brigada.es_mia === true) {
      celdaNombre.appendChild(
        document.createTextNode(" (tu brigada)")
      );
    }
    fila.appendChild(celdaNombre);

    fila.appendChild(crear("td", null, brigada.total));

    var celdaNivel = document.createElement("td");
    celdaNivel.appendChild(
      crear(
        "span",
        "insignia " + Cronicas.pantallas.claseNivel(brigada.nivel),
        Cronicas.pantallas.etiquetaNivel(brigada.nivel)
      )
    );
    fila.appendChild(celdaNivel);

    var celdaAvance = document.createElement("td");
    Cronicas.pantallas
      .ordenarPorNumero(brigada.avance)
      .forEach(function (avance) {
        var clase = "chip-avance";
        if (avance.sello === true) {
          clase += " chip-avance--sello";
        }
        celdaAvance.appendChild(
          crear(
            "span",
            clase,
            Cronicas.pantallas.textoAvance(avance)
          )
        );
      });
    fila.appendChild(celdaAvance);

    return fila;
  }

  function crearPuesto(brigada, lugar) {
    var puesto = crear(
      "div",
      "podio__puesto podio__puesto--" + lugar
    );
    var info = crear("div", "podio__info");

    var nombre = crear("p", "podio__nombre");
    nombre.textContent = brigada.nombre;
    if (brigada.es_mia === true) {
      nombre.appendChild(
        document.createTextNode(" (tu brigada)")
      );
    }
    info.appendChild(nombre);
    info.appendChild(crear("p", "podio__total", brigada.total));
    info.appendChild(
      crear(
        "span",
        "insignia " +
          Cronicas.pantallas.claseNivel(brigada.nivel),
        Cronicas.pantallas.etiquetaNivel(brigada.nivel)
      )
    );
    puesto.appendChild(info);

    var barra = crear("div", "podio__barra");
    barra.appendChild(
      crear("span", "podio__numero", brigada.posicion)
    );
    puesto.appendChild(barra);
    return puesto;
  }

  function unirNombres(nombres) {
    if (nombres.length === 1) {
      return nombres[0];
    }
    if (nombres.length === 2) {
      return nombres[0] + " y " + nombres[1];
    }
    return (
      nombres.slice(0, nombres.length - 1).join(", ") +
      " y " +
      nombres[nombres.length - 1]
    );
  }

  function crearMenciones(restantes) {
    var grupos = [];
    var porPosicion = {};

    restantes.forEach(function (brigada) {
      if (!brigada) {
        return;
      }
      var posicion = Number(brigada.posicion);
      if (!isFinite(posicion) || posicion < 1 || posicion > 5) {
        return;
      }
      if (
        !Object.prototype.hasOwnProperty.call(porPosicion, posicion)
      ) {
        porPosicion[posicion] = {
          posicion: posicion,
          valor: brigada.posicion,
          nombres: []
        };
        grupos.push(porPosicion[posicion]);
      }
      var nombre = String(brigada.nombre);
      if (brigada.es_mia === true) {
        nombre += " (tu brigada)";
      }
      porPosicion[posicion].nombres.push(nombre);
    });

    if (grupos.length === 0) {
      return null;
    }

    grupos.sort(function (a, b) {
      return a.posicion - b.posicion;
    });

    var bloque = crear("section", "menciones");
    bloque.id = "menciones-podio";
    bloque.appendChild(
      crear("h2", "menciones__titulo", "Menciones honrosas")
    );
    var lista = crear("ul", "menciones__lista");
    grupos.forEach(function (grupo) {
      lista.appendChild(
        crear(
          "li",
          "menciones__linea",
          grupo.valor +
            ".º puesto: " +
            unirNombres(grupo.nombres)
        )
      );
    });
    bloque.appendChild(lista);
    return bloque;
  }

  function crearLineaPropia(brigadas, primeras) {
    var propia = null;
    var indice = -1;
    for (var i = 0; i < brigadas.length; i += 1) {
      if (brigadas[i] && brigadas[i].es_mia === true) {
        propia = brigadas[i];
        indice = i;
        break;
      }
    }
    if (!propia) {
      return null;
    }

    var enPodio = indice < primeras.length;
    var posicion = Number(propia.posicion);
    var enMenciones =
      !enPodio &&
      isFinite(posicion) &&
      posicion >= 1 &&
      posicion <= 5;
    if (enPodio || enMenciones) {
      return null;
    }

    var linea = crear("p", "podio__propia");
    linea.id = "propia-podio";
    linea.textContent =
      "Tu brigada: puesto " +
      propia.posicion +
      " · " +
      propia.nombre;
    return linea;
  }

  function pintarPodio(brigadas) {
    if (!elementos.podio) {
      return;
    }
    elementos.podio.textContent = "";
    elementos.menciones = null;
    elementos.propia = null;
    var lista = Array.isArray(brigadas) ? brigadas : [];
    var primeras = lista.slice(0, 3);
    if (primeras.length === 0) {
      return;
    }

    var puestos = crear("div", "podio__puestos");
    if (primeras.length === 2) {
      puestos.className = "podio__puestos podio__puestos--2";
    } else if (primeras.length === 1) {
      puestos.className = "podio__puestos podio__puestos--1";
    }
    var orden = [];
    if (primeras.length > 1) {
      orden.push(1);
    }
    orden.push(0);
    if (primeras.length > 2) {
      orden.push(2);
    }
    orden.forEach(function (indice) {
      puestos.appendChild(
        crearPuesto(primeras[indice], indice + 1)
      );
    });
    elementos.podio.appendChild(puestos);

    var restantes = lista.slice(3);
    var menciones = crearMenciones(restantes);
    if (menciones) {
      elementos.podio.appendChild(menciones);
      elementos.menciones = menciones;
    }

    var lineaPropia = crearLineaPropia(lista, primeras);
    if (lineaPropia) {
      elementos.podio.appendChild(lineaPropia);
      elementos.propia = lineaPropia;
    }
  }

  function pintar(datos) {
    var brigadas = Array.isArray(datos.brigadas)
      ? datos.brigadas
      : [];
    ultimasBrigadas = brigadas;
    elementos.cuerpo.textContent = "";

    if (brigadas.length === 0) {
      elementos.estado.textContent =
        "Aún no hay brigadas en el ranking.";
      elementos.estado.classList.remove("oculto");
      pintarPodio([]);
      aplicarVista();
      return;
    }

    brigadas.forEach(function (brigada) {
      elementos.cuerpo.appendChild(crearFila(brigada));
    });
    elementos.estado.classList.add("oculto");
    pintarPodio(brigadas);
    aplicarVista();
  }

  function pedirPantallaCompleta() {
    try {
      var raiz = document.documentElement;
      if (!raiz || typeof raiz.requestFullscreen !== "function") {
        return;
      }
      var resultado = raiz.requestFullscreen();
      if (resultado && typeof resultado.catch === "function") {
        resultado.catch(function () {
          /* La pantalla completa es opcional. */
        });
      }
    } catch (error) {
      /* La pantalla completa es opcional. */
    }
  }

  function salirPantallaCompleta() {
    try {
      if (
        document.fullscreenElement &&
        typeof document.exitFullscreen === "function"
      ) {
        var resultado = document.exitFullscreen();
        if (resultado && typeof resultado.catch === "function") {
          resultado.catch(function () {
            /* La pantalla completa es opcional. */
          });
        }
      }
    } catch (error) {
      /* La pantalla completa es opcional. */
    }
  }

  function aplicarVista() {
    var enPodio = vista === "podio";
    var conBrigadas = ultimasBrigadas.length > 0;

    document.body.classList.toggle("modo-proyector", enPodio);

    if (elementos.contenedor) {
      elementos.contenedor.hidden = enPodio || !conBrigadas;
    }
    if (elementos.podio) {
      elementos.podio.hidden = !enPodio;
    }
    if (elementos.menciones) {
      elementos.menciones.hidden = !enPodio;
    }
    if (elementos.propia) {
      elementos.propia.hidden = !enPodio;
    }

    if (elementos.botonVista) {
      elementos.botonVista.textContent = enPodio
        ? "Ver tabla general"
        : "Ver podio";
    }

    if (elementos.botonPantallaCompleta) {
      var activa = Boolean(document.fullscreenElement);
      elementos.botonPantallaCompleta.textContent = activa
        ? "Salir de pantalla completa"
        : "Pantalla completa";
      elementos.botonPantallaCompleta.hidden =
        !(enPodio && soportePantallaCompleta);
    }

    if (!enPodio) {
      salirPantallaCompleta();
    }
  }

  async function actualizar() {
    try {
      var datos = await Cronicas.api.llamar("/api/ranking", {
        rol: "publico",
        conCodigo: true
      });

      var nuevaFirma = Cronicas.pantallas.firma(datos);
      if (nuevaFirma !== firmaAnterior) {
        firmaAnterior = nuevaFirma;
        pintar(datos);
      }

      juegoCerradoAnterior = datos.juego_cerrado === true;
      if (juegoCerradoAnterior) {
        if (avisoActual !== "cerrado") {
          mostrarJuegoCerrado();
          avisoActual = "cerrado";
        }
      } else if (avisoActual !== "ninguno") {
        ocultarAviso();
        avisoActual = "ninguno";
      }

      var actual = Cronicas.pantallas.posicionPropia(
        datos.brigadas
      );
      var anuncio = Cronicas.pantallas.anuncioPosicion(
        posicionAnterior,
        actual
      );
      if (anuncio) {
        elementos.anuncios.textContent = anuncio;
      }
      posicionAnterior = actual;
    } catch (error) {
      if (!juegoCerradoAnterior && avisoActual !== "reconectando") {
        mostrarReconectando();
        avisoActual = "reconectando";
      }
    }
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.sesion ||
      !Cronicas.api ||
      !Cronicas.pantallas
    ) {
      return;
    }

    elementos.enlaceVolver = document.getElementById(
      "enlace-volver"
    );
    elementos.avisos = document.getElementById("avisos");
    elementos.anuncios = document.getElementById("anuncios");
    elementos.contenedor = document.getElementById(
      "tabla-general"
    );
    elementos.cuerpo = document.getElementById(
      "cuerpo-ranking"
    );
    elementos.estado = document.getElementById(
      "estado-ranking"
    );
    elementos.podio = document.getElementById("podio-ranking");
    elementos.botonVista = document.getElementById(
      "boton-proyector"
    );
    elementos.botonPantallaCompleta = document.getElementById(
      "boton-pantalla-completa"
    );

    if (
      !elementos.enlaceVolver ||
      !elementos.avisos ||
      !elementos.anuncios ||
      !elementos.contenedor ||
      !elementos.cuerpo ||
      !elementos.estado
    ) {
      return;
    }

    soportePantallaCompleta = Boolean(
      document.documentElement &&
        typeof document.documentElement.requestFullscreen ===
          "function"
    );

    if (elementos.botonVista) {
      elementos.botonVista.addEventListener("click", function () {
        vista = vista === "podio" ? "tabla" : "podio";
        aplicarVista();
      });
    }

    if (elementos.botonPantallaCompleta) {
      elementos.botonPantallaCompleta.addEventListener(
        "click",
        function () {
          if (document.fullscreenElement) {
            salirPantallaCompleta();
          } else {
            pedirPantallaCompleta();
          }
          aplicarVista();
        }
      );
    }

    document.addEventListener("fullscreenchange", aplicarVista);

    aplicarVista();

    if (Cronicas.sesion.hayDeBrigada()) {
      elementos.enlaceVolver.textContent = "← Misiones";
      elementos.enlaceVolver.href = "misiones.html";
    } else {
      elementos.enlaceVolver.textContent = "← Inicio";
      elementos.enlaceVolver.href = "index.html";
    }

    Cronicas.api.iniciarSondeo(actualizar, 5000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
