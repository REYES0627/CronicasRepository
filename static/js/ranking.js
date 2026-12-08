(function () {
  "use strict";

  var firmaAnterior = null;
  var juegoCerradoAnterior = false;
  var posicionAnterior = null;
  var avisoActual = "ninguno";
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
    elementos.cuerpo.textContent = "";

    if (brigadas.length === 0) {
      elementos.estado.textContent =
        "Aún no hay brigadas en el ranking.";
      elementos.estado.classList.remove("oculto");
      elementos.contenedor.classList.add("oculto");
      return;
    }

    brigadas.forEach(function (brigada) {
      elementos.cuerpo.appendChild(crearFila(brigada));
    });
    elementos.estado.classList.add("oculto");
    elementos.contenedor.classList.remove("oculto");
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
