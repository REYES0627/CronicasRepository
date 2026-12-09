(function () {
  "use strict";

  var RUTA_PENDIENTES = "/api/docente/pendientes";
  var firmaAnterior = null;
  var rutaAnterior = null;
  var totalAnterior = null;
  var candado = false;
  var refrescoPendiente = false;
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

  function mostrarAviso(mensaje) {
    elementos.avisos.textContent = mensaje;
    elementos.avisos.classList.remove("oculto");
  }

  function mostrarReconectando() {
    mostrarAviso("Reconectando con el archivo…");
  }

  function pintar(datos) {
    var pendientes = Array.isArray(datos.pendientes)
      ? datos.pendientes
      : [];
    elementos.lista.textContent = "";

    if (pendientes.length === 0) {
      elementos.estado.textContent =
        "No hay respuestas por calificar en este momento.";
      elementos.estado.classList.remove("oculto");
      return;
    }

    elementos.estado.classList.add("oculto");
    pendientes.forEach(function (pendiente) {
      var item = document.createElement("li");
      var enlace = crear("a", "fila-pendiente");
      enlace.href =
        "calificar.html?id=" +
        encodeURIComponent(pendiente.respuesta_id);

      enlace.appendChild(
        crear(
          "span",
          "fila-pendiente__titulo",
          pendiente.brigada
        )
      );

      var meta = crear("span", "fila-pendiente__meta");
      meta.appendChild(
        crear(
          "span",
          null,
          "Misión " +
            pendiente.mision +
            " · Reto " +
            pendiente.reto_orden
        )
      );
      var claseInsignia =
        "insignia " +
        (Number(pendiente.version) > 1
          ? "insignia--corregir"
          : "insignia--enviada");
      meta.appendChild(
        crear(
          "span",
          claseInsignia,
          Cronicas.calificacionLogica.etiquetaEnvio(
            pendiente.version
          )
        )
      );
      meta.appendChild(
        crear(
          "span",
          null,
          "Enviada: " +
            Cronicas.calificacionLogica.formatearFechaHora(
              pendiente.creada_en
            )
        )
      );
      enlace.appendChild(meta);

      enlace.appendChild(
        crear(
          "p",
          "fila-pendiente__enunciado",
          Cronicas.calificacionLogica.resumir(
            pendiente.enunciado,
            140
          )
        )
      );

      item.appendChild(enlace);
      elementos.lista.appendChild(item);
    });
  }

  async function actualizar() {
    if (candado) {
      refrescoPendiente = true;
      return;
    }
    candado = true;

    var ruta = Cronicas.calificacionLogica.construirConsulta(
      elementos.filtroMision.value,
      elementos.filtroBrigada.value
    );
    if (ruta.indexOf(RUTA_PENDIENTES) !== 0) {
      ruta = RUTA_PENDIENTES;
    }

    try {
      var datos = await Cronicas.docente.llamar(ruta);
      ocultarAviso();

      var clave =
        ruta + "|" + Cronicas.calificacionLogica.firma(datos);
      if (clave !== firmaAnterior) {
        firmaAnterior = clave;
        pintar(datos);
      }

      var total = Number(datos.total) || 0;
      elementos.resumen.textContent = "Por calificar: " + total;

      if (rutaAnterior === ruta && totalAnterior !== null) {
        var anuncio =
          Cronicas.calificacionLogica.anuncioPendientes(
            totalAnterior,
            total
          );
        if (anuncio) {
          Cronicas.docente.anunciar(anuncio);
        }
      }
      rutaAnterior = ruta;
      totalAnterior = total;
      document.title =
        Cronicas.calificacionLogica.tituloPagina(total);
    } catch (error) {
      if (!error || error.status !== 401) {
        mostrarReconectando();
      }
    } finally {
      candado = false;
      if (refrescoPendiente) {
        refrescoPendiente = false;
        actualizar();
      }
    }
  }

  function cargarBrigadas() {
    return Cronicas.docente
      .llamar("/api/docente/brigadas")
      .then(function (datos) {
        var brigadas = Array.isArray(datos) ? datos : [];
        elementos.filtroBrigada.textContent = "";
        var todas = document.createElement("option");
        todas.value = "";
        todas.textContent = "Todas";
        elementos.filtroBrigada.appendChild(todas);
        brigadas.forEach(function (brigada) {
          var opcion = document.createElement("option");
          opcion.value = brigada.id;
          opcion.textContent = brigada.nombre;
          elementos.filtroBrigada.appendChild(opcion);
        });
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return;
        }
        elementos.filtroBrigada.textContent = "";
        var todas = document.createElement("option");
        todas.value = "";
        todas.textContent = "Todas";
        elementos.filtroBrigada.appendChild(todas);
        mostrarAviso(
          "No se pudo cargar la lista de brigadas para filtrar."
        );
      });
  }

  function alCambiarFiltro() {
    firmaAnterior = null;
    rutaAnterior = null;
    totalAnterior = null;
    actualizar();
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.calificacionLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    elementos.avisos = document.getElementById("avisos");
    elementos.filtroMision = document.getElementById(
      "filtro-mision"
    );
    elementos.filtroBrigada = document.getElementById(
      "filtro-brigada"
    );
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );
    elementos.resumen = document.getElementById(
      "resumen-pendientes"
    );
    elementos.estado = document.getElementById(
      "estado-pendientes"
    );
    elementos.lista = document.getElementById(
      "lista-pendientes"
    );

    if (
      !elementos.avisos ||
      !elementos.filtroMision ||
      !elementos.filtroBrigada ||
      !elementos.botonActualizar ||
      !elementos.resumen ||
      !elementos.estado ||
      !elementos.lista
    ) {
      return;
    }

    Cronicas.docente.pintarNavegacion("pendientes.html");

    elementos.filtroMision.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.filtroBrigada.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.botonActualizar.addEventListener("click", function () {
      actualizar();
    });

    cargarBrigadas().then(function () {
      Cronicas.api.iniciarSondeo(actualizar, 5000);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
