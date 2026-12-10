(function () {
  "use strict";

  var firmaAnterior = null;
  var juegoCerradoAnterior = false;
  var posicionAnterior = null;
  var avisoActual = "ninguno";
  var modoProyector = false;
  var pantallaCompletaActiva = false;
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
      elementos.contenedor.classList.add("oculto");
      pintarPodio([]);
      return;
    }

    brigadas.forEach(function (brigada) {
      elementos.cuerpo.appendChild(crearFila(brigada));
    });
    elementos.estado.classList.add("oculto");
    elementos.contenedor.classList.remove("oculto");
    pintarPodio(brigadas);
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

  function pintarPodio(brigadas) {
    if (!elementos.podio) {
      return;
    }
    elementos.podio.textContent = "";
    var lista = Array.isArray(brigadas) ? brigadas : [];
    var primeras = lista.slice(0, 3);
    if (primeras.length === 0) {
      return;
    }

    var puestos = crear("div", "podio__puestos");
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

  function aplicarModoProyector(activar) {
    modoProyector = activar;
    document.body.classList.toggle("modo-proyector", activar);

    if (elementos.botonProyector) {
      elementos.botonProyector.textContent = activar
        ? "Salir del proyector"
        : "Modo proyector";
      elementos.botonProyector.setAttribute(
        "aria-pressed",
        activar ? "true" : "false"
      );
    }

    if (elementos.podio) {
      elementos.podio.classList.toggle("oculto", !activar);
      if (activar) {
        pintarPodio(ultimasBrigadas);
      }
    }

    if (activar) {
      pedirPantallaCompleta();
    } else {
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
    elementos.contenedor = document.querySelector(
      ".tabla-contenedor"
    );
    elementos.cuerpo = document.getElementById(
      "cuerpo-ranking"
    );
    elementos.estado = document.getElementById(
      "estado-ranking"
    );
    elementos.podio = document.getElementById("podio-ranking");
    elementos.botonProyector = document.getElementById(
      "boton-proyector"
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

    if (elementos.botonProyector) {
      elementos.botonProyector.addEventListener(
        "click",
        function () {
          aplicarModoProyector(!modoProyector);
        }
      );
    }

    document.addEventListener("keydown", function (evento) {
      if (evento.key === "Escape" && modoProyector) {
        aplicarModoProyector(false);
      }
    });

    document.addEventListener("fullscreenchange", function () {
      if (document.fullscreenElement) {
        pantallaCompletaActiva = true;
        return;
      }
      if (pantallaCompletaActiva && modoProyector) {
        pantallaCompletaActiva = false;
        aplicarModoProyector(false);
        return;
      }
      pantallaCompletaActiva = false;
    });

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
