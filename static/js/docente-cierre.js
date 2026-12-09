(function () {
  "use strict";

  var L = null;
  var estado = false;
  var pendientes = 0;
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

  function mostrarExito(mensaje) {
    elementos.avisos.textContent = mensaje;
    elementos.avisos.classList.remove("oculto");
    elementos.avisos.focus();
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
      cargar(false);
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
    boton.focus();
  }

  function esNoAutorizado(error) {
    return Boolean(error && error.status === 401);
  }

  function pedirResultados() {
    return Cronicas.docente.llamar("/api/docente/resultados")
      .then(function (datos) {
        return { ok: true, datos: datos, error: null };
      })
      .catch(function (error) {
        return { ok: false, datos: null, error: error };
      });
  }

  function pedirPendientes() {
    return Cronicas.docente.llamar("/api/docente/pendientes")
      .then(function (datos) {
        return { ok: true, datos: datos, error: null };
      })
      .catch(function (error) {
        return { ok: false, datos: null, error: error };
      });
  }

  function pintarResultados(datos) {
    estado = datos.juego_cerrado === true;
    elementos.estado.textContent = L.textoEstadoJuego(estado);
    elementos.estado.className =
      "insignia estado-juego " +
      (estado ? "insignia--cerrada" : "insignia--abierta");
    elementos.conteo.textContent = L.textoConteoNiveles(
      datos.conteo_niveles || {}
    );
    elementos.botonJuego.textContent = L.accionJuego(estado);
    elementos.botonJuego.disabled = false;
  }

  function pintarPendientes() {
    elementos.advertencia.textContent =
      L.textoAdvertenciaPendientes(pendientes);
  }

  function cargar(anunciar) {
    if (candado) {
      return Promise.resolve(false);
    }
    candado = true;
    elementos.botonActualizar.disabled = true;

    return Promise.all([pedirResultados(), pedirPendientes()])
      .then(function (respuestas) {
        var resultados = respuestas[0];
        var pendientesRespuesta = respuestas[1];

        if (resultados.ok) {
          ocultarAviso();
          pintarResultados(resultados.datos);
        } else if (!esNoAutorizado(resultados.error)) {
          mostrarAvisoConReintento(
            resultados.error && resultados.error.mensaje
              ? resultados.error.mensaje
              : "No se pudo consultar el estado del juego."
          );
        }

        if (pendientesRespuesta.ok) {
          pendientes =
            Number(pendientesRespuesta.datos.total) || 0;
          pintarPendientes();
        } else if (
          !esNoAutorizado(pendientesRespuesta.error)
        ) {
          pendientes = null;
          elementos.advertencia.textContent =
            "No se pudo comprobar cuántas respuestas siguen por calificar.";
        }

        if (anunciar) {
          Cronicas.docente.anunciar("Datos actualizados");
        }
        return true;
      })
      .then(function (resultado) {
        candado = false;
        elementos.botonActualizar.disabled = false;
        return resultado;
      });
  }

  function abrirConfirmacion() {
    if (elementos.confirmacion.querySelector(".confirmacion")) {
      return;
    }

    var nuevo = L.nuevoCerrado(estado);
    elementos.confirmacion.textContent = "";

    var caja = crear("div", "confirmacion");
    caja.appendChild(
      crear(
        "p",
        null,
        L.textoConfirmacionCierre(nuevo, pendientes)
      )
    );

    var acciones = crear("div", "confirmacion__acciones");
    var si = crear("button", "boton", "Sí, confirmar");
    si.type = "button";
    var no = crear(
      "button",
      "boton-secundario",
      "Cancelar"
    );
    no.type = "button";
    acciones.appendChild(si);
    acciones.appendChild(no);
    caja.appendChild(acciones);
    elementos.confirmacion.appendChild(caja);
    si.focus();

    no.addEventListener("click", function () {
      elementos.confirmacion.textContent = "";
      elementos.botonJuego.focus();
    });

    si.addEventListener("click", function () {
      confirmar(nuevo, si, no);
    });
  }

  function confirmar(nuevo, si, no) {
    si.disabled = true;
    no.disabled = true;
    si.textContent = "Guardando…";

    Cronicas.docente.llamar("/api/docente/cierre", {
      metodo: "POST",
      cuerpo: { cerrado: nuevo }
    })
      .then(function (respuesta) {
        elementos.confirmacion.textContent = "";
        var cerrado = Boolean(
          respuesta && respuesta.estado === "cerrado"
        );
        var mensaje = L.textoResultadoCierre(cerrado);
        if (cerrado && respuesta && respuesta.cerrado_en) {
          mensaje +=
            " Cerrado el " +
            Cronicas.calificacionLogica.formatearFechaHora(
              respuesta.cerrado_en
            ) +
            ".";
        }
        return cargar(false).then(function () {
          mostrarExito(mensaje);
          Cronicas.docente.anunciar(mensaje);
        });
      })
      .catch(function (error) {
        si.disabled = false;
        no.disabled = false;
        si.textContent = "Sí, confirmar";
        var caja = elementos.confirmacion.querySelector(
          ".confirmacion"
        );
        if (!caja) {
          return;
        }
        var errorCaja = caja.querySelector(".aviso-error");
        if (!errorCaja) {
          errorCaja = crear("div", "aviso aviso-error");
          errorCaja.setAttribute("role", "alert");
          caja.appendChild(errorCaja);
        }
        errorCaja.textContent =
          error && error.mensaje
            ? error.mensaje
            : "No se pudo cambiar el estado del juego.";
      });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.gestionLogica ||
      !Cronicas.calificacionLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    L = Cronicas.gestionLogica;

    elementos.avisos = document.getElementById("avisos");
    elementos.estado = document.getElementById("estado-juego");
    elementos.conteo = document.getElementById(
      "conteo-cierre"
    );
    elementos.advertencia = document.getElementById(
      "advertencia-pendientes"
    );
    elementos.botonJuego = document.getElementById(
      "boton-juego"
    );
    elementos.confirmacion = document.getElementById(
      "confirmacion-cierre"
    );
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );

    if (
      !elementos.avisos ||
      !elementos.estado ||
      !elementos.conteo ||
      !elementos.advertencia ||
      !elementos.botonJuego ||
      !elementos.confirmacion ||
      !elementos.botonActualizar
    ) {
      return;
    }

    elementos.avisos.tabIndex = -1;
    elementos.botonJuego.disabled = true;

    Cronicas.docente.pintarNavegacion("cierre.html");

    elementos.botonJuego.addEventListener(
      "click",
      abrirConfirmacion
    );
    elementos.botonActualizar.addEventListener("click", function () {
      cargar(true);
    });

    cargar(false);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
