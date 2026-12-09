(function () {
  "use strict";

  var L = null;
  var elementos = {};
  var desplazamientoActual = 0;
  var cargando = false;
  var recargaPendiente = false;
  var totalActual = 0;
  var limiteActual = 20;
  var tipoAviso = null;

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
    tipoAviso = null;
  }

  function mostrarAvisoSimple(mensaje, tipo) {
    elementos.avisos.textContent = mensaje;
    elementos.avisos.classList.remove("oculto");
    tipoAviso = tipo || "pagina";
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
      cargar();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
    tipoAviso = "pagina";
    boton.focus();
  }

  function limpiarAvisoPagina() {
    if (tipoAviso === "pagina") {
      ocultarAviso();
    }
  }

  function llenarBrigadas(datos) {
    var brigadas = Array.isArray(datos) ? datos : [];
    var valorAnterior = elementos.brigada.value;
    elementos.brigada.textContent = "";

    var todas = document.createElement("option");
    todas.value = "";
    todas.textContent = "Todas";
    elementos.brigada.appendChild(todas);

    brigadas.forEach(function (brigada) {
      var opcion = document.createElement("option");
      opcion.value = brigada.id;
      opcion.textContent = brigada.nombre;
      elementos.brigada.appendChild(opcion);
    });

    if (valorAnterior) {
      elementos.brigada.value = valorAnterior;
      if (elementos.brigada.value !== valorAnterior) {
        elementos.brigada.value = "";
      }
    }
  }

  function cargarBrigadas() {
    return Cronicas.docente.llamar("/api/docente/brigadas")
      .then(function (datos) {
        llenarBrigadas(datos);
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return;
        }
        llenarBrigadas([]);
        mostrarAvisoSimple(
          "No se pudo cargar la lista de brigadas para filtrar.",
          "brigadas"
        );
      });
  }

  function pintarFila(item) {
    var enlace = crear(
      "a",
      "fila-pendiente fila-respuesta"
    );
    enlace.href =
      "calificar.html?id=" +
      encodeURIComponent(item.respuesta_id);

    enlace.appendChild(
      crear("span", "fila-pendiente__titulo", item.brigada)
    );

    var meta = crear("span", "fila-pendiente__meta");
    meta.appendChild(
      crear(
        "span",
        null,
        "Misión " +
          item.mision +
          " · Reto " +
          item.reto_orden
      )
    );
    meta.appendChild(
      crear("span", null, L.etiquetaVersion(item))
    );
    meta.appendChild(
      crear(
        "span",
        "insignia " +
          Cronicas.calificacionLogica.claseEstadoRespuesta(
            item.estado
          ),
        Cronicas.calificacionLogica.etiquetaEstadoRespuesta(
          item.estado
        )
      )
    );
    meta.appendChild(
      crear(
        "span",
        null,
        L.textoPuntos(item.puntos, item.puntos_max)
      )
    );
    meta.appendChild(
      crear(
        "span",
        null,
        "Enviada: " +
          Cronicas.calificacionLogica.formatearFechaHora(
            item.creada_en
          )
      )
    );

    if (item.es_ultima_version === false) {
      enlace.className += " fila-respuesta--anterior";
      meta.appendChild(
        crear(
          "span",
          "fila-respuesta__anterior",
          "Versión anterior"
        )
      );
    }

    enlace.appendChild(meta);
    enlace.appendChild(
      crear(
        "p",
        "fila-pendiente__enunciado",
        Cronicas.calificacionLogica.resumir(
          item.enunciado,
          140
        )
      )
    );

    var itemLista = document.createElement("li");
    itemLista.appendChild(enlace);
    return itemLista;
  }

  function pintar(datos) {
    var respuestas = Array.isArray(datos.respuestas)
      ? datos.respuestas
      : [];

    totalActual = Number(datos.total) || 0;
    limiteActual = Number(datos.limite) || L.LIMITE_PAGINA;

    elementos.resumen.textContent = L.textoRango(
      totalActual,
      limiteActual,
      desplazamientoActual
    );

    elementos.lista.textContent = "";
    if (respuestas.length === 0) {
      elementos.estado.textContent =
        "No hay respuestas con estos filtros.";
      elementos.estado.classList.remove("oculto");
    } else {
      elementos.estado.classList.add("oculto");
      respuestas.forEach(function (item) {
        elementos.lista.appendChild(pintarFila(item));
      });
    }

    elementos.botonAnterior.disabled = !L.hayAnterior(
      desplazamientoActual
    );
    elementos.botonSiguiente.disabled = !L.haySiguiente(
      totalActual,
      limiteActual,
      desplazamientoActual
    );
  }

  function filtrosActuales() {
    return {
      mision: elementos.mision.value,
      brigadaId: elementos.brigada.value,
      estado: elementos.estadoFiltro.value,
      soloUltimas: !elementos.ultimas.checked,
      limite: L.LIMITE_PAGINA,
      desplazamiento: desplazamientoActual
    };
  }

  function cargar() {
    if (cargando) {
      recargaPendiente = true;
      return Promise.resolve(false);
    }
    cargando = true;

    var ruta = L.construirConsultaRespuestas(
      filtrosActuales()
    );
    var corregirDesplazamiento = false;

    return Cronicas.docente.llamar(ruta)
      .then(function (datos) {
        limpiarAvisoPagina();
        var total = Number(datos.total) || 0;
        if (
          desplazamientoActual > 0 &&
          desplazamientoActual >= total
        ) {
          desplazamientoActual = 0;
          corregirDesplazamiento = true;
        } else {
          pintar(datos);
        }
        return true;
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return false;
        }
        if (error && error.status === 422) {
          mostrarAvisoSimple(
            error.mensaje ||
              "Revisa los filtros que elegiste.",
            "pagina"
          );
        } else {
          mostrarAvisoConReintento(
            error && error.mensaje
              ? error.mensaje
              : "No se pudieron cargar las respuestas."
          );
        }
        return false;
      })
      .then(function (resultado) {
        cargando = false;
        if (corregirDesplazamiento) {
          recargaPendiente = false;
          return cargar();
        }
        if (recargaPendiente) {
          recargaPendiente = false;
          return cargar();
        }
        return resultado;
      });
  }

  function alCambiarFiltro() {
    desplazamientoActual = 0;
    cargar();
  }

  function irAAnterior() {
    if (!L.hayAnterior(desplazamientoActual)) {
      return;
    }
    desplazamientoActual = L.desplazamientoAnterior(
      desplazamientoActual,
      L.LIMITE_PAGINA
    );
    cargar().then(function (ok) {
      if (ok) {
        elementos.resumen.focus();
        Cronicas.docente.anunciar(
          elementos.resumen.textContent
        );
      }
    });
  }

  function irASiguiente() {
    if (
      !L.haySiguiente(
        totalActual,
        limiteActual,
        desplazamientoActual
      )
    ) {
      return;
    }
    desplazamientoActual = L.desplazamientoSiguiente(
      desplazamientoActual,
      L.LIMITE_PAGINA
    );
    cargar().then(function (ok) {
      if (ok) {
        elementos.resumen.focus();
        Cronicas.docente.anunciar(
          elementos.resumen.textContent
        );
      }
    });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.calificacionLogica ||
      !Cronicas.listadoLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    L = Cronicas.listadoLogica;

    elementos.avisos = document.getElementById("avisos");
    elementos.ayuda = document.getElementById(
      "ayuda-respuestas"
    );
    elementos.mision = document.getElementById("filtro-mision");
    elementos.brigada = document.getElementById(
      "filtro-brigada"
    );
    elementos.estadoFiltro = document.getElementById(
      "filtro-estado"
    );
    elementos.ultimas = document.getElementById(
      "filtro-ultimas"
    );
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );
    elementos.resumen = document.getElementById(
      "resumen-respuestas"
    );
    elementos.estado = document.getElementById(
      "estado-respuestas"
    );
    elementos.lista = document.getElementById(
      "lista-respuestas"
    );
    elementos.botonAnterior = document.getElementById(
      "boton-anterior"
    );
    elementos.botonSiguiente = document.getElementById(
      "boton-siguiente"
    );

    if (
      !elementos.avisos ||
      !elementos.ayuda ||
      !elementos.mision ||
      !elementos.brigada ||
      !elementos.estadoFiltro ||
      !elementos.ultimas ||
      !elementos.botonActualizar ||
      !elementos.resumen ||
      !elementos.estado ||
      !elementos.lista ||
      !elementos.botonAnterior ||
      !elementos.botonSiguiente
    ) {
      return;
    }

    elementos.avisos.tabIndex = -1;
    elementos.resumen.tabIndex = -1;
    elementos.ayuda.textContent = L.textoAyudaRespuestas();

    Cronicas.docente.pintarNavegacion("respuestas.html");

    elementos.mision.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.brigada.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.estadoFiltro.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.ultimas.addEventListener(
      "change",
      alCambiarFiltro
    );
    elementos.botonActualizar.addEventListener("click", function () {
      cargar();
    });
    elementos.botonAnterior.addEventListener(
      "click",
      irAAnterior
    );
    elementos.botonSiguiente.addEventListener(
      "click",
      irASiguiente
    );

    cargarBrigadas().then(function () {
      cargar();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
