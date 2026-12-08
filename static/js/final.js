(function () {
  "use strict";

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
