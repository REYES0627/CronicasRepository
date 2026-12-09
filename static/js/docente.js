(function () {
  "use strict";

  var CLAVE = "cronicas_clave_docente";

  function hayClave() {
    try {
      return Boolean(sessionStorage.getItem(CLAVE));
    } catch (error) {
      return false;
    }
  }

  function guardarClave(clave) {
    try {
      sessionStorage.setItem(CLAVE, String(clave));
      return true;
    } catch (error) {
      return false;
    }
  }

  function borrarClave() {
    try {
      sessionStorage.removeItem(CLAVE);
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function requerir() {
    if (!hayClave()) {
      window.location.href = "login.html";
      return false;
    }
    return true;
  }

  function cerrarSesion() {
    borrarClave();
    window.location.href = "login.html";
  }

  function llamar(ruta, opciones) {
    var ajustes = {};
    var origen = opciones || {};
    Object.keys(origen).forEach(function (nombre) {
      ajustes[nombre] = origen[nombre];
    });
    ajustes.rol = "docente";

    return Cronicas.api.llamar(ruta, ajustes).catch(
      function (error) {
        if (error && error.status === 401) {
          borrarClave();
          window.location.href = "login.html?motivo=clave";
        }
        throw error;
      }
    );
  }

  function pintarNavegacion(actual) {
    var nav = document.getElementById("navegacion-docente");
    if (!nav) {
      return;
    }

    nav.textContent = "";
    var enlaces = [
      { texto: "Brigadas", destino: "brigadas.html" },
      { texto: "Misiones", destino: "misiones.html" },
      { texto: "Por calificar", destino: "pendientes.html" },
      { texto: "Respuestas", destino: "respuestas.html" },
      { texto: "Ajustes", destino: "ajustes.html" },
      { texto: "Resultados", destino: "resultados.html" },
      { texto: "Cierre", destino: "cierre.html" }
    ];

    enlaces.forEach(function (item) {
      var enlace = document.createElement("a");
      enlace.textContent = item.texto;
      enlace.href = item.destino;
      if (item.destino === actual) {
        enlace.className = "activo";
        enlace.setAttribute("aria-current", "page");
      }
      nav.appendChild(enlace);
    });

    var salir = document.createElement("button");
    salir.type = "button";
    salir.className = "boton-secundario";
    salir.textContent = "Salir";
    salir.addEventListener("click", cerrarSesion);
    nav.appendChild(salir);
  }

  function anunciar(texto) {
    var anuncios = document.getElementById("anuncios");
    if (!anuncios) {
      return;
    }
    anuncios.textContent = "";
    anuncios.textContent = texto;
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.docente = {
    hayClave: hayClave,
    guardarClave: guardarClave,
    borrarClave: borrarClave,
    requerir: requerir,
    cerrarSesion: cerrarSesion,
    llamar: llamar,
    pintarNavegacion: pintarNavegacion,
    anunciar: anunciar
  };
})();
