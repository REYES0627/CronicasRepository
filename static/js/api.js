(function () {
  "use strict";

  var CLAVE_DOCENTE = "cronicas_clave_docente";
  var INTERVALO_POR_DEFECTO = 5000;

  function errorConEstado(status, mensaje) {
    var error = new Error(mensaje);
    error.status = status;
    error.mensaje = mensaje;
    return error;
  }

  function mensajeDeError(status, datos) {
    if (datos && typeof datos === "object" && datos.detail) {
      if (Array.isArray(datos.detail)) {
        return "Revisa los datos que escribiste.";
      }
      if (
        typeof datos.detail === "string" &&
        datos.detail.trim() !== ""
      ) {
        return datos.detail;
      }
    }
    if (status === 503) {
      return "La base de datos no está disponible, inténtalo de nuevo.";
    }
    return "Ocurrió un error inesperado (código " + status + ").";
  }

  function convertirRespuesta(respuesta) {
    if (respuesta.status === 204) {
      return Promise.resolve(null);
    }
    return respuesta.text().then(function (texto) {
      if (!texto) {
        return null;
      }
      try {
        return JSON.parse(texto);
      } catch (error) {
        return null;
      }
    });
  }

  function codigoDeBrigada() {
    if (window.Cronicas && window.Cronicas.sesion) {
      return window.Cronicas.sesion.codigo();
    }
    return null;
  }

  function claveDeDocente() {
    try {
      return sessionStorage.getItem(CLAVE_DOCENTE);
    } catch (error) {
      return null;
    }
  }

  function llamar(ruta, opciones) {
    var ajustes = opciones || {};
    var metodo = ajustes.metodo || "GET";
    var rol = ajustes.rol || "brigada";
    var cabeceras = { Accept: "application/json" };
    var configuracion = { method: metodo, headers: cabeceras };

    if (ajustes.cuerpo !== undefined && ajustes.cuerpo !== null) {
      cabeceras["Content-Type"] = "application/json";
      configuracion.body = JSON.stringify(ajustes.cuerpo);
    }

    if (rol === "brigada") {
      var codigo = codigoDeBrigada();
      if (codigo) {
        cabeceras["X-Codigo-Brigada"] = codigo;
      }
    } else if (rol === "docente") {
      var clave = claveDeDocente();
      if (clave) {
        cabeceras["X-Clave-Docente"] = clave;
      }
    } else if (rol === "publico" && ajustes.conCodigo) {
      var codigoPublico = codigoDeBrigada();
      if (codigoPublico) {
        cabeceras["X-Codigo-Brigada"] = codigoPublico;
      }
    }

    return fetch(ruta, configuracion)
      .then(function (respuesta) {
        return convertirRespuesta(respuesta).then(function (datos) {
          if (respuesta.ok) {
            return datos;
          }
          if (
            rol === "brigada" &&
            respuesta.status === 401 &&
            !ajustes.sinRedireccion
          ) {
            if (window.Cronicas && window.Cronicas.sesion) {
              window.Cronicas.sesion.cerrar();
            }
            window.location.href = "index.html?motivo=sesion";
          }
          throw errorConEstado(
            respuesta.status,
            mensajeDeError(respuesta.status, datos)
          );
        });
      })
      .catch(function (error) {
        if (error && typeof error.status === "number") {
          throw error;
        }
        throw errorConEstado(
          0,
          "No hay conexión con el servidor. Revisa tu internet " +
            "e inténtalo de nuevo."
        );
      });
  }

  function iniciarSondeo(funcion, intervaloMs) {
    var intervalo =
      typeof intervaloMs === "number" && intervaloMs > 0
        ? intervaloMs
        : INTERVALO_POR_DEFECTO;
    var activo = true;
    var temporizador = null;
    var ejecutando = false;

    function programar() {
      if (!activo) {
        return;
      }
      temporizador = window.setTimeout(ejecutar, intervalo);
    }

    function ejecutar() {
      if (!activo) {
        return;
      }
      if (document.hidden) {
        programar();
        return;
      }
      ejecutando = true;
      Promise.resolve()
        .then(function () {
          return funcion();
        })
        .catch(function () {
          /* Los errores no detienen el sondeo. */
        })
        .then(function () {
          ejecutando = false;
          programar();
        });
    }

    function alCambiarVisibilidad() {
      if (!activo) {
        return;
      }
      if (!document.hidden && !ejecutando) {
        if (temporizador !== null) {
          window.clearTimeout(temporizador);
          temporizador = null;
        }
        ejecutar();
      }
    }

    document.addEventListener(
      "visibilitychange",
      alCambiarVisibilidad
    );
    ejecutar();

    return {
      detener: function () {
        activo = false;
        if (temporizador !== null) {
          window.clearTimeout(temporizador);
          temporizador = null;
        }
        document.removeEventListener(
          "visibilitychange",
          alCambiarVisibilidad
        );
      }
    };
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.api = {
    llamar: llamar,
    iniciarSondeo: iniciarSondeo
  };
})();
