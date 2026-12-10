(function () {
  "use strict";

  var ROTULO_ESCUCHAR = "🔊 Escuchar a La Sombra";
  var ROTULO_DETENER = "■ Detener";
  var ETIQUETA_ESCUCHAR = "Escuchar a La Sombra";
  var ETIQUETA_DETENER = "Detener";
  var PREFERENCIAS_LANG = [
    "es-pe",
    "es-mx",
    "es-us",
    "es-419",
    "es-es"
  ];
  var PATRON_ARCHIVO = /^[a-z0-9-]+$/;
  var ESPERA_VOCES = 1500;

  var botones = [];
  var cacheArchivos = {};
  var sondeos = {};
  var vocesDisponibles = null;
  var reproduciendo = false;
  var origenActual = null;
  var audioActual = null;
  var utteranceActual = null;

  function normalizarOpciones(opciones) {
    var datos =
      opciones && typeof opciones === "object" ? opciones : {};
    var texto =
      typeof datos.texto === "string" ? datos.texto.trim() : "";
    var archivo = "";
    if (
      typeof datos.archivo === "string" &&
      PATRON_ARCHIVO.test(datos.archivo)
    ) {
      archivo = datos.archivo;
    }
    return { texto: texto, archivo: archivo };
  }

  function obtenerVocesEspanol() {
    if (
      !window.speechSynthesis ||
      typeof window.speechSynthesis.getVoices !== "function"
    ) {
      return [];
    }
    var voces = [];
    try {
      voces = window.speechSynthesis.getVoices() || [];
    } catch (error) {
      return [];
    }
    var resultado = [];
    for (var i = 0; i < voces.length; i += 1) {
      var voz = voces[i];
      var lang =
        voz && typeof voz.lang === "string"
          ? voz.lang.toLowerCase()
          : "";
      if (lang.indexOf("es") === 0) {
        resultado.push(voz);
      }
    }
    return resultado;
  }

  function elegirVoz() {
    var voces = obtenerVocesEspanol();
    if (voces.length === 0) {
      return null;
    }
    for (var i = 0; i < PREFERENCIAS_LANG.length; i += 1) {
      for (var j = 0; j < voces.length; j += 1) {
        var lang = String(voces[j].lang || "")
          .toLowerCase()
          .replace("_", "-");
        if (lang === PREFERENCIAS_LANG[i]) {
          return voces[j];
        }
      }
    }
    return voces[0];
  }

  function iniciarVoces() {
    if (
      !window.speechSynthesis ||
      typeof window.speechSynthesis.getVoices !== "function"
    ) {
      vocesDisponibles = false;
      return;
    }

    function revisar() {
      if (obtenerVocesEspanol().length > 0) {
        if (vocesDisponibles !== true) {
          vocesDisponibles = true;
          actualizarBotones();
        }
        return true;
      }
      return false;
    }

    if (revisar()) {
      return;
    }

    function alCambiar() {
      revisar();
    }

    try {
      if (
        typeof window.speechSynthesis.addEventListener === "function"
      ) {
        window.speechSynthesis.addEventListener(
          "voiceschanged",
          alCambiar
        );
      }
    } catch (error) {
      /* Algunos navegadores no emiten el evento. */
    }

    window.setTimeout(function () {
      if (revisar()) {
        return;
      }
      if (vocesDisponibles !== true) {
        vocesDisponibles = false;
        actualizarBotones();
      }
    }, ESPERA_VOCES);
  }

  function disponible(opciones) {
    if (!opciones.texto && !opciones.archivo) {
      return false;
    }
    if (
      opciones.archivo &&
      cacheArchivos[opciones.archivo] === true
    ) {
      return true;
    }
    return vocesDisponibles === true;
  }

  function mismoOrigen(opciones) {
    return Boolean(
      reproduciendo &&
        origenActual &&
        origenActual.texto === opciones.texto &&
        origenActual.archivo === opciones.archivo
    );
  }

  function actualizarBotones() {
    botones.forEach(function (registro) {
      var boton = registro.boton;
      if (!boton) {
        return;
      }
      boton.classList.toggle(
        "oculto",
        !disponible(registro.opciones)
      );
      var activo =
        reproduciendo && mismoOrigen(registro.opciones);
      boton.textContent = activo
        ? ROTULO_DETENER
        : ROTULO_ESCUCHAR;
      boton.setAttribute(
        "aria-label",
        activo ? ETIQUETA_DETENER : ETIQUETA_ESCUCHAR
      );
      boton.setAttribute(
        "aria-pressed",
        activo ? "true" : "false"
      );
    });
  }

  function probarArchivo(nombre) {
    if (!nombre || !PATRON_ARCHIVO.test(nombre)) {
      return;
    }
    if (Object.prototype.hasOwnProperty.call(cacheArchivos, nombre)) {
      return;
    }
    if (sondeos[nombre] === true) {
      return;
    }
    sondeos[nombre] = true;

    var audio;
    try {
      audio = document.createElement("audio");
    } catch (error) {
      cacheArchivos[nombre] = false;
      sondeos[nombre] = false;
      actualizarBotones();
      return;
    }
    audio.preload = "metadata";

    function terminar(existe) {
      if (
        Object.prototype.hasOwnProperty.call(cacheArchivos, nombre)
      ) {
        return;
      }
      cacheArchivos[nombre] = existe;
      sondeos[nombre] = false;
      audio.removeEventListener("loadedmetadata", alCargar);
      audio.removeEventListener("error", alFallar);
      try {
        audio.pause();
      } catch (error) {
        /* El sondeo no se reproduce. */
      }
      audio.removeAttribute("src");
      if (audio.parentNode) {
        audio.parentNode.removeChild(audio);
      }
      actualizarBotones();
    }

    function alCargar() {
      terminar(true);
    }

    function alFallar() {
      terminar(false);
    }

    audio.addEventListener("loadedmetadata", alCargar);
    audio.addEventListener("error", alFallar);

    if (document.body) {
      document.body.appendChild(audio);
    }
    audio.src = "sonidos/" + nombre + ".mp3";
  }

  function bajarMusica(bajar) {
    if (
      window.Cronicas &&
      window.Cronicas.audio &&
      typeof window.Cronicas.audio.bajarMusica === "function"
    ) {
      window.Cronicas.audio.bajarMusica(bajar);
    }
  }

  function finalizar() {
    var audio = audioActual;
    audioActual = null;
    if (audio) {
      try {
        audio.pause();
      } catch (error) {
        /* El audio puede no estar listo. */
      }
      if (audio.parentNode) {
        audio.parentNode.removeChild(audio);
      }
    }

    var utterance = utteranceActual;
    utteranceActual = null;
    if (utterance) {
      utterance.onend = null;
      utterance.onerror = null;
    }

    if (
      window.speechSynthesis &&
      typeof window.speechSynthesis.cancel === "function"
    ) {
      try {
        window.speechSynthesis.cancel();
      } catch (error) {
        /* La voz del navegador puede no estar disponible. */
      }
    }

    reproduciendo = false;
    origenActual = null;
    bajarMusica(false);
    actualizarBotones();
  }

  function hablar(opciones) {
    var texto = String(opciones.texto || "").trim();
    if (
      !texto ||
      !window.speechSynthesis ||
      typeof window.SpeechSynthesisUtterance !== "function"
    ) {
      finalizar();
      return;
    }

    var voz = elegirVoz();
    if (!voz) {
      finalizar();
      return;
    }

    try {
      window.speechSynthesis.cancel();
    } catch (error) {
      /* Sin voz previa que cancelar. */
    }

    var utterance = new window.SpeechSynthesisUtterance(texto);
    utterance.voice = voz;
    utterance.lang = voz.lang;
    utterance.pitch = 0.4;
    utterance.rate = 0.85;
    utterance.volume = 1;
    utterance.onend = function () {
      if (utteranceActual === utterance) {
        finalizar();
      }
    };
    utterance.onerror = function () {
      if (utteranceActual === utterance) {
        finalizar();
      }
    };

    utteranceActual = utterance;
    origenActual = {
      texto: texto,
      archivo: opciones.archivo || ""
    };
    reproduciendo = true;
    bajarMusica(true);
    actualizarBotones();

    try {
      window.speechSynthesis.speak(utterance);
    } catch (error) {
      finalizar();
    }
  }

  function reproducirArchivo(opciones) {
    var audio;
    try {
      audio = document.createElement("audio");
    } catch (error) {
      hablar(opciones);
      return;
    }

    audio.src = "sonidos/" + opciones.archivo + ".mp3";
    audio.preload = "auto";
    audio.volume = 1;
    audioActual = audio;
    origenActual = {
      texto: opciones.texto,
      archivo: opciones.archivo
    };
    reproduciendo = true;
    bajarMusica(true);
    actualizarBotones();

    function alFallar() {
      if (audioActual !== audio) {
        return;
      }
      audioActual = null;
      try {
        audio.pause();
      } catch (error) {
        /* El audio puede no estar listo. */
      }
      if (audio.parentNode) {
        audio.parentNode.removeChild(audio);
      }
      var datos = origenActual
        ? {
            texto: origenActual.texto,
            archivo: origenActual.archivo
          }
        : opciones;
      hablar(datos);
    }

    audio.addEventListener("ended", function () {
      if (audioActual === audio) {
        finalizar();
      }
    });
    audio.addEventListener("error", alFallar);

    var intento;
    try {
      intento = audio.play();
    } catch (error) {
      alFallar();
      return;
    }
    if (intento && typeof intento.catch === "function") {
      intento.catch(function () {
        alFallar();
      });
    }
  }

  function alternar(opciones) {
    if (mismoOrigen(opciones)) {
      finalizar();
      return;
    }
    if (reproduciendo) {
      finalizar();
    }
    if (
      opciones.archivo &&
      cacheArchivos[opciones.archivo] !== false
    ) {
      reproducirArchivo(opciones);
      return;
    }
    hablar(opciones);
  }

  function crearBoton(opciones) {
    var datos = normalizarOpciones(opciones);
    var boton = document.createElement("button");
    boton.type = "button";
    boton.className = "boton-voz-sombra oculto";
    boton.textContent = ROTULO_ESCUCHAR;
    boton.setAttribute("aria-label", ETIQUETA_ESCUCHAR);
    boton.setAttribute("aria-pressed", "false");
    boton.addEventListener("click", function () {
      alternar(datos);
    });

    if (datos.archivo) {
      probarArchivo(datos.archivo);
    }

    botones.push({ boton: boton, opciones: datos });
    actualizarBotones();
    return boton;
  }

  function detenerSiSuena() {
    if (reproduciendo) {
      finalizar();
    }
  }

  function iniciarPortada() {
    if (
      !document.body ||
      !document.body.classList.contains("pagina-portada")
    ) {
      return;
    }
    var caja = document.querySelector(".mensaje-sombra");
    if (!caja || !caja.parentNode) {
      return;
    }
    var texto = String(caja.textContent || "").trim();
    if (!texto) {
      return;
    }
    var boton = crearBoton({
      texto: texto,
      archivo: "sombra-portada"
    });
    caja.parentNode.insertBefore(boton, caja.nextSibling);
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.vozSombra = {
    crearBoton: crearBoton,
    detener: finalizar
  };

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) {
      detenerSiSuena();
    }
  });
  window.addEventListener("pagehide", detenerSiSuena);

  function iniciar() {
    iniciarVoces();
    iniciarPortada();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
