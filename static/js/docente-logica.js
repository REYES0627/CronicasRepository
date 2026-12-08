(function () {
  "use strict";

  var ROLES = [
    "coordinador",
    "analista",
    "cronista",
    "relator",
    "verificador"
  ];
  var MAX_INTEGRANTES = 10;
  var NOMBRE_MAX = 80;
  var CODIGO_MIN = 4;
  var CODIGO_MAX = 20;

  function etiquetaRol(rol) {
    if (rol === "coordinador") {
      return "Coordinador";
    }
    if (rol === "analista") {
      return "Analista";
    }
    if (rol === "cronista") {
      return "Cronista";
    }
    if (rol === "relator") {
      return "Relator";
    }
    if (rol === "verificador") {
      return "Verificador";
    }
    return "Sin rol";
  }

  function normalizarCodigo(texto) {
    if (typeof texto !== "string") {
      return "";
    }
    return texto.trim().toUpperCase();
  }

  function validarNombre(texto) {
    var valor = typeof texto === "string" ? texto.trim() : "";
    if (!valor) {
      return {
        ok: false,
        mensaje: "Escribe un nombre.",
        valor: valor
      };
    }
    if (valor.length > NOMBRE_MAX) {
      return {
        ok: false,
        mensaje: "El nombre supera los 80 caracteres.",
        valor: valor
      };
    }
    return { ok: true, mensaje: "", valor: valor };
  }

  function validarCodigo(texto) {
    var valor = normalizarCodigo(texto);
    if (!valor) {
      return { ok: true, mensaje: "", valor: "" };
    }
    if (valor.length < CODIGO_MIN) {
      return {
        ok: false,
        mensaje: "El código debe tener al menos 4 caracteres.",
        valor: valor
      };
    }
    if (valor.length > CODIGO_MAX) {
      return {
        ok: false,
        mensaje: "El código admite como máximo 20 caracteres.",
        valor: valor
      };
    }
    if (!/^[A-Z0-9-]+$/.test(valor)) {
      return {
        ok: false,
        mensaje: "El código solo admite letras sin tilde, números y guion.",
        valor: valor
      };
    }
    return { ok: true, mensaje: "", valor: valor };
  }

  function validarIntegrantes(lista) {
    var filas = Array.isArray(lista) ? lista : [];
    var normalizados = [];

    for (var i = 0; i < filas.length; i += 1) {
      var fila = filas[i] || {};
      var nombre =
        typeof fila.nombre === "string" ? fila.nombre.trim() : "";
      var rol = typeof fila.rol === "string" ? fila.rol.trim() : "";

      if (!nombre && !rol) {
        continue;
      }
      if (!nombre) {
        return {
          ok: false,
          mensaje: "Cada integrante necesita un nombre.",
          valor: []
        };
      }
      if (nombre.length > NOMBRE_MAX) {
        return {
          ok: false,
          mensaje:
            "El nombre de un integrante supera los 80 caracteres.",
          valor: []
        };
      }
      if (rol && ROLES.indexOf(rol) === -1) {
        return {
          ok: false,
          mensaje: "El rol elegido no es válido.",
          valor: []
        };
      }
      normalizados.push({
        nombre: nombre,
        rol: rol === "" ? null : rol
      });
    }

    if (normalizados.length > MAX_INTEGRANTES) {
      return {
        ok: false,
        mensaje: "Una brigada admite como máximo 10 integrantes.",
        valor: []
      };
    }

    return { ok: true, mensaje: "", valor: normalizados };
  }

  function construirBrigada(nombre, codigo, integrantes) {
    var cuerpo = { nombre: nombre, integrantes: [] };
    var lista = Array.isArray(integrantes) ? integrantes : [];

    lista.forEach(function (integrante) {
      var datos = integrante || {};
      var copia = { nombre: datos.nombre };
      if (
        datos.rol !== null &&
        datos.rol !== undefined &&
        datos.rol !== ""
      ) {
        copia.rol = datos.rol;
      }
      cuerpo.integrantes.push(copia);
    });

    if (typeof codigo === "string" && codigo.trim() !== "") {
      cuerpo.codigo = codigo.trim();
    }

    return cuerpo;
  }

  function construirIntegrante(nombre, rol) {
    var integrante = { nombre: nombre };
    if (rol !== null && rol !== undefined && rol !== "") {
      integrante.rol = rol;
    }
    return integrante;
  }

  function puedeAgregarIntegrante(brigada) {
    if (!brigada) {
      return false;
    }
    var integrantes = Array.isArray(brigada.integrantes)
      ? brigada.integrantes
      : [];
    return integrantes.length < MAX_INTEGRANTES;
  }

  function textoCupo(n) {
    return String(n) + " de 10 integrantes";
  }

  function estadoBrigada(activa) {
    return activa ? "Activa" : "Desactivada";
  }

  function estadoMision(activa) {
    return activa ? "Activa" : "Cerrada";
  }

  function accionMision(activa) {
    return activa ? "Cerrar misión" : "Activar misión";
  }

  function nuevaActiva(activa) {
    return !activa;
  }

  function textoMisionesActivas(misiones) {
    var lista = Array.isArray(misiones) ? misiones : [];
    var activas = 0;
    lista.forEach(function (mision) {
      if (mision && mision.activa === true) {
        activas += 1;
      }
    });
    return (
      "Misiones activas: " + activas + " de " + lista.length
    );
  }

  function firma(objeto) {
    return JSON.stringify(objeto);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.docenteLogica = {
    ROLES: ROLES,
    MAX_INTEGRANTES: MAX_INTEGRANTES,
    NOMBRE_MAX: NOMBRE_MAX,
    CODIGO_MIN: CODIGO_MIN,
    CODIGO_MAX: CODIGO_MAX,
    etiquetaRol: etiquetaRol,
    normalizarCodigo: normalizarCodigo,
    validarNombre: validarNombre,
    validarCodigo: validarCodigo,
    validarIntegrantes: validarIntegrantes,
    construirBrigada: construirBrigada,
    construirIntegrante: construirIntegrante,
    puedeAgregarIntegrante: puedeAgregarIntegrante,
    textoCupo: textoCupo,
    estadoBrigada: estadoBrigada,
    estadoMision: estadoMision,
    accionMision: accionMision,
    nuevaActiva: nuevaActiva,
    textoMisionesActivas: textoMisionesActivas,
    firma: firma
  };
})();
