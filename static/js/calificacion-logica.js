(function () {
  "use strict";

  var RETRO_MAX = 1000;
  var REGEX_UUID =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

  function esUuid(texto) {
    return typeof texto === "string" && REGEX_UUID.test(texto);
  }

  function resumir(texto, max) {
    if (typeof texto !== "string") {
      return "";
    }
    var resultado = texto.replace(/\s+/g, " ").trim();
    if (typeof max !== "number" || max <= 0) {
      return resultado;
    }
    if (resultado.length > max) {
      var recorte = resultado
        .slice(0, max - 1)
        .replace(/\s+$/, "");
      return recorte + "…";
    }
    return resultado;
  }

  function dosDigitos(numero) {
    return (numero < 10 ? "0" : "") + numero;
  }

  function formatearFechaHora(iso) {
    var fecha = new Date(iso);
    if (isNaN(fecha.getTime())) {
      return "";
    }
    return (
      dosDigitos(fecha.getDate()) +
      "/" +
      dosDigitos(fecha.getMonth() + 1) +
      "/" +
      fecha.getFullYear() +
      " " +
      dosDigitos(fecha.getHours()) +
      ":" +
      dosDigitos(fecha.getMinutes())
    );
  }

  function ignorarFiltro(valor) {
    if (valor === null || valor === undefined) {
      return true;
    }
    var texto = String(valor).trim();
    return texto === "" || texto.toLowerCase() === "todas";
  }

  function construirConsulta(mision, brigadaId) {
    var partes = [];
    if (!ignorarFiltro(mision)) {
      partes.push(
        "mision=" + encodeURIComponent(String(mision).trim())
      );
    }
    if (!ignorarFiltro(brigadaId)) {
      partes.push(
        "brigada_id=" +
          encodeURIComponent(String(brigadaId).trim())
      );
    }
    return (
      "/api/docente/pendientes" +
      (partes.length > 0 ? "?" + partes.join("&") : "")
    );
  }

  function etiquetaEnvio(version) {
    var numero = Number(version);
    if (!(numero > 1)) {
      return "Primer envío";
    }
    return "Reenvío (versión " + version + ")";
  }

  function tituloPagina(total) {
    if (Number(total) > 0) {
      return "(" + total + ") Por calificar · Panel del docente";
    }
    return "Por calificar · Panel del docente";
  }

  function anuncioPendientes(anterior, actual) {
    if (anterior === null || anterior === undefined) {
      return null;
    }
    if (actual === null || actual === undefined) {
      return null;
    }
    var diferencia = Number(actual) - Number(anterior);
    if (!(diferencia > 0)) {
      return null;
    }
    if (diferencia === 1) {
      return "Llegó 1 respuesta nueva por calificar";
    }
    return (
      "Llegaron " +
      diferencia +
      " respuestas nuevas por calificar"
    );
  }

  function siguientePendiente(lista, idActual) {
    var filas = Array.isArray(lista) ? lista : [];
    for (var i = 0; i < filas.length; i += 1) {
      if (
        filas[i] &&
        String(filas[i].respuesta_id) !== String(idActual)
      ) {
        return filas[i];
      }
    }
    return null;
  }

  function etiquetaEstadoRespuesta(estado) {
    if (estado === "pendiente") {
      return "Pendiente de calificar";
    }
    if (estado === "calificada") {
      return "Calificada";
    }
    if (estado === "por_corregir") {
      return "Por corregir";
    }
    return "Sin estado";
  }

  function claseEstadoRespuesta(estado) {
    if (estado === "pendiente") {
      return "insignia--enviada";
    }
    if (estado === "calificada") {
      return "insignia--calificada";
    }
    if (estado === "por_corregir") {
      return "insignia--corregir";
    }
    return "insignia--cerrada";
  }

  function filtrarPorCalifica(criterios, califica) {
    var lista = Array.isArray(criterios) ? criterios : [];
    return lista
      .slice()
      .filter(function (criterio) {
        return criterio && criterio.califica === califica;
      })
      .sort(function (a, b) {
        return Number(a.orden) - Number(b.orden);
      });
  }

  function criteriosDocente(criterios) {
    return filtrarPorCalifica(criterios, "docente");
  }

  function criteriosAuto(criterios) {
    return filtrarPorCalifica(criterios, "auto");
  }

  function maximoDocente(criterios) {
    return criteriosDocente(criterios).reduce(
      function (total, criterio) {
        return total + (Number(criterio.puntos_max) || 0);
      },
      0
    );
  }

  function validarPuntos(texto, max, descripcion) {
    var valor =
      texto === null || texto === undefined
        ? ""
        : String(texto).trim();
    if (!valor) {
      return {
        ok: false,
        mensaje:
          'Escribe el puntaje de "' + descripcion + '".',
        valor: 0
      };
    }
    if (!/^\d+$/.test(valor)) {
      return {
        ok: false,
        mensaje:
          'El puntaje de "' +
          descripcion +
          '" debe ser un número entero, sin signo ni decimales.',
        valor: 0
      };
    }
    var numero = parseInt(valor, 10);
    if (numero > Number(max)) {
      return {
        ok: false,
        mensaje:
          'El puntaje de "' +
          descripcion +
          '" no puede superar ' +
          max +
          ".",
        valor: numero
      };
    }
    return { ok: true, mensaje: "", valor: numero };
  }

  function validarRetroalimentacion(texto) {
    var valor = typeof texto === "string" ? texto.trim() : "";
    if (valor.length > RETRO_MAX) {
      return {
        ok: false,
        mensaje:
          "La retroalimentación supera los 1000 caracteres.",
        valor: valor
      };
    }
    return { ok: true, mensaje: "", valor: valor };
  }

  function validarCalificacion(estado, criterios, entradas) {
    if (estado !== "calificada" && estado !== "por_corregir") {
      return {
        ok: false,
        mensaje:
          "Elige si guardas la calificación o pides una corrección.",
        criterio_id: null,
        items: []
      };
    }

    var docentes = criteriosDocente(criterios);
    var mapa =
      entradas && typeof entradas === "object" ? entradas : {};
    var items = [];
    var hayRetroalimentacion = false;

    for (var i = 0; i < docentes.length; i += 1) {
      var criterio = docentes[i];
      var entrada = mapa[criterio.id] || {};

      var puntos = validarPuntos(
        entrada.puntos !== undefined ? entrada.puntos : "",
        criterio.puntos_max,
        criterio.descripcion
      );
      if (!puntos.ok) {
        return {
          ok: false,
          mensaje: puntos.mensaje,
          criterio_id: criterio.id,
          items: []
        };
      }

      var retroalimentacion = validarRetroalimentacion(
        entrada.retroalimentacion !== undefined
          ? entrada.retroalimentacion
          : ""
      );
      if (!retroalimentacion.ok) {
        return {
          ok: false,
          mensaje: retroalimentacion.mensaje,
          criterio_id: criterio.id,
          items: []
        };
      }

      var item = {
        criterio_id: criterio.id,
        puntos: puntos.valor
      };
      if (retroalimentacion.valor !== "") {
        item.retroalimentacion = retroalimentacion.valor;
        hayRetroalimentacion = true;
      }
      items.push(item);
    }

    if (
      estado === "por_corregir" &&
      docentes.length > 0 &&
      !hayRetroalimentacion
    ) {
      return {
        ok: false,
        mensaje:
          "Para pedir una corrección escribe al menos una retroalimentación.",
        criterio_id: docentes[0].id,
        items: []
      };
    }

    return {
      ok: true,
      mensaje: "",
      criterio_id: null,
      items: items
    };
  }

  function construirCalificacion(estado, items) {
    var lista = Array.isArray(items) ? items : [];
    return {
      estado: estado,
      items: lista.map(function (item) {
        var copia = {
          criterio_id: item.criterio_id,
          puntos: item.puntos
        };
        if (item.retroalimentacion !== undefined) {
          copia.retroalimentacion = item.retroalimentacion;
        }
        return copia;
      })
    };
  }

  function sumarPuntos(items) {
    var lista = Array.isArray(items) ? items : [];
    return lista.reduce(function (total, item) {
      return total + (Number(item.puntos) || 0);
    }, 0);
  }

  function textoSuma(suma, maximo) {
    return (
      "Suma de lo que escribiste: " +
      suma +
      " de " +
      maximo +
      " (vista previa; el puntaje oficial lo calcula el servidor)"
    );
  }

  function textoConfirmacion(estado) {
    if (estado === "calificada") {
      return "La brigada verá el puntaje en unos 5 segundos y no podrá reenviar esta respuesta, salvo que pidas una corrección. ¿Guardar la calificación?";
    }
    if (estado === "por_corregir") {
      return "La brigada verá tu retroalimentación y podrá corregir y reenviar. ¿Pedir la corrección?";
    }
    return "";
  }

  function textoReabrir() {
    return "Esta respuesta se corrigió automáticamente. Si quieres que la brigada vuelva a intentarlo, puedes reabrirla.";
  }

  function firma(objeto) {
    return JSON.stringify(objeto);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.calificacionLogica = {
    RETRO_MAX: RETRO_MAX,
    esUuid: esUuid,
    resumir: resumir,
    formatearFechaHora: formatearFechaHora,
    construirConsulta: construirConsulta,
    etiquetaEnvio: etiquetaEnvio,
    tituloPagina: tituloPagina,
    anuncioPendientes: anuncioPendientes,
    siguientePendiente: siguientePendiente,
    etiquetaEstadoRespuesta: etiquetaEstadoRespuesta,
    claseEstadoRespuesta: claseEstadoRespuesta,
    criteriosDocente: criteriosDocente,
    criteriosAuto: criteriosAuto,
    maximoDocente: maximoDocente,
    validarPuntos: validarPuntos,
    validarRetroalimentacion: validarRetroalimentacion,
    validarCalificacion: validarCalificacion,
    construirCalificacion: construirCalificacion,
    sumarPuntos: sumarPuntos,
    textoSuma: textoSuma,
    textoConfirmacion: textoConfirmacion,
    textoReabrir: textoReabrir,
    firma: firma
  };
})();
