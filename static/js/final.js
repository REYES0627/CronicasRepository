(function () {
  "use strict";

  var NS_SVG = "http://www.w3.org/2000/svg";

  var INSIGNIAS = [
    { numero: 1, nombre: "Lector de fuentes" },
    { numero: 2, nombre: "Guardián del tiempo" },
    { numero: 3, nombre: "Voz de la resistencia" },
    { numero: 4, nombre: "Arquitecto de la historia" }
  ];

  var firmaAnterior = null;
  var primeraVez = true;
  var sondeo = null;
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
    elementos.avisos.textContent = "Reconectando con el archivo…";
    elementos.avisos.classList.remove("oculto");
  }

  function ocultarAviso() {
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function mostrarErrorFinal(mensaje) {
    ocultarAviso();
    elementos.contenido.textContent = "";
    elementos.contenido.appendChild(crear("p", null, mensaje));
    var enlace = crear("a", null, "Volver a misiones");
    enlace.href = "misiones.html";
    elementos.contenido.appendChild(enlace);
  }

  function tieneSello(misiones, numero) {
    var lista = Array.isArray(misiones) ? misiones : [];
    for (var i = 0; i < lista.length; i += 1) {
      if (Number(lista[i].numero) === numero) {
        return lista[i].sello === true;
      }
    }
    return false;
  }

  function crearMedalla() {
    var svg = document.createElementNS(NS_SVG, "svg");
    svg.setAttribute("viewBox", "0 0 48 48");
    svg.setAttribute("width", "48");
    svg.setAttribute("height", "48");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "medalla-insignia");

    var cintaIzquierda = document.createElementNS(NS_SVG, "path");
    cintaIzquierda.setAttribute("d", "M17 4h5l2 12h-5z");
    cintaIzquierda.setAttribute("fill", "currentColor");
    cintaIzquierda.setAttribute("opacity", "0.55");
    svg.appendChild(cintaIzquierda);

    var cintaDerecha = document.createElementNS(NS_SVG, "path");
    cintaDerecha.setAttribute("d", "M31 4h-5l-2 12h5z");
    cintaDerecha.setAttribute("fill", "currentColor");
    cintaDerecha.setAttribute("opacity", "0.55");
    svg.appendChild(cintaDerecha);

    var anillo = document.createElementNS(NS_SVG, "circle");
    anillo.setAttribute("cx", "24");
    anillo.setAttribute("cy", "29");
    anillo.setAttribute("r", "13");
    anillo.setAttribute("fill", "none");
    anillo.setAttribute("stroke", "currentColor");
    anillo.setAttribute("stroke-width", "2.5");
    svg.appendChild(anillo);

    var estrella = document.createElementNS(NS_SVG, "path");
    estrella.setAttribute(
      "d",
      "M24 19l2.6 5.3 5.8.8-4.2 4.1 1 5.8-5.2-2.7-" +
        "5.2 2.7 1-5.8-4.2-4.1 5.8-.8z"
    );
    estrella.setAttribute("fill", "currentColor");
    svg.appendChild(estrella);

    return svg;
  }

  function crearInsignia(definicion, misiones) {
    var conseguida = tieneSello(misiones, definicion.numero);
    var articulo = crear(
      "article",
      "insignia-mision mision-" +
        definicion.numero +
        (conseguida
          ? " insignia-mision--lograda"
          : " insignia-mision--pendiente")
    );
    articulo.appendChild(crearMedalla());
    articulo.appendChild(
      crear("h3", "insignia-mision__nombre", definicion.nombre)
    );
    if (!conseguida) {
      articulo.appendChild(
        crear("p", "insignia-mision__estado", "Por conseguir")
      );
    }
    return articulo;
  }

  function crearTarjetaMision(mision) {
    var tarjeta = crear("article", "documento");
    tarjeta.appendChild(
      crear(
        "h3",
        null,
        Cronicas.pantallas.textoMision(mision)
      )
    );
    tarjeta.appendChild(
      crear(
        "p",
        null,
        "Puntos: " +
          mision.puntos +
          " de " +
          mision.puntaje_max
      )
    );

    var barra = crear("div", "barra-archivo");
    barra.setAttribute("role", "progressbar");
    barra.setAttribute("aria-valuemin", "0");
    barra.setAttribute("aria-valuemax", "100");
    barra.setAttribute("aria-valuenow", String(mision.porcentaje));
    barra.setAttribute(
      "aria-label",
      "Archivo restaurado de la misión " + mision.numero
    );
    var relleno = crear("div", "barra-archivo__relleno");
    relleno.style.width = mision.porcentaje + "%";
    barra.appendChild(relleno);
    tarjeta.appendChild(barra);

    tarjeta.appendChild(
      crear(
        "p",
        "texto-porcentaje",
        "Archivo restaurado: " + mision.porcentaje + " %"
      )
    );

    tarjeta.appendChild(
      crear(
        "span",
        mision.sello === true
          ? "sello-mision"
          : "sello-mision--vacio",
        Cronicas.pantallas.etiquetaSello(mision.sello)
      )
    );

    return tarjeta;
  }

  function pintar(datos) {
    elementos.contenido.textContent = "";
    var estado = Cronicas.pantallas.estadoSombra(
      datos.sombra_estado
    );

    var heroe = crear("section", "final-heroe");
    if (estado.sombra) {
      var sombra = document.createElement("img");
      sombra.src = "img/sombra.svg";
      sombra.alt = "La Sombra, una silueta oscura sin rostro";
      sombra.className = estado.clase;
      heroe.appendChild(sombra);
    }
    if (estado.selloDorado) {
      var sello = document.createElement("img");
      sello.src = "img/sello-restaurado.svg";
      sello.alt = "Sello dorado de archivo restaurado";
      sello.className = "sello-restaurado";
      heroe.appendChild(sello);
    }

    heroe.appendChild(crear("h1", null, datos.titulo));
    heroe.appendChild(
      crear(
        "span",
        "insignia " +
          Cronicas.pantallas.claseNivel(datos.nivel),
        Cronicas.pantallas.etiquetaNivel(datos.nivel)
      )
    );
    heroe.appendChild(
      crear("p", "final-puntaje-etiqueta", "Puntaje total")
    );
    heroe.appendChild(
      crear("p", "final-puntaje", datos.total)
    );
    heroe.appendChild(
      crear("p", "mensaje-sombra", datos.sombra_texto)
    );
    elementos.contenido.appendChild(heroe);

    var expediente = crear("section", "documento");
    expediente.appendChild(
      crear("h2", null, "Expediente de " + datos.nombre)
    );
    expediente.appendChild(crear("p", null, datos.mensaje));
    elementos.contenido.appendChild(expediente);

    var seccionMisiones = crear("section", "final-avance");
    seccionMisiones.appendChild(
      crear("h2", null, "Avance por misión")
    );
    var rejilla = crear("div", "final-misiones");
    Cronicas.pantallas
      .ordenarPorNumero(datos.misiones || [])
      .forEach(function (mision) {
        rejilla.appendChild(crearTarjetaMision(mision));
      });
    seccionMisiones.appendChild(rejilla);
    elementos.contenido.appendChild(seccionMisiones);

    var seccionInsignias = crear("section", "final-insignias");
    seccionInsignias.appendChild(
      crear("h2", null, "Insignias del archivo")
    );
    var rejillaInsignias = crear(
      "div",
      "final-insignias__rejilla"
    );
    INSIGNIAS.forEach(function (definicion) {
      rejillaInsignias.appendChild(
        crearInsignia(definicion, datos.misiones)
      );
    });
    seccionInsignias.appendChild(rejillaInsignias);
    elementos.contenido.appendChild(seccionInsignias);

    elementos.contenido.appendChild(
      crear(
        "p",
        "final-reforzar",
        Cronicas.pantallas.textoReforzar(
          datos.mision_a_reforzar
        )
      )
    );

    var cierre = crear("section", "documento");
    cierre.appendChild(
      crear("p", "final-cierre", datos.mensaje_cierre)
    );
    cierre.appendChild(
      crear("p", "final-nota", datos.nota_nivel)
    );
    elementos.contenido.appendChild(cierre);

    var acciones = crear("div", "final-acciones");
    var enlaceRanking = crear(
      "a",
      "boton",
      "Ver el ranking de la clase"
    );
    enlaceRanking.href = "ranking.html";
    acciones.appendChild(enlaceRanking);
    elementos.contenido.appendChild(acciones);

    if (primeraVez) {
      primeraVez = false;
      elementos.contenido.focus();
    }
  }

  async function actualizar() {
    try {
      var datos = await Cronicas.api.llamar("/api/final");
      ocultarAviso();
      var nuevaFirma = Cronicas.pantallas.firma(datos);
      if (nuevaFirma !== firmaAnterior) {
        firmaAnterior = nuevaFirma;
        pintar(datos);
      }
    } catch (error) {
      if (
        error &&
        error.status === 403 &&
        error.mensaje === "El juego aún no ha terminado"
      ) {
        if (sondeo) {
          sondeo.detener();
        }
        window.location.replace("misiones.html");
        return;
      }
      if (
        error &&
        (error.status === 403 || error.status === 404)
      ) {
        mostrarErrorFinal(error.mensaje);
        if (sondeo) {
          sondeo.detener();
        }
        return;
      }
      mostrarReconectando();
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
    if (!Cronicas.sesion.requerir()) {
      return;
    }

    elementos.avisos = document.getElementById("avisos");
    elementos.contenido = document.getElementById(
      "contenido-final"
    );
    elementos.botonSalir = document.getElementById(
      "boton-salir"
    );

    if (!elementos.avisos || !elementos.contenido) {
      return;
    }

    if (elementos.botonSalir) {
      elementos.botonSalir.addEventListener("click", function () {
        Cronicas.sesion.cerrar();
        window.location.href = "index.html";
      });
    }

    sondeo = Cronicas.api.iniciarSondeo(actualizar, 5000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
