(function () {
  "use strict";

  function etiquetaNivel(nivel) {
    if (nivel === "solido") {
      return "Expediente sólido";
    }
    if (nivel === "consolidacion") {
      return "En consolidación";
    }
    if (nivel === "por_reforzar") {
      return "Por reforzar";
    }
    return "Sin nivel";
  }

  function claseNivel(nivel) {
    if (nivel === "solido") {
      return "insignia--solido";
    }
    if (nivel === "consolidacion") {
      return "insignia--consolidacion";
    }
    if (nivel === "por_reforzar") {
      return "insignia--reforzar";
    }
    return "insignia--sinnivel";
  }

  function estadoSombra(sombraEstado) {
    if (sombraEstado === "desaparece") {
      return {
        sombra: false,
        selloDorado: true,
        clase: "sombra--ausente"
      };
    }
    if (sombraEstado === "se_debilita") {
      return {
        sombra: true,
        selloDorado: false,
        clase: "sombra--debil"
      };
    }
    return {
      sombra: true,
      selloDorado: false,
      clase: "sombra--presente"
    };
  }

  function ordenarPorNumero(lista) {
    var copia = Array.isArray(lista) ? lista.slice() : [];
    copia.sort(function (a, b) {
      return Number(a.numero) - Number(b.numero);
    });
    return copia;
  }

  function textoAvance(avance) {
    var texto =
      "M" + avance.numero + " " + avance.porcentaje + " %";
    if (avance.sello === true) {
      texto += " ✔";
    }
    return texto;
  }

  function textoMision(mision) {
    return "Misión " + mision.numero + ": " + mision.titulo;
  }

  function textoReforzar(mision) {
    if (mision === null || mision === undefined) {
      return "Lograron el sello en todas las misiones.";
    }
    return (
      "La misión que más conviene reforzar es la Misión " +
      mision.numero +
      ": " +
      mision.titulo +
      "."
    );
  }

  function etiquetaSello(sello) {
    if (sello === true) {
      return "Sello de misión conseguido";
    }
    return "Sello de misión pendiente";
  }

  function posicionPropia(brigadas) {
    var lista = Array.isArray(brigadas) ? brigadas : [];
    for (var i = 0; i < lista.length; i += 1) {
      if (lista[i] && lista[i].es_mia === true) {
        return lista[i].posicion;
      }
    }
    return null;
  }

  function anuncioPosicion(anterior, actual) {
    if (actual === null || actual === undefined) {
      return null;
    }
    if (anterior === null || anterior === undefined) {
      return null;
    }
    if (actual === anterior) {
      return null;
    }
    return "Tu brigada está ahora en la posición " + actual;
  }

  function firma(objeto) {
    return JSON.stringify(objeto);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.pantallas = {
    etiquetaNivel: etiquetaNivel,
    claseNivel: claseNivel,
    estadoSombra: estadoSombra,
    ordenarPorNumero: ordenarPorNumero,
    textoAvance: textoAvance,
    textoMision: textoMision,
    textoReforzar: textoReforzar,
    etiquetaSello: etiquetaSello,
    posicionPropia: posicionPropia,
    anuncioPosicion: anuncioPosicion,
    firma: firma
  };
})();
