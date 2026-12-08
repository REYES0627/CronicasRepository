(function () {
  "use strict";

  var CLAVE_CODIGO = "cronicas_codigo";
  var CLAVE_NOMBRE = "cronicas_nombre";

  function leer(clave) {
    try {
      return localStorage.getItem(clave);
    } catch (error) {
      return null;
    }
  }

  function escribir(clave, valor) {
    try {
      localStorage.setItem(clave, valor);
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function borrar(clave) {
    try {
      localStorage.removeItem(clave);
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  var sesion = {
    guardar: function (codigo, nombre) {
      escribir(CLAVE_CODIGO, String(codigo || ""));
      escribir(CLAVE_NOMBRE, String(nombre || ""));
    },
    codigo: function () {
      return leer(CLAVE_CODIGO);
    },
    nombre: function () {
      return leer(CLAVE_NOMBRE);
    },
    hayDeBrigada: function () {
      return Boolean(leer(CLAVE_CODIGO));
    },
    cerrar: function () {
      borrar(CLAVE_CODIGO);
      borrar(CLAVE_NOMBRE);
    },
    requerir: function () {
      if (!leer(CLAVE_CODIGO)) {
        window.location.href = "index.html";
        return false;
      }
      return true;
    }
  };

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.sesion = sesion;
})();
