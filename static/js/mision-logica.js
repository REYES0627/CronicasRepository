(function () {
  "use strict";

  var TEXTO_MAX = 5000;
  var EVIDENCIAS_MIN = 2;
  var EVIDENCIAS_MAX = 4;

  function normalizarCodigos(lista) {
    var vistos = {};
    var resultado = [];
    (Array.isArray(lista) ? lista : []).forEach(function (elemento) {
      if (typeof elemento !== "string") {
        return;
      }
      var codigo = elemento.trim().toUpperCase();
      if (!codigo || vistos[codigo]) {
        return;
      }
      vistos[codigo] = true;
      resultado.push(codigo);
    });
    return resultado;
  }

  function validarTexto(texto) {
    var valor = typeof texto === "string" ? texto.trim() : "";
    if (!valor) {
      return {
        ok: false,
        mensaje: "Escribe tu respuesta antes de enviar.",
        valor: valor
      };
    }
    if (valor.length > TEXTO_MAX) {
      return {
        ok: false,
        mensaje: "Tu respuesta supera los 5000 caracteres.",
        valor: valor
      };
    }
    return { ok: true, mensaje: "", valor: valor };
  }

  function validarEvidencias(seleccion, disponibles) {
    var valor = normalizarCodigos(seleccion);
    if (valor.length < EVIDENCIAS_MIN) {
      return {
        ok: false,
        mensaje: "Elige al menos 2 evidencias.",
        valor: valor
      };
    }
    if (valor.length > EVIDENCIAS_MAX) {
      return {
        ok: false,
        mensaje: "Elige como máximo 4 evidencias.",
        valor: valor
      };
    }

    var permitidas = {};
    normalizarCodigos(disponibles).forEach(function (codigo) {
      permitidas[codigo] = true;
    });
    var invalida = valor.some(function (codigo) {
      return !permitidas[codigo];
    });
    if (invalida) {
      return {
        ok: false,
        mensaje: "Una de las evidencias elegidas no está disponible.",
        valor: valor
      };
    }
    return { ok: true, mensaje: "", valor: valor };
  }

  function validarLugares(codigos, seleccion) {
    var datos = seleccion && typeof seleccion === "object"
      ? seleccion
      : {};
    var faltante = (Array.isArray(codigos) ? codigos : []).some(
      function (codigo) {
        var valor = datos[codigo];
        if (valor === undefined || valor === null) {
          return true;
        }
        return typeof valor === "string" && valor.trim() === "";
      }
    );
    if (faltante) {
      return {
        ok: false,
        mensaje: "Elige un lugar para cada acontecimiento."
      };
    }
    return { ok: true, mensaje: "" };
  }

  function moverElemento(lista, indice, delta) {
    var copia = Array.isArray(lista) ? lista.slice() : [];
    var destino = indice + delta;
    if (
      indice < 0 ||
      indice >= copia.length ||
      destino < 0 ||
      destino >= copia.length
    ) {
      return copia;
    }
    var elemento = copia[indice];
    copia.splice(indice, 1);
    copia.splice(destino, 0, elemento);
    return copia;
  }

  function construirContenido(tipo, datos, esMision4) {
    var valores = datos || {};
    if (tipo === "texto") {
      var contenido = {
        texto: typeof valores.texto === "string"
          ? valores.texto.trim()
          : ""
      };
      if (esMision4 === true) {
        contenido.evidencias = Array.isArray(valores.evidencias)
          ? valores.evidencias.slice()
          : [];
      }
      return contenido;
    }
    if (tipo === "orden") {
      return {
        orden: Array.isArray(valores.orden) ? valores.orden.slice() : []
      };
    }
    if (tipo === "lugar") {
      return {
        lugares: Object.assign({}, valores.lugares || {})
      };
    }
    throw new Error("Tipo de reto desconocido: " + tipo);
  }

  function ultimaVersion(respuestas, retoId) {
    var lista = Array.isArray(respuestas) ? respuestas : [];
    var objetivo = String(retoId);
    var ultima = null;
    lista.forEach(function (respuesta) {
      if (!respuesta || String(respuesta.reto_id) !== objetivo) {
        return;
      }
      if (
        ultima === null ||
        Number(respuesta.version) > Number(ultima.version)
      ) {
        ultima = respuesta;
      }
    });
    return ultima;
  }

  function modoReto(ultima) {
    if (!ultima) {
      return "editable";
    }
    if (ultima.estado === "por_corregir") {
      return "editable";
    }
    if (ultima.estado === "pendiente") {
      return "revision";
    }
    if (ultima.estado === "calificada") {
      return "calificada";
    }
    return "editable";
  }

  function firmaZona(ultima) {
    if (!ultima) {
      return "ninguna";
    }
    return String(ultima.version) + ":" + String(ultima.estado);
  }

  function firmaEstado(ultima) {
    if (!ultima) {
      return "null";
    }
    var calificaciones = Array.isArray(ultima.calificaciones)
      ? ultima.calificaciones
      : [];
    return JSON.stringify({
      version: ultima.version,
      estado: ultima.estado,
      puntos: ultima.puntos,
      calificaciones: calificaciones.map(function (calificacion) {
        return {
          criterio_id: calificacion.criterio_id,
          puntos: calificacion.puntos,
          retroalimentacion: calificacion.retroalimentacion
        };
      })
    });
  }

  function etiquetaEstado(ultima) {
    if (!ultima) {
      return "Sin enviar";
    }
    if (ultima.estado === "pendiente") {
      return "En revisión";
    }
    if (ultima.estado === "calificada") {
      return "Calificada";
    }
    if (ultima.estado === "por_corregir") {
      return "Por corregir";
    }
    return "Sin enviar";
  }

  function claveBorrador(codigo, retoId, version) {
    return (
      "cronicas_borrador_" +
      String(codigo) +
      "_" +
      String(retoId) +
      "_v" +
      String(version)
    );
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.logica = {
    TEXTO_MAX: TEXTO_MAX,
    EVIDENCIAS_MIN: EVIDENCIAS_MIN,
    EVIDENCIAS_MAX: EVIDENCIAS_MAX,
    validarTexto: validarTexto,
    validarEvidencias: validarEvidencias,
    validarLugares: validarLugares,
    moverElemento: moverElemento,
    construirContenido: construirContenido,
    ultimaVersion: ultimaVersion,
    modoReto: modoReto,
    firmaZona: firmaZona,
    firmaEstado: firmaEstado,
    etiquetaEstado: etiquetaEstado,
    claveBorrador: claveBorrador
  };
})();
