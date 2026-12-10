(function () {
  "use strict";

  var TEXTOS_ESTADO = {
    cerrada: "Cerrada",
    abierta: "Abierta",
    enviada: "Enviada, en revisión",
    calificada: "Calificada"
  };

  var idMision = 0;
  var detalle = null;
  var fuentesPorCodigo = {};
  var retosPorId = {};
  var respuestas = [];
  var firmasEstado = {};
  var firmasZona = {};
  var firmaResumen = null;
  var envioDeshabilitado = false;
  var candado = false;
  var refrescoPendiente = false;
  var sondeoIniciado = false;
  var franjaRestaurada = null;
  var efectoCorrectoHecho = false;
  var elementos = {};

  function crear(etiqueta, clase, texto) {
    var elemento = document.createElement(etiqueta);
    if (clase) {
      elemento.className = clase;
    }
    if (texto !== undefined && texto !== null) {
      elemento.textContent = String(texto);
    }
    return elemento;
  }

  function quitar(elemento) {
    if (elemento && elemento.parentNode) {
      elemento.parentNode.removeChild(elemento);
    }
  }

  function anunciar(texto) {
    if (elementos.anuncios) {
      elementos.anuncios.textContent = texto;
    }
  }

  function reproducirEfecto(nombre) {
    if (
      !window.Cronicas ||
      !Cronicas.audio ||
      typeof Cronicas.audio.reproducirEfecto !== "function"
    ) {
      return;
    }
    Cronicas.audio.reproducirEfecto(nombre);
  }

  function mostrarAviso(texto) {
    if (!elementos.avisos) {
      return;
    }
    elementos.avisos.textContent = texto;
    elementos.avisos.classList.remove("oculto");
  }

  function ocultarAviso() {
    if (!elementos.avisos) {
      return;
    }
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function mostrarReconectando() {
    mostrarAviso("Reconectando con el archivo…");
  }

  function mostrarErrorConReintento() {
    if (!elementos.avisos) {
      return;
    }
    elementos.avisos.textContent = "";
    elementos.avisos.appendChild(
      document.createTextNode("No hay conexión con el servidor. ")
    );
    var boton = crear("button", "boton", "Reintentar");
    boton.type = "button";
    boton.addEventListener("click", function () {
      ocultarAviso();
      iniciarCarga();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
  }

  function leerBorrador(claveBorrador) {
    try {
      var texto = window.localStorage.getItem(claveBorrador);
      if (!texto) {
        return null;
      }
      var datos = JSON.parse(texto);
      if (datos && typeof datos === "object") {
        return datos;
      }
      return null;
    } catch (error) {
      return null;
    }
  }

  function guardarBorrador(claveBorrador, datos) {
    try {
      window.localStorage.setItem(
        claveBorrador,
        JSON.stringify(datos)
      );
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function borrarBorrador(claveBorrador) {
    try {
      window.localStorage.removeItem(claveBorrador);
    } catch (error) {
      /* El almacenamiento puede no estar disponible. */
    }
  }

  function esRutaLocalImagen(valor) {
    if (typeof valor !== "string") {
      return false;
    }
    return (
      valor.indexOf("img/") === 0 ||
      valor.indexOf("/img/") === 0
    );
  }

  function agregarMetadato(lista, etiqueta, valor) {
    if (
      valor === null ||
      valor === undefined ||
      String(valor).trim() === ""
    ) {
      return;
    }
    lista.appendChild(crear("dt", null, etiqueta));
    lista.appendChild(crear("dd", null, valor));
  }

  function esLineaDePista(linea) {
    var minusculas = linea.toLowerCase();
    return (
      minusculas.indexOf("pista crítica:") === 0 ||
      minusculas.indexOf("pista critica:") === 0
    );
  }

  function separarPista(contenido) {
    var texto = typeof contenido === "string" ? contenido : "";
    var lineas = texto.split("\n");
    var normales = [];
    var pista = [];
    var enPista = false;

    lineas.forEach(function (linea) {
      var limpia = linea.trim();
      if (!enPista && esLineaDePista(limpia)) {
        enPista = true;
        pista.push(limpia.replace(/^pista cr[ií]tica:\s*/i, ""));
        return;
      }
      if (enPista) {
        if (limpia === "") {
          enPista = false;
          return;
        }
        pista.push(limpia);
        return;
      }
      normales.push(linea);
    });

    return {
      texto: normales.join("\n").replace(/\s+$/, ""),
      pista: pista.join(" ").trim()
    };
  }

  function crearPista(texto) {
    var caja = crear("aside", "pista");
    var etiqueta = crear("p", "pista__etiqueta");
    var icono = crear("span", "pista__icono", "◆");
    icono.setAttribute("aria-hidden", "true");
    etiqueta.appendChild(icono);
    etiqueta.appendChild(crear("span", null, "PISTA"));
    caja.appendChild(etiqueta);
    caja.appendChild(crear("p", "pista__texto", texto));
    return caja;
  }

  var visorAbierto = null;
  var visorDisparador = null;

  function cerrarVisor() {
    if (!visorAbierto) {
      return;
    }
    var disparador = visorDisparador;
    document.removeEventListener(
      "keydown",
      manejarTecladoVisor,
      true
    );
    quitar(visorAbierto.fondo);
    visorAbierto = null;
    visorDisparador = null;
    if (disparador && disparador.focus) {
      disparador.focus();
    }
  }

  function manejarTecladoVisor(evento) {
    if (!visorAbierto) {
      return;
    }
    if (evento.key === "Escape") {
      evento.preventDefault();
      cerrarVisor();
      return;
    }
    if (evento.key !== "Tab") {
      return;
    }
    var enfocables = visorAbierto.dialogo.querySelectorAll(
      "button, [href]"
    );
    if (enfocables.length === 0) {
      evento.preventDefault();
      return;
    }
    var primero = enfocables[0];
    var ultimo = enfocables[enfocables.length - 1];
    if (evento.shiftKey && document.activeElement === primero) {
      evento.preventDefault();
      ultimo.focus();
      return;
    }
    if (!evento.shiftKey && document.activeElement === ultimo) {
      evento.preventDefault();
      primero.focus();
    }
  }

  function abrirVisor(fuente, disparador) {
    if (visorAbierto) {
      return;
    }

    var fondo = crear("div", "visor");
    var dialogo = crear("div", "visor__dialogo");
    dialogo.setAttribute("role", "dialog");
    dialogo.setAttribute("aria-modal", "true");
    dialogo.setAttribute(
      "aria-label",
      "Imagen ampliada: " + (fuente.titulo || fuente.codigo)
    );

    var imagen = document.createElement("img");
    imagen.className = "visor__imagen";
    imagen.src = fuente.imagen_url;
    imagen.alt = fuente.titulo || "";
    dialogo.appendChild(imagen);

    dialogo.appendChild(
      crear("p", "visor__pie", fuente.titulo || fuente.codigo)
    );

    var acciones = crear("div", "visor__acciones");
    var botonCerrar = crear("button", "boton", "Cerrar");
    botonCerrar.type = "button";
    botonCerrar.addEventListener("click", cerrarVisor);
    acciones.appendChild(botonCerrar);
    dialogo.appendChild(acciones);

    fondo.appendChild(dialogo);
    fondo.addEventListener("click", function (evento) {
      if (evento.target === fondo) {
        cerrarVisor();
      }
    });

    document.body.appendChild(fondo);
    visorAbierto = { fondo: fondo, dialogo: dialogo };
    visorDisparador = disparador;
    document.addEventListener(
      "keydown",
      manejarTecladoVisor,
      true
    );
    botonCerrar.focus();
  }

  function crearMiniatura(fuente) {
    var bloque = crear("div", "fuente__multimedia");
    var boton = crear("button", "fuente__miniatura");
    boton.type = "button";
    boton.setAttribute("aria-haspopup", "dialog");
    boton.setAttribute(
      "aria-label",
      "Ampliar imagen: " + (fuente.titulo || fuente.codigo)
    );

    var imagen = document.createElement("img");
    imagen.className = "fuente__imagen";
    imagen.src = fuente.imagen_url;
    imagen.alt = "";
    boton.appendChild(imagen);
    boton.addEventListener("click", function () {
      abrirVisor(fuente, boton);
    });

    bloque.appendChild(boton);
    bloque.appendChild(
      crear(
        "p",
        "fuente__indicacion",
        "Toca la imagen para ampliarla"
      )
    );
    return bloque;
  }

  function crearFuente(fuente) {
    var articulo = crear("article", "documento fuente");
    articulo.id = "fuente-" + fuente.codigo;

    var barra = crear("div", "barra-negra");
    barra.setAttribute("aria-hidden", "true");
    articulo.appendChild(barra);

    var cabecera = crear("header", "fuente__cabecera");
    cabecera.appendChild(
      crear("span", "etiqueta-codigo", fuente.codigo)
    );
    cabecera.appendChild(crear("h3", null, fuente.titulo));
    articulo.appendChild(cabecera);

    articulo.appendChild(
      crear("p", "fuente__tipo", "Tipo: " + fuente.tipo)
    );

    var metadatos = crear("dl", "fuente__metadatos");
    agregarMetadato(metadatos, "Autor", fuente.autor);
    agregarMetadato(metadatos, "Fecha", fuente.fecha);
    agregarMetadato(metadatos, "Lugar", fuente.lugar);
    articulo.appendChild(metadatos);

    if (esRutaLocalImagen(fuente.imagen_url)) {
      articulo.appendChild(crearMiniatura(fuente));
    }

    if (fuente.contenido) {
      var partes = separarPista(fuente.contenido);
      if (partes.texto) {
        articulo.appendChild(
          crear("p", "fuente__contenido", partes.texto)
        );
      }
      if (partes.pista) {
        articulo.appendChild(crearPista(partes.pista));
      }
    }
    if (fuente.referencia) {
      articulo.appendChild(
        crear(
          "p",
          "fuente__referencia",
          "Referencia: " + fuente.referencia
        )
      );
    }
    if (fuente.licencia) {
      articulo.appendChild(
        crear(
          "p",
          "fuente__licencia",
          "Licencia: " + fuente.licencia
        )
      );
    }

    return articulo;
  }

  function pintarMensajeSombra() {
    if (
      detalle.mensaje_sombra === null ||
      detalle.mensaje_sombra === undefined
    ) {
      return;
    }
    var caja = crear("div", "mensaje-sombra");
    var imagen = document.createElement("img");
    imagen.src = "img/sombra.svg";
    imagen.alt = "";
    imagen.width = 96;
    imagen.height = 125;
    caja.appendChild(imagen);
    caja.appendChild(crear("p", null, detalle.mensaje_sombra));
    if (
      window.Cronicas &&
      Cronicas.vozSombra &&
      typeof Cronicas.vozSombra.crearBoton === "function"
    ) {
      caja.appendChild(
        Cronicas.vozSombra.crearBoton({
          texto: detalle.mensaje_sombra,
          archivo: "sombra-mision-" + detalle.numero
        })
      );
    }
    elementos.sombra.appendChild(caja);
  }

  function pintarFuentes() {
    (detalle.fuentes || []).forEach(function (fuente) {
      fuentesPorCodigo[fuente.codigo] = fuente;
      elementos.fuentes.appendChild(crearFuente(fuente));
    });
  }

  function pintarRetosBase() {
    (detalle.retos || []).forEach(function (reto) {
      var articulo = crear("article", "documento reto");
      articulo.id = "reto-" + reto.orden;
      articulo.appendChild(
        crear("h3", "reto__titulo", "Reto " + reto.orden)
      );
      articulo.appendChild(crear("p", null, reto.enunciado));

      if (reto.fuente_codigo !== null && reto.fuente_codigo !== undefined) {
        var referencia = crear("p", "reto__fuente");
        referencia.appendChild(document.createTextNode("Fuente: "));
        var enlace = crear("a", null, reto.fuente_codigo);
        enlace.href = "#fuente-" + reto.fuente_codigo;
        referencia.appendChild(enlace);
        articulo.appendChild(referencia);
      }

      articulo.appendChild(
        crear("p", "reto__evaluacion", "Se evalúa:")
      );
      var lista = crear("ul", "criterios-lista");
      (reto.criterios || []).forEach(function (criterio) {
        var texto =
          criterio.descripcion +
          " — " +
          criterio.puntos_max +
          " pts";
        if (criterio.califica === "auto") {
          texto += " (corrección automática)";
        }
        lista.appendChild(crear("li", null, texto));
      });
      articulo.appendChild(lista);

      var zonaEstado = crear("div", "zona-estado");
      zonaEstado.tabIndex = -1;
      articulo.appendChild(zonaEstado);

      var zonaRespuesta = crear("div", "zona-respuesta");
      articulo.appendChild(zonaRespuesta);

      elementos.retos.appendChild(articulo);
      retosPorId[reto.id] = {
        reto: reto,
        zonaEstado: zonaEstado,
        zonaRespuesta: zonaRespuesta
      };
    });
  }

  function aplicarColorMision() {
    var numero = Number(detalle.numero);
    document.body.classList.remove(
      "mision-1",
      "mision-2",
      "mision-3",
      "mision-4"
    );
    if (numero >= 1 && numero <= 4) {
      document.body.classList.add("mision-" + numero);
    }
  }

  function prepararDetalle() {
    document.title =
      "Misión " +
      detalle.numero +
      " · Crónicas de Resistencia";
    aplicarColorMision();
    elementos.titulo.textContent =
      "Misión " + detalle.numero + ": " + detalle.titulo;
    elementos.capacidad.textContent = detalle.capacidad || "";

    elementos.fuentes.textContent = "";
    elementos.retos.textContent = "";
    elementos.sombra.textContent = "";
    fuentesPorCodigo = {};
    retosPorId = {};
    respuestas = [];
    firmasEstado = {};
    firmasZona = {};
    firmaResumen = null;

    pintarMensajeSombra();
    pintarFuentes();
    pintarRetosBase();

    elementos.contenido.classList.remove("oculto");
    elementos.estadoCarga.classList.add("oculto");
  }

  function iniciarCarga() {
    ocultarAviso();
    elementos.estadoCarga.textContent = "Cargando el archivo…";
    elementos.estadoCarga.classList.remove("oculto");
    Cronicas.api
      .llamar("/api/misiones/" + idMision)
      .then(function (datos) {
        detalle = datos;
        prepararDetalle();
        if (!sondeoIniciado) {
          sondeoIniciado = true;
          Cronicas.api.iniciarSondeo(actualizar, 5000);
        }
      })
      .catch(function (error) {
        mostrarErrorCarga(error);
      });
  }

  function mostrarErrorCarga(error) {
    var estado =
      error && typeof error.status === "number" ? error.status : 0;
    if (estado === 403 || estado === 404) {
      elementos.contenido.classList.add("oculto");
      elementos.resumen.classList.add("oculto");
      elementos.sombra.textContent = "";
      elementos.estadoCarga.textContent =
        estado === 403
          ? "Esta misión aún no está disponible."
          : "La misión no existe.";
      elementos.estadoCarga.appendChild(
        document.createTextNode(" ")
      );
      var enlace = crear("a", null, "Volver a misiones");
      enlace.href = "misiones.html";
      elementos.estadoCarga.appendChild(enlace);
      elementos.estadoCarga.classList.remove("oculto");
      return;
    }
    elementos.estadoCarga.classList.add("oculto");
    mostrarErrorConReintento();
  }

  function ajustarBotonesEnvio() {
    var botones = elementos.retos.querySelectorAll(
      "button[data-enviar]"
    );
    for (var i = 0; i < botones.length; i += 1) {
      var boton = botones[i];
      boton.disabled =
        envioDeshabilitado ||
        boton.getAttribute("data-sin-evidencias") === "1" ||
        boton.getAttribute("data-enviando") === "1";
    }
  }

  function ajustarBloqueo(mision) {
    envioDeshabilitado = mision.activa === false;
    if (envioDeshabilitado) {
      mostrarAviso(
        "El docente cerró esta misión por ahora. Puedes leer tus respuestas, pero no enviar nuevas."
      );
    }
    ajustarBotonesEnvio();
  }

  function pintarResumen(lista) {
    var mision = null;
    var misiones = Array.isArray(lista.misiones)
      ? lista.misiones
      : [];
    for (var i = 0; i < misiones.length; i += 1) {
      if (Number(misiones[i].id) === idMision) {
        mision = misiones[i];
        break;
      }
    }
    if (!mision) {
      return;
    }

    var firma = JSON.stringify({
      estado: mision.estado,
      puntos: mision.puntos,
      puntaje_max: mision.puntaje_max,
      porcentaje: mision.porcentaje,
      activa: mision.activa
    });
    if (firma !== firmaResumen) {
      firmaResumen = firma;
      elementos.resumenEstado.textContent = "";
      elementos.resumenEstado.appendChild(
        crear(
          "span",
          "insignia insignia--" + mision.estado,
          TEXTOS_ESTADO[mision.estado] || mision.estado
        )
      );
      elementos.resumenPuntos.textContent =
        "Puntos: " +
        mision.puntos +
        " de " +
        mision.puntaje_max;

      elementos.resumenBarra.textContent = "";
      var barra = crear("div", "barra-archivo");
      barra.setAttribute("role", "progressbar");
      barra.setAttribute("aria-valuemin", "0");
      barra.setAttribute("aria-valuemax", "100");
      barra.setAttribute("aria-valuenow", String(mision.porcentaje));
      barra.setAttribute("aria-label", "Archivo restaurado");
      var relleno = crear("div", "barra-archivo__relleno");
      relleno.style.width = mision.porcentaje + "%";
      barra.appendChild(relleno);
      elementos.resumenBarra.appendChild(barra);
      elementos.resumenPorcentaje.textContent =
        "Archivo restaurado: " + mision.porcentaje + " %";
      elementos.resumen.classList.remove("oculto");
    }

    pintarFranja(mision);
    ajustarBloqueo(mision);
  }

  function pintarFranja(mision) {
    var restaurada = mision.sello === true;
    if (franjaRestaurada === restaurada) {
      return;
    }
    franjaRestaurada = restaurada;

    var franja = elementos.franja;
    if (!franja) {
      return;
    }

    franja.textContent = "";
    franja.classList.toggle(
      "franja-documentos--restaurada",
      restaurada
    );

    if (restaurada) {
      var sello = document.createElement("img");
      sello.className = "franja-documentos__sello";
      sello.src = "img/sello-restaurado.svg";
      sello.alt = "";
      franja.appendChild(sello);
    }

    franja.appendChild(
      crear(
        "p",
        "franja-documentos__texto",
        restaurada
          ? "DOCUMENTOS RESTAURADOS"
          : "DOCUMENTOS ALTERADOS"
      )
    );
  }

  function avisarRespuestaCorrecta(calificaciones) {
    if (efectoCorrectoHecho) {
      return;
    }
    if (!detalle || Number(detalle.numero) !== 2) {
      return;
    }
    var correcto = false;
    calificaciones.forEach(function (calificacion) {
      if (!calificacion) {
        return;
      }
      var retro = calificacion.retroalimentacion;
      if (
        typeof retro === "string" &&
        retro.trim().toLowerCase() === "correcto"
      ) {
        correcto = true;
      }
    });
    if (!correcto) {
      return;
    }
    efectoCorrectoHecho = true;
    reproducirEfecto("efecto-correcto");
  }

  function pintarEstadoReto(datos, ultima) {
    var reto = datos.reto;
    var firma = Cronicas.logica.firmaEstado(ultima);
    if (firmasEstado[reto.id] === firma) {
      return;
    }
    firmasEstado[reto.id] = firma;

    var zona = datos.zonaEstado;
    zona.textContent = "";

    var estado = ultima ? ultima.estado : null;
    var clase = "insignia";
    if (estado === "por_corregir") {
      clase += " insignia--corregir";
    } else if (estado === "pendiente") {
      clase += " insignia--enviada";
    } else if (estado === "calificada") {
      clase += " insignia--calificada";
    } else {
      clase += " insignia--abierta";
    }
    zona.appendChild(
      crear(
        "span",
        clase,
        Cronicas.logica.etiquetaEstado(ultima)
      )
    );

    if (ultima) {
      zona.appendChild(
        crear("span", "version-reto", "Versión " + ultima.version)
      );
    }

    var calificaciones = ultima && Array.isArray(ultima.calificaciones)
      ? ultima.calificaciones
      : [];
    if (estado === "calificada") {
      avisarRespuestaCorrecta(calificaciones);
    }
    if (
      (estado === "calificada" || estado === "por_corregir") &&
      calificaciones.length > 0
    ) {
      zona.appendChild(
        crear(
          "p",
          "puntos-reto",
          "Puntos: " + ultima.puntos + " de " + ultima.puntos_max
        )
      );
      calificaciones.forEach(function (calificacion) {
        var fila = crear("div", "resultado-criterio");
        fila.appendChild(
          crear(
            "span",
            "resultado-criterio__descripcion",
            calificacion.descripcion
          )
        );
        fila.appendChild(
          crear(
            "span",
            "resultado-criterio__puntos",
            calificacion.puntos + " de " + calificacion.puntos_max
          )
        );
        if (
          calificacion.retroalimentacion !== null &&
          calificacion.retroalimentacion !== undefined &&
          String(calificacion.retroalimentacion).trim() !== ""
        ) {
          fila.appendChild(
            crear(
              "p",
              "resultado-criterio__retro",
              calificacion.retroalimentacion
            )
          );
        }
        zona.appendChild(fila);
      });
    }

    if (estado === "por_corregir") {
      zona.appendChild(
        crear(
          "p",
          "aviso-correccion",
          "El docente pidió una corrección. Revisa la retroalimentación, ajusta tu respuesta y vuelve a enviarla."
        )
      );
    }
    if (
      estado === "calificada" &&
      Number(ultima.puntos) < Number(ultima.puntos_max)
    ) {
      zona.appendChild(
        crear(
          "p",
          "nota-reto",
          "Revisa con tu docente lo que aún falta para completar este reto."
        )
      );
    }
    if (estado === "pendiente") {
      zona.appendChild(
        crear(
          "p",
          "nota-reto",
          "Tu respuesta está en revisión. Cuando el docente la califique, el puntaje aparecerá aquí."
        )
      );
    }
  }

  function crearSoloLectura(datos, ultima, zona) {
    var reto = datos.reto;
    zona.appendChild(crear("h4", null, "Lo que enviaste"));
    var contenido =
      ultima && ultima.contenido ? ultima.contenido : {};

    if (reto.tipo_respuesta === "texto") {
      zona.appendChild(
        crear(
          "p",
          "texto-plano",
          typeof contenido.texto === "string"
            ? contenido.texto
            : ""
        )
      );
      if (
        Array.isArray(contenido.evidencias) &&
        contenido.evidencias.length > 0
      ) {
        zona.appendChild(
          crear(
            "p",
            "evidencias-enviadas__titulo",
            "Evidencias:"
          )
        );
        var listaEvidencias = crear("ul", "lista-enviada");
        contenido.evidencias.forEach(function (codigo) {
          var fuente = fuentesPorCodigo[codigo];
          listaEvidencias.appendChild(
            crear(
              "li",
              null,
              fuente
                ? codigo + " — " + fuente.titulo
                : codigo
            )
          );
        });
        zona.appendChild(listaEvidencias);
      }
      return;
    }

    if (reto.tipo_respuesta === "orden") {
      var orden = Array.isArray(contenido.orden)
        ? contenido.orden
        : [];
      var listaOrden = crear("ol", "lista-enviada");
      orden.forEach(function (codigo, indice) {
        var fuente = fuentesPorCodigo[codigo];
        listaOrden.appendChild(
          crear(
            "li",
            null,
            indice +
              1 +
              ". " +
              codigo +
              (fuente ? " — " + fuente.titulo : "")
          )
        );
      });
      zona.appendChild(listaOrden);
      return;
    }

    if (reto.tipo_respuesta === "lugar") {
      var lugares =
        contenido.lugares && typeof contenido.lugares === "object"
          ? contenido.lugares
          : {};
      var lista = crear("ul", "lista-enviada");
      var fuentesEvento = (detalle.fuentes || [])
        .filter(function (fuente) {
          return fuente.tipo === "evento";
        })
        .slice()
        .sort(function (a, b) {
          return a.codigo.localeCompare(b.codigo);
        });
      fuentesEvento.forEach(function (fuente) {
        var idLugar = lugares[fuente.codigo] || "";
        var etiqueta = idLugar;
        (Array.isArray(reto.opciones) ? reto.opciones : []).forEach(
          function (opcion) {
            if (opcion.id === idLugar) {
              etiqueta = opcion.etiqueta;
            }
          }
        );
        lista.appendChild(
          crear(
            "li",
            null,
            fuente.codigo +
              " — " +
              fuente.titulo +
              ": " +
              etiqueta
          )
        );
      });
      zona.appendChild(lista);
    }
  }

  function crearFormulario(datos, ultima, zona) {
    var reto = datos.reto;
    var tipo = reto.tipo_respuesta;
    var esMision4 = detalle.numero === 4 && tipo === "texto";
    var esPorCorregir = Boolean(
      ultima && ultima.estado === "por_corregir"
    );
    var versionAEnviar = ultima ? Number(ultima.version) + 1 : 1;
    var codigoBrigada = Cronicas.sesion.codigo() || "";
    var claveBorrador = Cronicas.logica.claveBorrador(
      codigoBrigada,
      reto.id,
      versionAEnviar
    );
    var contenidoPrevio =
      esPorCorregir && ultima && ultima.contenido
        ? ultima.contenido
        : null;
    var disponibles = [];

    var avisoError = crear("div", "aviso aviso-error oculto");
    avisoError.setAttribute("role", "alert");
    zona.appendChild(avisoError);

    function limpiarError() {
      avisoError.textContent = "";
      avisoError.classList.add("oculto");
    }

    function mostrarError(mensaje) {
      avisoError.textContent = mensaje;
      avisoError.classList.remove("oculto");
    }

    var formulario = document.createElement("form");
    formulario.className = "formulario-reto";
    formulario.noValidate = true;
    zona.appendChild(formulario);

    var obtenerDatos = null;

    if (tipo === "texto") {
      disponibles = Array.isArray(detalle.evidencias_disponibles)
        ? detalle.evidencias_disponibles
        : [];
      var borrador = esPorCorregir
        ? null
        : leerBorrador(claveBorrador);
      var textoInicial = "";
      var evidenciasIniciales = [];
      if (contenidoPrevio) {
        textoInicial =
          typeof contenidoPrevio.texto === "string"
            ? contenidoPrevio.texto
            : "";
        evidenciasIniciales = Array.isArray(
          contenidoPrevio.evidencias
        )
          ? contenidoPrevio.evidencias.slice()
          : [];
      } else if (borrador) {
        textoInicial =
          typeof borrador.texto === "string"
            ? borrador.texto
            : "";
        evidenciasIniciales = Array.isArray(borrador.evidencias)
          ? borrador.evidencias.slice()
          : [];
      }

      var idCampo = "respuesta-" + reto.id;
      var etiqueta = crear("label", null, "Tu respuesta");
      etiqueta.setAttribute("for", idCampo);
      var textarea = document.createElement("textarea");
      textarea.id = idCampo;
      textarea.maxLength = Cronicas.logica.TEXTO_MAX;
      textarea.value = textoInicial;

      var campo = crear("div", "campo");
      campo.appendChild(etiqueta);
      campo.appendChild(textarea);
      formulario.appendChild(campo);

      var contador = crear("p", "contador");
      formulario.appendChild(contador);

      function actualizarContadorTexto() {
        contador.textContent =
          textarea.value.length +
          " / " +
          Cronicas.logica.TEXTO_MAX;
      }
      actualizarContadorTexto();

      var casillas = [];
      var contadorEvidencias = null;
      var temporizadorBorrador = null;

      function obtenerEvidencias() {
        var seleccion = [];
        casillas.forEach(function (casilla) {
          if (casilla.checked) {
            seleccion.push(casilla.value);
          }
        });
        return seleccion;
      }

      function actualizarContadorEvidencias() {
        if (contadorEvidencias) {
          contadorEvidencias.textContent =
            "Elegidas: " + obtenerEvidencias().length;
        }
      }

      function programarBorrador() {
        if (temporizadorBorrador !== null) {
          window.clearTimeout(temporizadorBorrador);
        }
        temporizadorBorrador = window.setTimeout(function () {
          guardarBorrador(claveBorrador, {
            texto: textarea.value,
            evidencias: obtenerEvidencias()
          });
        }, 400);
      }

      textarea.addEventListener("input", function () {
        actualizarContadorTexto();
        programarBorrador();
      });

      if (esMision4) {
        if (disponibles.length === 0) {
          formulario.appendChild(
            crear(
              "p",
              "aviso",
              "Aún no hay evidencias disponibles. Espera a que el docente active otras misiones."
            )
          );
        } else {
          var fieldset = document.createElement("fieldset");
          fieldset.className = "evidencias";
          fieldset.appendChild(
            crear("legend", null, "Evidencias (elige de 2 a 4)")
          );
          disponibles.forEach(function (evidencia) {
            var opcion = document.createElement("label");
            var casilla = document.createElement("input");
            casilla.type = "checkbox";
            casilla.value = evidencia.codigo;
            casilla.checked =
              evidenciasIniciales.indexOf(evidencia.codigo) !== -1;
            casilla.addEventListener("change", function () {
              actualizarContadorEvidencias();
              programarBorrador();
            });
            opcion.appendChild(casilla);
            opcion.appendChild(
              crear(
                "span",
                null,
                evidencia.codigo + " — " + evidencia.titulo
              )
            );
            fieldset.appendChild(opcion);
            casillas.push(casilla);
          });
          formulario.appendChild(fieldset);
          contadorEvidencias = crear("p", "contador");
          formulario.appendChild(contadorEvidencias);
          actualizarContadorEvidencias();
        }
      }

      obtenerDatos = function () {
        var resultado = Cronicas.logica.validarTexto(
          textarea.value
        );
        if (!resultado.ok) {
          mostrarError(resultado.mensaje);
          textarea.focus();
          return null;
        }
        var datosTexto = { texto: resultado.valor };
        if (esMision4) {
          if (disponibles.length === 0) {
            mostrarError(
              "Aún no hay evidencias disponibles. Espera a que el docente active otras misiones."
            );
            return null;
          }
          var codigosDisponibles = disponibles.map(
            function (evidencia) {
              return evidencia.codigo;
            }
          );
          var resultadoEvidencias =
            Cronicas.logica.validarEvidencias(
              obtenerEvidencias(),
              codigosDisponibles
            );
          if (!resultadoEvidencias.ok) {
            mostrarError(resultadoEvidencias.mensaje);
            if (casillas.length > 0) {
              casillas[0].focus();
            }
            return null;
          }
          datosTexto.evidencias = resultadoEvidencias.valor;
        }
        return { tipo: "texto", datos: datosTexto };
      };
    } else if (tipo === "orden") {
      var orden = Array.isArray(reto.opciones)
        ? reto.opciones.slice()
        : [];
      if (contenidoPrevio && Array.isArray(contenidoPrevio.orden)) {
        orden = contenidoPrevio.orden.slice();
      }
      var listaOrden = crear("ol", "lista-orden");
      formulario.appendChild(listaOrden);

      function moverOrden(indice, delta) {
        var codigo = orden[indice];
        orden = Cronicas.logica.moverElemento(
          orden,
          indice,
          delta
        );
        renderizarOrden();
        var nuevoIndice = indice + delta;
        var elementoLista = listaOrden.children[nuevoIndice];
        if (!elementoLista) {
          return;
        }
        var botones = elementoLista.querySelectorAll("button");
        var botonSubir = botones[0];
        var botonBajar = botones[1];
        var objetivo =
          delta === -1
            ? botonSubir.disabled
              ? botonBajar
              : botonSubir
            : botonBajar.disabled
              ? botonSubir
              : botonBajar;
        if (objetivo) {
          objetivo.focus();
        }
        anunciar(
          codigo +
            " está ahora en la posición " +
            (nuevoIndice + 1)
        );
      }

      function renderizarOrden() {
        listaOrden.textContent = "";
        orden.forEach(function (codigo, indice) {
          var elemento = document.createElement("li");
          elemento.appendChild(
            crear(
              "span",
              "lista-orden__posicion",
              String(indice + 1)
            )
          );
          elemento.appendChild(
            crear("span", "lista-orden__codigo", codigo)
          );
          var fuente = fuentesPorCodigo[codigo];
          if (fuente) {
            elemento.appendChild(
              crear("span", "lista-orden__titulo", fuente.titulo)
            );
          }
          var botonSubir = crear("button", "boton", "Subir");
          botonSubir.type = "button";
          botonSubir.setAttribute(
            "aria-label",
            "Subir " + codigo
          );
          botonSubir.disabled = indice === 0;
          botonSubir.addEventListener("click", function () {
            moverOrden(indice, -1);
          });
          var botonBajar = crear("button", "boton", "Bajar");
          botonBajar.type = "button";
          botonBajar.setAttribute(
            "aria-label",
            "Bajar " + codigo
          );
          botonBajar.disabled = indice === orden.length - 1;
          botonBajar.addEventListener("click", function () {
            moverOrden(indice, 1);
          });
          elemento.appendChild(botonSubir);
          elemento.appendChild(botonBajar);
          listaOrden.appendChild(elemento);
        });
      }
      renderizarOrden();

      obtenerDatos = function () {
        return { tipo: "orden", datos: { orden: orden.slice() } };
      };
    } else if (tipo === "lugar") {
      var fuentesEvento = (detalle.fuentes || [])
        .filter(function (fuente) {
          return fuente.tipo === "evento";
        })
        .slice()
        .sort(function (a, b) {
          return a.codigo.localeCompare(b.codigo);
        });
      var codigosEvento = fuentesEvento.map(function (fuente) {
        return fuente.codigo;
      });
      var seleccionPrevia =
        contenidoPrevio && contenidoPrevio.lugares
          ? contenidoPrevio.lugares
          : {};
      var rejillaLugares = crear("div", "lugares-rejilla");
      var selects = [];

      fuentesEvento.forEach(function (fuente) {
        var bloque = crear("div", "lugar-campo");
        var idSelect =
          "lugar-" + reto.id + "-" + fuente.codigo;
        var etiquetaLugar = crear(
          "label",
          null,
          fuente.codigo + " — " + fuente.titulo
        );
        etiquetaLugar.setAttribute("for", idSelect);
        var select = document.createElement("select");
        select.id = idSelect;
        select.setAttribute("data-codigo", fuente.codigo);
        var opcionVacia = document.createElement("option");
        opcionVacia.value = "";
        opcionVacia.textContent = "Elige un lugar";
        select.appendChild(opcionVacia);
        (Array.isArray(reto.opciones) ? reto.opciones : []).forEach(
          function (opcion) {
            var elementoOpcion = document.createElement("option");
            elementoOpcion.value = opcion.id;
            elementoOpcion.textContent = opcion.etiqueta;
            select.appendChild(elementoOpcion);
          }
        );
        if (seleccionPrevia[fuente.codigo]) {
          select.value = seleccionPrevia[fuente.codigo];
        }
        bloque.appendChild(etiquetaLugar);
        bloque.appendChild(select);
        rejillaLugares.appendChild(bloque);
        selects.push(select);
      });
      formulario.appendChild(rejillaLugares);

      obtenerDatos = function () {
        var seleccion = {};
        selects.forEach(function (select) {
          seleccion[select.getAttribute("data-codigo")] =
            select.value;
        });
        var resultado = Cronicas.logica.validarLugares(
          codigosEvento,
          seleccion
        );
        if (!resultado.ok) {
          mostrarError(resultado.mensaje);
          for (var i = 0; i < selects.length; i += 1) {
            var codigo = selects[i].getAttribute("data-codigo");
            if (!seleccion[codigo]) {
              selects[i].focus();
              break;
            }
          }
          return null;
        }
        return { tipo: "lugar", datos: { lugares: seleccion } };
      };
    }

    function enfocarPrincipal() {
      var campo = formulario.querySelector(
        "textarea, select, button"
      );
      if (campo) {
        campo.focus();
      }
    }

    var botonEnviar = crear(
      "button",
      "boton",
      esPorCorregir ? "Enviar corrección" : "Enviar respuesta"
    );
    botonEnviar.type = "submit";
    botonEnviar.setAttribute("data-enviar", "1");
    if (esMision4 && disponibles.length === 0) {
      botonEnviar.setAttribute("data-sin-evidencias", "1");
      botonEnviar.disabled = true;
    }
    if (envioDeshabilitado) {
      botonEnviar.disabled = true;
    }
    formulario.appendChild(botonEnviar);

    function enviarRespuesta(
      validado,
      panel,
      botonSi,
      botonSeguir
    ) {
      limpiarError();
      botonSi.disabled = true;
      botonSeguir.disabled = true;
      botonSi.setAttribute("data-enviando", "1");
      botonSi.textContent = "Enviando…";
      Cronicas.api
        .llamar("/api/respuestas", {
          metodo: "POST",
          cuerpo: {
            reto_id: reto.id,
            contenido: Cronicas.logica.construirContenido(
              validado.tipo,
              validado.datos,
              esMision4
            )
          }
        })
        .then(function () {
          reproducirEfecto("efecto-enviar");
          borrarBorrador(claveBorrador);
          anunciar("Respuesta enviada");
          quitar(panel);
          return refrescar();
        })
        .then(function () {
          datos.zonaEstado.focus();
        })
        .catch(function (error) {
          botonSi.removeAttribute("data-enviando");
          botonSi.textContent = "Sí, enviar";
          botonSi.disabled = envioDeshabilitado;
          botonSeguir.disabled = false;
          mostrarError(
            error && error.mensaje
              ? error.mensaje
              : "No se pudo enviar la respuesta. Inténtalo de nuevo."
          );
          if (
            error &&
            (error.status === 403 || error.status === 409)
          ) {
            refrescar();
          }
        });
    }

    function mostrarConfirmacion(validado) {
      quitar(zona.querySelector(".confirmacion"));
      var panel = crear("div", "confirmacion");
      panel.appendChild(
        crear("p", null, "¿Enviar esta respuesta?")
      );
      if (tipo === "texto") {
        panel.appendChild(
          crear(
            "p",
            null,
            "El docente la revisará y podrá pedirte correcciones."
          )
        );
      } else {
        panel.appendChild(
          crear(
            "p",
            null,
            "En este reto solo tienes un intento, salvo que el docente lo reabra."
          )
        );
      }
      var acciones = crear("div", "confirmacion__acciones");
      var botonSi = crear("button", "boton", "Sí, enviar");
      botonSi.type = "button";
      botonSi.setAttribute("data-enviar", "1");
      if (envioDeshabilitado) {
        botonSi.disabled = true;
      }
      var botonSeguir = crear(
        "button",
        "boton-secundario",
        "Seguir editando"
      );
      botonSeguir.type = "button";
      botonSeguir.addEventListener("click", function () {
        quitar(panel);
        enfocarPrincipal();
      });
      botonSi.addEventListener("click", function () {
        enviarRespuesta(validado, panel, botonSi, botonSeguir);
      });
      acciones.appendChild(botonSi);
      acciones.appendChild(botonSeguir);
      panel.appendChild(acciones);
      zona.appendChild(panel);
      botonSi.focus();
    }

    formulario.addEventListener("submit", function (evento) {
      evento.preventDefault();
      if (envioDeshabilitado) {
        return;
      }
      limpiarError();
      var validado = obtenerDatos ? obtenerDatos() : null;
      if (!validado) {
        return;
      }
      mostrarConfirmacion(validado);
    });
  }

  function pintarZonaRespuesta(datos, ultima) {
    var reto = datos.reto;
    var firma = Cronicas.logica.firmaZona(ultima);
    if (firmasZona[reto.id] === firma) {
      return;
    }
    firmasZona[reto.id] = firma;
    var modo = Cronicas.logica.modoReto(ultima);
    var zona = datos.zonaRespuesta;
    zona.textContent = "";
    if (modo === "editable") {
      crearFormulario(datos, ultima, zona);
    } else {
      crearSoloLectura(datos, ultima, zona);
    }
  }

  function pintarRetos() {
    Object.keys(retosPorId).forEach(function (clave) {
      var datos = retosPorId[clave];
      var ultima = Cronicas.logica.ultimaVersion(
        respuestas,
        datos.reto.id
      );
      pintarEstadoReto(datos, ultima);
      pintarZonaRespuesta(datos, ultima);
    });
  }

  function actualizar() {
    if (candado) {
      refrescoPendiente = true;
      return Promise.resolve();
    }
    candado = true;
    return Promise.all([
      Cronicas.api.llamar("/api/misiones"),
      Cronicas.api.llamar(
        "/api/respuestas?mision=" + idMision
      )
    ])
      .then(function (resultados) {
        var lista = resultados[0] || {};
        var datosRespuestas = resultados[1] || {};
        if (lista.juego_cerrado) {
          window.location.href = "final.html";
          return;
        }
        ocultarAviso();
        pintarResumen(lista);
        respuestas = Array.isArray(datosRespuestas.respuestas)
          ? datosRespuestas.respuestas
          : [];
        pintarRetos();
        if (
          Cronicas.efectos &&
          typeof Cronicas.efectos.revisarSellos === "function"
        ) {
          Cronicas.efectos.revisarSellos(
            Array.isArray(lista.misiones) ? lista.misiones : []
          );
        }
      })
      .catch(function () {
        mostrarReconectando();
      })
      .then(function () {
        candado = false;
        if (refrescoPendiente) {
          refrescoPendiente = false;
          return actualizar();
        }
        return undefined;
      });
  }

  function refrescar() {
    return actualizar();
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.sesion ||
      !Cronicas.api ||
      !Cronicas.logica
    ) {
      return;
    }
    if (!Cronicas.sesion.requerir()) {
      return;
    }

    elementos.avisos = document.getElementById("avisos");
    elementos.anuncios = document.getElementById("anuncios");
    elementos.titulo = document.getElementById("titulo-mision");
    elementos.capacidad = document.getElementById(
      "capacidad-mision"
    );
    elementos.sombra = document.getElementById("mensaje-sombra");
    elementos.fuentes = document.getElementById("fuentes");
    elementos.retos = document.getElementById("retos");
    elementos.estadoCarga = document.getElementById(
      "estado-carga"
    );
    elementos.contenido = document.getElementById(
      "contenido-mision"
    );
    elementos.resumen = document.getElementById(
      "resumen-mision"
    );
    elementos.resumenEstado = document.getElementById(
      "resumen-estado"
    );
    elementos.resumenPuntos = document.getElementById(
      "resumen-puntos"
    );
    elementos.resumenBarra = document.getElementById(
      "resumen-barra"
    );
    elementos.resumenPorcentaje = document.getElementById(
      "resumen-porcentaje"
    );
    elementos.franja = document.getElementById(
      "franja-documentos"
    );
    elementos.botonSalir = document.getElementById(
      "boton-salir"
    );

    if (
      !elementos.avisos ||
      !elementos.titulo ||
      !elementos.estadoCarga ||
      !elementos.retos ||
      !elementos.fuentes
    ) {
      return;
    }

    var parametros = new URLSearchParams(
      window.location.search
    );
    var idTexto = parametros.get("id");
    if (!/^[1-9]\d*$/.test(idTexto || "")) {
      window.location.href = "misiones.html";
      return;
    }
    idMision = parseInt(idTexto, 10);

    if (elementos.botonSalir) {
      elementos.botonSalir.addEventListener("click", function () {
        Cronicas.sesion.cerrar();
        window.location.href = "index.html";
      });
    }

    iniciarCarga();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
