(function () {
  "use strict";

  var TIPOS = ["desafio", "archivo", "otro"];
  var MOTIVO_MAX = 300;
  var PUNTOS_MIN = -30;
  var PUNTOS_MAX = 30;
  var TOPE_TOTAL = 165;
  var CUPO_DESAFIO = 2;
  var CUPO_ARCHIVO = 1;
  var REGEX_UUID =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

  function error(mensaje, campo) {
    return {
      ok: false,
      mensaje: mensaje,
      campo: campo,
      valor: null
    };
  }

  function etiquetaTipo(tipo) {
    if (tipo === "desafio") {
      return "Desafío entre brigadas bien sustentado";
    }
    if (tipo === "archivo") {
      return "Aporte al archivo colectivo";
    }
    if (tipo === "otro") {
      return "Otro ajuste";
    }
    return "Ajuste";
  }

  function puntosFijos(tipo) {
    if (tipo === "desafio" || tipo === "archivo") {
      return 5;
    }
    return null;
  }

  function textoAyudaTipo(tipo) {
    if (tipo === "desafio") {
      return "Vale +5. Máximo 2 por brigada.";
    }
    if (tipo === "archivo") {
      return "Vale +5. Máximo 1 por brigada.";
    }
    if (tipo === "otro") {
      return "Suma o resta entre -30 y 30 puntos. Úsalo también para descuentos.";
    }
    return "";
  }

  function textoTope() {
    return "El puntaje total de una brigada nunca supera 165 puntos.";
  }

  function validarAjuste(brigadaId, tipo, puntosTexto, motivo) {
    var brigada =
      typeof brigadaId === "string" ? brigadaId.trim() : "";
    if (!REGEX_UUID.test(brigada)) {
      return error("Elige una brigada.", "brigada");
    }

    if (TIPOS.indexOf(tipo) === -1) {
      return error("Elige el tipo de ajuste.", "tipo");
    }

    var puntos;
    var fijos = puntosFijos(tipo);
    if (fijos !== null) {
      puntos = fijos;
    } else {
      var textoPuntos =
        puntosTexto === null || puntosTexto === undefined
          ? ""
          : String(puntosTexto).trim();
      if (!textoPuntos) {
        return error("Escribe los puntos del ajuste.", "puntos");
      }
      if (!/^[+-]?\d+$/.test(textoPuntos)) {
        return error(
          "Los puntos deben ser un número entero.",
          "puntos"
        );
      }
      puntos = parseInt(textoPuntos, 10);
      if (puntos === 0) {
        return error("Los puntos no pueden ser 0.", "puntos");
      }
      if (puntos < PUNTOS_MIN || puntos > PUNTOS_MAX) {
        return error(
          "Los puntos deben estar entre -30 y 30.",
          "puntos"
        );
      }
    }

    var textoMotivo = typeof motivo === "string" ? motivo.trim() : "";
    if (!textoMotivo) {
      return error("Escribe el motivo del ajuste.", "motivo");
    }
    if (textoMotivo.length > MOTIVO_MAX) {
      return error(
        "El motivo supera los 300 caracteres.",
        "motivo"
      );
    }

    return {
      ok: true,
      mensaje: "",
      campo: null,
      valor: {
        brigada_id: brigada,
        tipo: tipo,
        puntos: puntos,
        motivo: textoMotivo
      }
    };
  }

  function construirAjuste(valor) {
    var origen = valor || {};
    return {
      brigada_id: origen.brigada_id,
      tipo: origen.tipo,
      puntos: origen.puntos,
      motivo: origen.motivo
    };
  }

  function formatoPuntos(n) {
    if (typeof n !== "number" || !isFinite(n)) {
      return "";
    }
    if (n > 0) {
      return "+" + n;
    }
    return String(n);
  }

  function claseAjuste(puntos) {
    var numero = Number(puntos);
    if (!isFinite(numero)) {
      return "ajuste--neutro";
    }
    if (numero > 0) {
      return "ajuste--positivo";
    }
    if (numero < 0) {
      return "ajuste--negativo";
    }
    return "ajuste--neutro";
  }

  function filtrarAjustes(ajustes, brigadaId) {
    if (!Array.isArray(ajustes)) {
      return [];
    }
    var texto =
      brigadaId === null || brigadaId === undefined
        ? ""
        : String(brigadaId).trim();
    if (texto === "" || texto.toLowerCase() === "todas") {
      return ajustes.slice();
    }
    var buscado = texto.toLowerCase();
    return ajustes.filter(function (ajuste) {
      return (
        ajuste &&
        String(ajuste.brigada_id).toLowerCase() === buscado
      );
    });
  }

  function cuposBonos(ajustes) {
    var lista = Array.isArray(ajustes) ? ajustes : [];
    var cupos = { desafio: 0, archivo: 0 };
    lista.forEach(function (ajuste) {
      if (!ajuste) {
        return;
      }
      if (ajuste.tipo === "desafio") {
        cupos.desafio += 1;
      } else if (ajuste.tipo === "archivo") {
        cupos.archivo += 1;
      }
    });
    return cupos;
  }

  function textoCupos(cupos) {
    var datos = cupos || {};
    return (
      "Desafío: " +
      datos.desafio +
      " de 2 · Archivo: " +
      datos.archivo +
      " de 1"
    );
  }

  function numeroConteo(valor) {
    var numero = Number(valor);
    return isFinite(numero) ? numero : 0;
  }

  function textoConteoNiveles(conteo) {
    var datos = conteo || {};
    return (
      "Sólidos: " +
      numeroConteo(datos.solido) +
      " · En consolidación: " +
      numeroConteo(datos.consolidacion) +
      " · Por reforzar: " +
      numeroConteo(datos.por_reforzar)
    );
  }

  function totalConteo(conteo) {
    var datos = conteo || {};
    return (
      numeroConteo(datos.solido) +
      numeroConteo(datos.consolidacion) +
      numeroConteo(datos.por_reforzar)
    );
  }

  function textoEstadoJuego(cerrado) {
    if (cerrado === true) {
      return "El juego está cerrado.";
    }
    return "El juego está en curso.";
  }

  function accionJuego(cerrado) {
    if (cerrado === true) {
      return "Reabrir el juego";
    }
    return "Cerrar el juego";
  }

  function nuevoCerrado(cerrado) {
    return !cerrado;
  }

  function textoAdvertenciaPendientes(n) {
    var numero = Number(n);
    if (!isFinite(numero) || numero <= 0) {
      return "";
    }
    if (numero === 1) {
      return "Hay 1 respuesta por calificar.";
    }
    return "Hay " + numero + " respuestas por calificar.";
  }

  function textoConfirmacionCierre(nuevoCerradoValor, pendientes) {
    if (nuevoCerradoValor === true) {
      var base =
        "Las brigadas pasarán a su pantalla final en unos 5 segundos y ya no podrán enviar respuestas. Podrás seguir calificando y el puntaje se actualizará.";
      var advertencia = textoAdvertenciaPendientes(pendientes);
      return (
        (advertencia ? advertencia + " " : "") +
        base +
        " ¿Cerrar el juego?"
      );
    }
    return "Las brigadas volverán a sus misiones en unos 5 segundos y podrán enviar respuestas otra vez. ¿Reabrir el juego?";
  }

  function textoResultadoCierre(cerrado) {
    if (cerrado === true) {
      return "El juego quedó cerrado. Las brigadas verán su pantalla final en unos 5 segundos.";
    }
    return "El juego se reabrió. Las brigadas volverán a sus misiones en unos 5 segundos.";
  }

  function firma(objeto) {
    return JSON.stringify(objeto);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.gestionLogica = {
    TIPOS: TIPOS,
    MOTIVO_MAX: MOTIVO_MAX,
    PUNTOS_MIN: PUNTOS_MIN,
    PUNTOS_MAX: PUNTOS_MAX,
    TOPE_TOTAL: TOPE_TOTAL,
    CUPO_DESAFIO: CUPO_DESAFIO,
    CUPO_ARCHIVO: CUPO_ARCHIVO,
    etiquetaTipo: etiquetaTipo,
    puntosFijos: puntosFijos,
    textoAyudaTipo: textoAyudaTipo,
    textoTope: textoTope,
    validarAjuste: validarAjuste,
    construirAjuste: construirAjuste,
    formatoPuntos: formatoPuntos,
    claseAjuste: claseAjuste,
    filtrarAjustes: filtrarAjustes,
    cuposBonos: cuposBonos,
    textoCupos: textoCupos,
    textoConteoNiveles: textoConteoNiveles,
    totalConteo: totalConteo,
    textoEstadoJuego: textoEstadoJuego,
    accionJuego: accionJuego,
    nuevoCerrado: nuevoCerrado,
    textoAdvertenciaPendientes: textoAdvertenciaPendientes,
    textoConfirmacionCierre: textoConfirmacionCierre,
    textoResultadoCierre: textoResultadoCierre,
    firma: firma
  };
})();
