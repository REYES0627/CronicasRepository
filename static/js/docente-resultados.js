(function () {
  "use strict";

  var RUTA = "/api/docente/resultados";
  var L = null;
  var firmaAnterior = null;
  var candado = false;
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

  function ocultarAviso() {
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function mostrarAvisoConReintento(mensaje) {
    elementos.avisos.textContent = "";
    elementos.avisos.appendChild(
      document.createTextNode(mensaje + " ")
    );
    var boton = crear("button", "boton", "Reintentar");
    boton.type = "button";
    boton.addEventListener("click", function () {
      ocultarAviso();
      actualizar(false);
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
    boton.focus();
  }

  function numero(valor) {
    var numeroValor = Number(valor);
    return isFinite(numeroValor) ? numeroValor : 0;
  }

  function crearFila(brigada) {
    var fila = document.createElement("tr");

    fila.appendChild(crear("td", null, brigada.posicion));
    fila.appendChild(crear("td", null, brigada.nombre));
    fila.appendChild(
      crear("td", "celda-codigo", brigada.codigo)
    );
    fila.appendChild(
      crear("td", "celda-numero", brigada.puntos_base)
    );
    fila.appendChild(
      crear(
        "td",
        "celda-numero",
        L.formatoPuntos(brigada.puntos_ajustes)
      )
    );
    fila.appendChild(
      crear(
        "td",
        "celda-numero celda-total",
        brigada.total
      )
    );

    var celdaNivel = document.createElement("td");
    celdaNivel.appendChild(
      crear(
        "span",
        "insignia " +
          Cronicas.pantallas.claseNivel(brigada.nivel),
        Cronicas.pantallas.etiquetaNivel(brigada.nivel)
      )
    );
    fila.appendChild(celdaNivel);

    fila.appendChild(
      crear("td", "celda-numero", brigada.puntos_mision4)
    );

    var celdaAvance = document.createElement("td");
    var misiones = Cronicas.pantallas.ordenarPorNumero(
      brigada.misiones
    );
    misiones.forEach(function (mision) {
      var clase = "chip-avance";
      if (mision.sello === true) {
        clase += " chip-avance--sello";
      }
      celdaAvance.appendChild(
        crear(
          "span",
          clase,
          Cronicas.pantallas.textoAvance(mision)
        )
      );
    });
    fila.appendChild(celdaAvance);

    return fila;
  }

  function pintar(datos) {
    var cerrado = datos.juego_cerrado === true;
    elementos.estadoJuego.textContent = L.textoEstadoJuego(cerrado);

    var conteo = datos.conteo_niveles || {};
    elementos.solido.textContent = numero(conteo.solido);
    elementos.consolidacion.textContent = numero(
      conteo.consolidacion
    );
    elementos.reforzar.textContent = numero(
      conteo.por_reforzar
    );
    elementos.rejilla.setAttribute(
      "aria-label",
      L.textoConteoNiveles(conteo)
    );

    var brigadas = Array.isArray(datos.brigadas)
      ? datos.brigadas
      : [];
    elementos.cuerpo.textContent = "";

    if (brigadas.length === 0) {
      elementos.tabla.classList.add("oculto");
      elementos.estado.textContent = "Aún no hay brigadas.";
      elementos.estado.classList.remove("oculto");
      return;
    }

    elementos.tabla.classList.remove("oculto");
    elementos.estado.classList.add("oculto");
    brigadas.forEach(function (brigada) {
      elementos.cuerpo.appendChild(crearFila(brigada));
    });
  }

  function actualizar(anunciar) {
    if (candado) {
      return;
    }
    candado = true;
    elementos.botonActualizar.disabled = true;

    Cronicas.docente.llamar(RUTA)
      .then(function (datos) {
        ocultarAviso();
        var firma = L.firma(datos);
        if (firmaAnterior === null || firma !== firmaAnterior) {
          firmaAnterior = firma;
          pintar(datos);
        }
        if (anunciar) {
          Cronicas.docente.anunciar("Resultados actualizados");
        }
      })
      .catch(function (error) {
        if (!error || error.status !== 401) {
          mostrarAvisoConReintento(
            error && error.mensaje
              ? error.mensaje
              : "No se pudieron cargar los resultados."
          );
        }
      })
      .then(function () {
        candado = false;
        elementos.botonActualizar.disabled = false;
      });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.gestionLogica ||
      !Cronicas.pantallas
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    L = Cronicas.gestionLogica;

    elementos.avisos = document.getElementById("avisos");
    elementos.estadoJuego = document.getElementById(
      "estado-juego-resultados"
    );
    elementos.rejilla = document.getElementById(
      "conteo-niveles"
    );
    elementos.solido = document.getElementById("conteo-solido");
    elementos.consolidacion = document.getElementById(
      "conteo-consolidacion"
    );
    elementos.reforzar = document.getElementById(
      "conteo-reforzar"
    );
    elementos.cuerpo = document.getElementById(
      "cuerpo-resultados"
    );
    elementos.estado = document.getElementById(
      "estado-resultados"
    );
    elementos.tabla = document.querySelector(".tabla-resultados");
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );
    elementos.botonImprimir = document.getElementById(
      "boton-imprimir"
    );

    if (
      !elementos.avisos ||
      !elementos.estadoJuego ||
      !elementos.rejilla ||
      !elementos.solido ||
      !elementos.consolidacion ||
      !elementos.reforzar ||
      !elementos.cuerpo ||
      !elementos.estado ||
      !elementos.tabla ||
      !elementos.botonActualizar ||
      !elementos.botonImprimir
    ) {
      return;
    }

    elementos.avisos.tabIndex = -1;

    Cronicas.docente.pintarNavegacion("resultados.html");

    elementos.botonActualizar.addEventListener("click", function () {
      actualizar(true);
    });
    elementos.botonImprimir.addEventListener("click", function () {
      window.print();
    });

    actualizar(false);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
