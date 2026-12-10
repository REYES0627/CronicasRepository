(function () {
  "use strict";

  var CLAVE_ACTIVO = "cronicas_sonido_activo";
  var CLAVE_VOLUMEN = "cronicas_sonido_volumen";
  var CLAVE_POSICION = "cronicas_musica_posicion";
  var RUTA_MUSICA = "sonidos/musica-fondo.mp3";
  var VOLUMEN_POR_DEFECTO = 0.3;
  var FACTOR_ATENUADO = 0.25;
  var INTERVALO_POSICION = 2000;
  var NS_SVG = "http://www.w3.org/2000/svg";

  var activo = true;
  var volumen = VOLUMEN_POR_DEFECTO;
  var atenuado = false;
  var musica = null;
  var control = null;
  var boton = null;
  var rango = null;
  var temporizadorPosicion = null;
  var guardadoActivo = false;
  var gestoPendiente = false;
  var noDisponible = false;

  function obtenerAlmacen(tipo) {
    try {
      return window[tipo] || null;
    } catch (error) {
      return null;
    }
  }

  function leer(tipo, clave) {
    var almacen = obtenerAlmacen(tipo);
    if (!almacen) {
      return null;
    }
    try {
      return almacen.getItem(clave);
    } catch (error) {
      return null;
    }
  }

  function escribir(tipo, clave, valor) {
    var almacen = obtenerAlmacen(tipo);
    if (!almacen) {
      return;
    }
    try {
      almacen.setItem(clave, valor);
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function normalizarVolumen(valor) {
    if (valor === null || valor === undefined || valor === "") {
      return VOLUMEN_POR_DEFECTO;
    }
    var numero = Number(valor);
    if (!isFinite(numero)) {
      return VOLUMEN_POR_DEFECTO;
    }
    return Math.min(1, Math.max(0, numero));
  }

  function quitarElemento(elemento) {
    if (elemento && elemento.parentNode) {
      elemento.parentNode.removeChild(elemento);
    }
  }

  function crearMusica() {
    var audio;
    try {
      audio = document.createElement("audio");
    } catch (error) {
      return null;
    }
    audio.loop = true;
    audio.preload = "metadata";
    audio.volume = volumen;
    return audio;
  }

  function crearIcono(silenciado) {
    var svg = document.createElementNS(NS_SVG, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("width", "24");
    svg.setAttribute("height", "24");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("class", "control-sonido__icono");

    var cuerpo = document.createElementNS(NS_SVG, "path");
    cuerpo.setAttribute("d", "M11 5 6 9H3v6h3l5 4z");
    cuerpo.setAttribute("fill", "currentColor");
    svg.appendChild(cuerpo);

    if (silenciado) {
      var aspa = document.createElementNS(NS_SVG, "path");
      aspa.setAttribute("d", "M16 9l5 6M21 9l-5 6");
      aspa.setAttribute("fill", "none");
      aspa.setAttribute("stroke", "currentColor");
      aspa.setAttribute("stroke-width", "2");
      aspa.setAttribute("stroke-linecap", "round");
      svg.appendChild(aspa);
      return svg;
    }

    var ondaCorta = document.createElementNS(NS_SVG, "path");
    ondaCorta.setAttribute("d", "M15.5 8.5a4.5 4.5 0 0 1 0 7");
    ondaCorta.setAttribute("fill", "none");
    ondaCorta.setAttribute("stroke", "currentColor");
    ondaCorta.setAttribute("stroke-width", "2");
    ondaCorta.setAttribute("stroke-linecap", "round");
    svg.appendChild(ondaCorta);

    var ondaLarga = document.createElementNS(NS_SVG, "path");
    ondaLarga.setAttribute("d", "M18 6a8 8 0 0 1 0 12");
    ondaLarga.setAttribute("fill", "none");
    ondaLarga.setAttribute("stroke", "currentColor");
    ondaLarga.setAttribute("stroke-width", "2");
    ondaLarga.setAttribute("stroke-linecap", "round");
    svg.appendChild(ondaLarga);

    return svg;
  }

  function actualizarBoton() {
    if (!boton) {
      return;
    }
    boton.setAttribute(
      "aria-label",
      activo
        ? "Sonido activado, pulsa para silenciar"
        : "Sonido silenciado, pulsa para activar"
    );
    boton.setAttribute("aria-pressed", activo ? "true" : "false");
    boton.textContent = "";
    boton.appendChild(crearIcono(!activo));
  }

  function mostrarControl() {
    if (control || noDisponible || !document.body) {
      return;
    }

    var contenedor = document.createElement("div");
    contenedor.className = "control-sonido";

    boton = document.createElement("button");
    boton.type = "button";
    boton.className = "control-sonido__boton";
    boton.addEventListener("click", alternarSonido);
    actualizarBoton();
    contenedor.appendChild(boton);

    rango = document.createElement("input");
    rango.type = "range";
    rango.min = "0";
    rango.max = "100";
    rango.step = "1";
    rango.value = String(Math.round(volumen * 100));
    rango.className = "control-sonido__volumen";
    rango.setAttribute("aria-label", "Volumen");
    rango.addEventListener("input", alCambiarVolumen);
    contenedor.appendChild(rango);

    document.body.appendChild(contenedor);
    document.body.classList.add("tiene-control-sonido");
    control = contenedor;
  }

  function guardarPosicion() {
    if (!musica) {
      return;
    }
    var tiempo = 0;
    try {
      tiempo = musica.currentTime;
    } catch (error) {
      return;
    }
    if (!isFinite(tiempo) || tiempo < 0) {
      return;
    }
    escribir(
      "sessionStorage",
      CLAVE_POSICION,
      String(Math.floor(tiempo))
    );
  }

  function iniciarTemporizador() {
    if (guardadoActivo) {
      return;
    }
    guardadoActivo = true;
    programarGuardado();
  }

  function programarGuardado() {
    if (!guardadoActivo) {
      return;
    }
    temporizadorPosicion = window.setTimeout(function () {
      guardarPosicion();
      programarGuardado();
    }, INTERVALO_POSICION);
  }

  function detenerTemporizador() {
    guardadoActivo = false;
    if (temporizadorPosicion === null) {
      return;
    }
    window.clearTimeout(temporizadorPosicion);
    temporizadorPosicion = null;
  }

  function intentarReproducir() {
    if (!musica) {
      return Promise.resolve(false);
    }
    var intento;
    try {
      intento = musica.play();
    } catch (error) {
      return Promise.resolve(false);
    }
    if (!intento || typeof intento.then !== "function") {
      return Promise.resolve(true);
    }
    return intento.then(
      function () {
        return true;
      },
      function () {
        return false;
      }
    );
  }

  function iniciarReproduccion() {
    if (!musica || !activo || noDisponible) {
      return;
    }
    intentarReproducir().then(function (reproduce) {
      if (!reproduce && activo && !noDisponible) {
        registrarGesto();
      }
    });
  }

  function pausarMusica() {
    if (!musica) {
      return;
    }
    try {
      musica.pause();
    } catch (error) {
      /* La pausa puede fallar si el audio aún no está listo. */
    }
  }

  function alPrimerGesto() {
    quitarGesto();
    if (!musica || !activo || noDisponible) {
      return;
    }
    intentarReproducir();
  }

  function registrarGesto() {
    if (gestoPendiente) {
      return;
    }
    gestoPendiente = true;
    document.addEventListener("pointerdown", alPrimerGesto, true);
    document.addEventListener("keydown", alPrimerGesto, true);
    document.addEventListener("touchstart", alPrimerGesto, true);
  }

  function quitarGesto() {
    if (!gestoPendiente) {
      return;
    }
    gestoPendiente = false;
    document.removeEventListener("pointerdown", alPrimerGesto, true);
    document.removeEventListener("keydown", alPrimerGesto, true);
    document.removeEventListener("touchstart", alPrimerGesto, true);
  }

  function aplicarVolumen() {
    if (!musica) {
      return;
    }
    var valor = atenuado ? volumen * FACTOR_ATENUADO : volumen;
    try {
      musica.volume = normalizarVolumen(valor);
    } catch (error) {
      /* Algunos navegadores pueden rechazar el volumen. */
    }
  }

  function alCambiarVolumen() {
    if (!rango) {
      return;
    }
    volumen = normalizarVolumen(Number(rango.value) / 100);
    aplicarVolumen();
    escribir("localStorage", CLAVE_VOLUMEN, String(volumen));
  }

  function alternarSonido() {
    activo = !activo;
    escribir("localStorage", CLAVE_ACTIVO, activo ? "1" : "0");
    actualizarBoton();
    if (activo) {
      iniciarReproduccion();
      return;
    }
    pausarMusica();
    quitarGesto();
  }

  function alCargarMetadatos() {
    mostrarControl();

    var guardada = leer("sessionStorage", CLAVE_POSICION);
    var segundos = Number(guardada);
    if (isFinite(segundos) && segundos > 0) {
      try {
        var duracion = musica.duration;
        if (!isFinite(duracion) || duracion <= 0 || segundos < duracion) {
          musica.currentTime = segundos;
        }
      } catch (error) {
        /* Si no se puede retomar, la música sigue desde el inicio. */
      }
    }
  }

  function alPoderReproducir() {
    mostrarControl();
  }

  function alFallar() {
    noDisponible = true;
    detenerTemporizador();
    quitarGesto();
    if (control) {
      quitarElemento(control);
      control = null;
      boton = null;
      rango = null;
      if (document.body) {
        document.body.classList.remove("tiene-control-sonido");
      }
    }
  }

  function alCambiarVisibilidad() {
    if (document.hidden) {
      pausarMusica();
      return;
    }
    if (activo) {
      iniciarReproduccion();
    }
  }

  function reproducirEfecto(nombre) {
    if (!activo || typeof nombre !== "string") {
      return;
    }
    if (!/^[a-z0-9-]+$/.test(nombre)) {
      return;
    }

    var efecto;
    try {
      efecto = document.createElement("audio");
    } catch (error) {
      return;
    }
    efecto.src = "sonidos/" + nombre + ".mp3";
    efecto.preload = "auto";
    efecto.volume = volumen;

    var intento;
    try {
      intento = efecto.play();
    } catch (error) {
      return;
    }
    if (intento && typeof intento.catch === "function") {
      intento.catch(function () {
        /* El navegador puede bloquearlo o el archivo puede faltar. */
      });
    }
  }

  function bajarMusica(bajar) {
    atenuado = Boolean(bajar);
    aplicarVolumen();
  }

  function estaActivo() {
    return activo;
  }

  function iniciar() {
    activo = leer("localStorage", CLAVE_ACTIVO) !== "0";
    volumen = normalizarVolumen(
      leer("localStorage", CLAVE_VOLUMEN)
    );

    musica = crearMusica();
    if (!musica) {
      return;
    }

    musica.addEventListener("loadedmetadata", alCargarMetadatos);
    musica.addEventListener("canplay", alPoderReproducir);
    musica.addEventListener("playing", iniciarTemporizador);
    musica.addEventListener("pause", detenerTemporizador);
    musica.addEventListener("ended", detenerTemporizador);
    musica.addEventListener("error", alFallar);

    document.addEventListener("visibilitychange", alCambiarVisibilidad);
    window.addEventListener("pagehide", guardarPosicion);

    musica.src = RUTA_MUSICA;
    iniciarReproduccion();
  }

  window.Cronicas = window.Cronicas || {};
  window.Cronicas.audio = {
    reproducirEfecto: reproducirEfecto,
    bajarMusica: bajarMusica,
    estaActivo: estaActivo
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
