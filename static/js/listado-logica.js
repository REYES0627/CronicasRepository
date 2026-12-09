(function () {
  "use strict";

  var LIMITE_PAGINA = 20;
  var ESTADOS = ["pendiente", "calificada", "por_corregir"];

  function entero(valor) {
    if (typeof valor === "number") {
      return isFinite(valor) && Math.floor(valor) === valor
        ? valor
        : null;
    }
    if (typeof valor === "string") {
      var texto = valor.trim();
      if (/^[0-9]+$/.test(texto)) {
        return parseInt(texto, 10);
      }
    }
    return null;
  }

  function valorFiltro(valor) {
    if (valor === null || valor === undefined) {
      return "";
    }
    return String(valor).trim();
  }

  function construirConsultaRespuestas(filtros) {
    var datos = filtros || {};
    var partes = [];

    var mision = entero(datos.mision);
    if (mision !== null && mision >= 1 && mision <= 4) {
      partes.push("mision=" + encodeURIComponent(String(mision)));
    }

    var brigada = valorFiltro(datos.brigadaId);
    if (
      brigada !== "" &&
      brigada.toLowerCase() !== "todas"
    ) {
      partes.push(
        "brigada_id=" + encodeURIComponent(brigada)
      );
    }

    var estado = valorFiltro(datos.estado);
    if (ESTADOS.indexOf(estado) !== -1) {
      partes.push("estado=" + encodeURIComponent(estado));
    }

    if (datos.soloUltimas === false) {
      partes.push("solo_ultimas=false");
    }

    var limite = entero(datos.limite);
    if (limite === null || limite < 1 || limite > 100) {
      limite = LIMITE_PAGINA;
    }
    partes.push("limite=" + encodeURIComponent(String(limite)));

    var desplazamiento = entero(datos.desplazamiento);
    if (desplazamiento !== null && desplazamiento > 0) {
      partes.push(
        "desplazamiento=" +
          encodeURIComponent(String(desplazamiento))
      );
    }

    return "/api/docente/respuestas?" + partes.join("&");
  }

  function textoRango(total, limite, desplazamiento) {
    var numeroTotal = Number(total);
    if (
      !isFinite(numeroTotal) ||
      numeroTotal <= 0
    ) {
      return "No hay respuestas con estos filtros.";
    }
    var inicio = Number(desplazamiento) + 1;
    var fin = Math.min(
      Number(desplazamiento) + Number(limite),
      numeroTotal
    );
    return (
      "Mostrando " + inicio + " a " + fin + " de " + numeroTotal
    );
  }

  function hayAnterior(desplazamiento) {
    return Number(desplazamiento) > 0;
  }

  function haySiguiente(total, limite, desplazamiento) {
    return (
      Number(desplazamiento) + Number(limite) < Number(total)
    );
  }

  function desplazamientoAnterior(desplazamiento, limite) {
    return Math.max(
      0,
      Number(desplazamiento) - Number(limite)
    );
  }

  function desplazamientoSiguiente(desplazamiento, limite) {
    return Number(desplazamiento) + Number(limite);
  }

  function textoPuntos(puntos, puntosMax) {
    if (puntos === null || puntos === undefined) {
      return "Sin calificar";
    }
    return puntos + " de " + puntosMax + " puntos";
  }

  function etiquetaVersion(item) {
    var etiqueta = "Versión " + item.version;
    if (item.es_ultima_version === false) {
      etiqueta += " (anterior)";
    }
    return etiqueta;
  }

  function etiquetaFiltroEstado(estado) {
    if (estado === "pendiente") {
      return "Pendiente de calificar";
    }
    if (estado === "calificada") {
      return "Calificada";
    }
    if (estado === "por_corregir") {
      return "Por corregir";
    }
    return "Todos";
  }

  function textoAyudaRespuestas() {
    return "Aquí puedes llegar a cualquier respuesta, incluidas las corregidas automáticamente o ya calificadas, para reabrirlas o recalificarlas. Elige una para abrirla.";
  }

  function accionActivaBrigada(activa) {
    if (activa === true) {
      return "Desactivar brigada";
    }
    return "Reactivar brigada";
  }

  function nuevaActivaBrigada(activa) {
    return !activa;
  }

  function textoConfirmacionDesactivar() {
    return "La brigada ya no podrá entrar ni aparecerá en el ranking. Sus respuestas se conservan y podrás reactivarla. ¿Desactivar la brigada?";
  }

  function textoConfirmacionBorrar() {
    return "Se borrarán la brigada y sus integrantes. Esta acción no se puede deshacer. Si la brigada ya tiene respuestas o ajustes, el sistema no la borrará y te sugerirá desactivarla. ¿Borrar la brigada?";
  }

  function textoResultadoActiva(activa, nombre) {
    if (activa === true) {
      return "Brigada reactivada: " + nombre + ".";
    }
    return "Brigada desactivada: " + nombre + ".";
  }

  function textoResultadoBorrado(nombre) {
    return "Brigada borrada: " + nombre + ".";
  }

  function firma(objeto) {
    return JSON.stringify(objeto);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.listadoLogica = {
    LIMITE_PAGINA: LIMITE_PAGINA,
    ESTADOS: ESTADOS,
    construirConsultaRespuestas: construirConsultaRespuestas,
    textoRango: textoRango,
    hayAnterior: hayAnterior,
    haySiguiente: haySiguiente,
    desplazamientoAnterior: desplazamientoAnterior,
    desplazamientoSiguiente: desplazamientoSiguiente,
    textoPuntos: textoPuntos,
    etiquetaVersion: etiquetaVersion,
    etiquetaFiltroEstado: etiquetaFiltroEstado,
    textoAyudaRespuestas: textoAyudaRespuestas,
    accionActivaBrigada: accionActivaBrigada,
    nuevaActivaBrigada: nuevaActivaBrigada,
    textoConfirmacionDesactivar: textoConfirmacionDesactivar,
    textoConfirmacionBorrar: textoConfirmacionBorrar,
    textoResultadoActiva: textoResultadoActiva,
    textoResultadoBorrado: textoResultadoBorrado,
    firma: firma
  };
})();
