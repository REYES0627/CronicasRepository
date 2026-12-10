(function () {
  "use strict";

  var CLAVE_SELLOS = "cronicas_sellos_vistos";
  var DURACION_CAPA = 3000;

  var cola = [];
  var capaActual = null;
  var temporizador = null;

  function leerVistos() {
    try {
      var texto = window.localStorage.getItem(CLAVE_SELLOS);
      if (texto === null) {
        return null;
      }
      var datos = JSON.parse(texto);
      if (!Array.isArray(datos)) {
        return null;
      }
      var numeros = [];
      datos.forEach(function (valor) {
        var numero = Number(valor);
        if (isFinite(numero) && numero > 0) {
          numeros.push(numero);
        }
      });
      return numeros;
    } catch (error) {
      return null;
    }
  }

  function guardarVistos(numeros) {
    try {
      window.localStorage.setItem(CLAVE_SELLOS, JSON.stringify(numeros));
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function selladasDe(misiones) {
    var numeros = [];
    if (!Array.isArray(misiones)) {
      return numeros;
    }
    misiones.forEach(function (mision) {
      if (!mision || mision.sello !== true) {
        return;
      }
      var numero = Number(mision.numero);
      if (isFinite(numero) && numero > 0) {
        numeros.push(numero);
      }
    });
    return numeros;
  }

  function revisarSellos(misiones) {
    if (!Array.isArray(misiones) || misiones.length === 0) {
      return;
    }
    var selladas = selladasDe(misiones);
    var vistos = leerVistos();

    if (vistos === null) {
      guardarVistos(selladas);
      return;
    }

    var nuevas = [];
    selladas.forEach(function (numero) {
      if (vistos.indexOf(numero) === -1) {
        nuevas.push(numero);
        vistos.push(numero);
      }
    });

    if (nuevas.length === 0) {
      return;
    }

    guardarVistos(vistos);
    nuevas.forEach(function (numero) {
      cola.push(numero);
    });
    mostrarSiguiente();
  }

  function alPulsarTecla(evento) {
    if (evento.key === "Escape") {
      evento.preventDefault();
      cerrarCapa();
    }
  }

  function cerrarCapa() {
    if (temporizador !== null) {
      window.clearTimeout(temporizador);
      temporizador = null;
    }
    document.removeEventListener("keydown", alPulsarTecla, true);
    if (capaActual && capaActual.parentNode) {
      capaActual.parentNode.removeChild(capaActual);
    }
    capaActual = null;
    mostrarSiguiente();
  }

  function reproducirSello() {
    if (
      window.Cronicas &&
      window.Cronicas.audio &&
      typeof window.Cronicas.audio.reproducirEfecto === "function"
    ) {
      window.Cronicas.audio.reproducirEfecto("efecto-sello");
    }
  }

  function mostrarSiguiente() {
    if (capaActual || cola.length === 0 || !document.body) {
      return;
    }

    var numero = cola.shift();
    var capa = document.createElement("div");
    capa.className = "capa-sello";
    capa.setAttribute("role", "status");
    capa.setAttribute("aria-live", "polite");
    capa.addEventListener("click", cerrarCapa);

    var contenido = document.createElement("div");
    contenido.className = "capa-sello__contenido";

    var destello = document.createElement("span");
    destello.className = "capa-sello__destello";
    destello.setAttribute("aria-hidden", "true");
    contenido.appendChild(destello);

    var imagen = document.createElement("img");
    imagen.className = "capa-sello__sello";
    imagen.src = "img/sello-restaurado.svg";
    imagen.alt = "";
    contenido.appendChild(imagen);

    var texto = document.createElement("p");
    texto.className = "capa-sello__texto";
    contenido.appendChild(texto);

    capa.appendChild(contenido);
    document.body.appendChild(capa);
    texto.textContent = "Misión " + numero + " restaurada";
    capaActual = capa;

    document.addEventListener("keydown", alPulsarTecla, true);
    temporizador = window.setTimeout(cerrarCapa, DURACION_CAPA);
    reproducirSello();
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.efectos = {
    revisarSellos: revisarSellos
  };
})();
