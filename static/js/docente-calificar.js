(function () {
  "use strict";

  var idRespuesta = null;
  var primeraVez = true;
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

  function ocultarAviso() {
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function mostrarAvisoConReintento(mensaje) {
    elementos.avisos.textContent = "";
    elementos.avisos.appendChild(
      document.createTextNode(mensaje + " ")
    );
    var boton = crear("button", "boton", "Reintentar");
    boton.type = "button";
    boton.addEventListener("click", function () {
      ocultarAviso();
      cargarDetalle();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
  }

  function mostrarErrorCarga(mensaje) {
    elementos.contenido.textContent = "";
    elementos.contenido.appendChild(crear("p", null, mensaje));
    var enlace = crear("a", null, "Volver a la bandeja");
    enlace.href = "pendientes.html";
    elementos.contenido.appendChild(enlace);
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

  function crearFuente(fuente) {
    var articulo = crear("section", "documento fuente");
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

    if (fuente.contenido) {
      articulo.appendChild(
        crear("p", "fuente__contenido", fuente.contenido)
      );
    }
    if (fuente.referencia) {
      articulo.appendChild(
        crear(
          "p",
          null,
          "Referencia: " + fuente.referencia
        )
      );
    }
    if (fuente.licencia) {
      articulo.appendChild(
        crear("p", null, "Licencia: " + fuente.licencia)
      );
    }
    if (fuente.es_ficticia === true) {
      articulo.appendChild(
        crear(
          "span",
          "insignia insignia--cerrada",
          "Dato de prueba"
        )
      );
    }

    return articulo;
  }

  function crearRespuesta(detalle) {
    var fragmento = document.createDocumentFragment();
    var contenido =
      detalle.contenido && typeof detalle.contenido === "object"
        ? detalle.contenido
        : {};
    var tipo = detalle.reto.tipo_respuesta;

    if (tipo === "texto") {
      fragmento.appendChild(
        crear(
          "p",
          null,
          typeof contenido.texto === "string"
            ? contenido.texto
            : ""
        )
      );
      var evidencias = Array.isArray(detalle.evidencias_detalle)
        ? detalle.evidencias_detalle
        : [];
      if (evidencias.length > 0) {
        var listaEvidencias = crear("ul", "lista-enviada");
        evidencias.forEach(function (evidencia) {
          listaEvidencias.appendChild(
            crear(
              "li",
              null,
              evidencia.codigo + " — " + evidencia.titulo
            )
          );
        });
        fragmento.appendChild(listaEvidencias);
      }
      return fragmento;
    }

    if (tipo === "orden") {
      var orden = Array.isArray(contenido.orden)
        ? contenido.orden
        : [];
      var listaOrden = document.createElement("ol");
      listaOrden.className = "lista-orden-enviada";
      orden.forEach(function (codigo, indice) {
        listaOrden.appendChild(
          crear("li", null, indice + 1 + ". " + codigo)
        );
      });
      fragmento.appendChild(listaOrden);
      return fragmento;
    }

    if (tipo === "lugar") {
      var lugares =
        contenido.lugares && typeof contenido.lugares === "object"
          ? contenido.lugares
          : {};
      var opciones = Array.isArray(detalle.reto.opciones)
        ? detalle.reto.opciones
        : [];
      var etiquetas = {};
      opciones.forEach(function (opcion) {
        if (opcion && opcion.id !== undefined) {
          etiquetas[opcion.id] = opcion.etiqueta;
        }
      });
      var lista = crear("ul", "lista-enviada");
      Object.keys(lugares)
        .sort()
        .forEach(function (codigo) {
          var idLugar = lugares[codigo];
          var etiqueta =
            etiquetas[idLugar] !== undefined
              ? etiquetas[idLugar]
              : idLugar;
          lista.appendChild(
            crear(
              "li",
              null,
              codigo + " — " + etiqueta
            )
          );
        });
      fragmento.appendChild(lista);
      return fragmento;
    }

    return fragmento;
  }

  async function mostrarExito(estado) {
    var mensaje =
      estado === "calificada"
        ? "Calificación guardada. La brigada la verá en unos 5 segundos."
        : "Corrección solicitada. La brigada la verá en unos 5 segundos.";
    Cronicas.docente.anunciar(mensaje);

    elementos.avisos.textContent = "";
    elementos.avisos.appendChild(crear("p", null, mensaje));
    var acciones = crear("div", "acciones-exito");

    try {
      var datos = await Cronicas.docente.llamar(
        "/api/docente/pendientes"
      );
      var siguiente =
        Cronicas.calificacionLogica.siguientePendiente(
          datos.pendientes,
          idRespuesta
        );
      if (siguiente) {
        var enlaceSiguiente = crear(
          "a",
          "boton",
          "Siguiente pendiente"
        );
        enlaceSiguiente.href =
          "calificar.html?id=" +
          encodeURIComponent(siguiente.respuesta_id);
        acciones.appendChild(enlaceSiguiente);
      } else {
        acciones.appendChild(
          crear(
            "p",
            null,
            "No hay más respuestas por calificar."
          )
        );
      }
    } catch (error) {
      /* Si falla la consulta, solo se ofrece volver a la bandeja. */
    }

    var volver = crear(
      "a",
      "boton-secundario",
      "Volver a la bandeja"
    );
    volver.href = "pendientes.html";
    acciones.appendChild(volver);
    elementos.avisos.appendChild(acciones);
    elementos.avisos.classList.remove("oculto");
    elementos.avisos.focus();
  }

  function pintar(detalle) {
    elementos.contenido.textContent = "";
    var logic = Cronicas.calificacionLogica;
    var reto = detalle.reto;
    var mision = detalle.mision;
    var brigada = detalle.brigada;

    var cabecera = crear(
      "section",
      "documento calificar-cabecera"
    );
    cabecera.appendChild(
      crear("p", null, "Brigada: " + brigada.nombre)
    );
    cabecera.appendChild(
      crear(
        "p",
        null,
        "Misión " + mision.numero + ": " + mision.titulo
      )
    );
    cabecera.appendChild(
      crear("p", null, "Reto " + reto.orden)
    );
    var zonaEstado = crear("div", "zona-estado");
    zonaEstado.appendChild(
      crear(
        "span",
        "insignia " + logic.claseEstadoRespuesta(detalle.estado),
        logic.etiquetaEstadoRespuesta(detalle.estado)
      )
    );
    zonaEstado.appendChild(
      crear(
        "span",
        "version-detalle",
        "Versión " + detalle.version
      )
    );
    zonaEstado.appendChild(
      crear(
        "p",
        null,
        "Enviada: " + logic.formatearFechaHora(detalle.creada_en)
      )
    );
    cabecera.appendChild(zonaEstado);
    cabecera.appendChild(
      crear("p", "calificar-enunciado", reto.enunciado)
    );
    elementos.contenido.appendChild(cabecera);

    if (!detalle.es_ultima_version) {
      var avisoVersion = crear("div", "aviso");
      avisoVersion.setAttribute("role", "status");
      avisoVersion.appendChild(
        document.createTextNode(
          "Esta versión ya fue reemplazada por una más reciente. Puedes verla, pero no calificarla. "
        )
      );
      var enlaceVolver = crear(
        "a",
        null,
        "Volver a la bandeja"
      );
      enlaceVolver.href = "pendientes.html";
      avisoVersion.appendChild(enlaceVolver);
      elementos.contenido.appendChild(avisoVersion);
    }

    if (detalle.fuente) {
      elementos.contenido.appendChild(
        crearFuente(detalle.fuente)
      );
    }

    var seccionRespuesta = crear(
      "section",
      "contenido-enviado"
    );
    seccionRespuesta.appendChild(
      crear("h2", null, "Respuesta de la brigada")
    );
    seccionRespuesta.appendChild(crearRespuesta(detalle));
    elementos.contenido.appendChild(seccionRespuesta);

    var seccionHistorial = crear("section", "seccion-historial");
    seccionHistorial.appendChild(
      crear(
        "h2",
        null,
        "Versiones anteriores y posteriores"
      )
    );
    var historial = Array.isArray(detalle.historial)
      ? detalle.historial
      : [];
    if (historial.length === 0) {
      seccionHistorial.appendChild(
        crear("p", null, "Esta es la única versión enviada.")
      );
    } else {
      var listaHistorial = crear("ul", "lista-historial");
      historial.forEach(function (version) {
        var item = document.createElement("li");
        var enlaceVersion = crear(
          "a",
          null,
          "Versión " +
            version.version +
            " · " +
            logic.etiquetaEstadoRespuesta(version.estado) +
            " · " +
            version.puntos +
            " puntos · " +
            logic.formatearFechaHora(version.creada_en)
        );
        enlaceVersion.href =
          "calificar.html?id=" + encodeURIComponent(version.id);
        item.appendChild(enlaceVersion);
        listaHistorial.appendChild(item);
      });
      seccionHistorial.appendChild(listaHistorial);
    }
    elementos.contenido.appendChild(seccionHistorial);

    if (!detalle.es_ultima_version) {
      if (primeraVez) {
        primeraVez = false;
        elementos.contenido.focus();
      }
      return;
    }

    var seccionCalificacion = crear(
      "section",
      "seccion-calificacion"
    );
    seccionCalificacion.appendChild(
      crear("h2", null, "Calificación")
    );
    var formulario = document.createElement("form");
    formulario.noValidate = true;
    formulario.addEventListener("submit", function (evento) {
      evento.preventDefault();
    });
    seccionCalificacion.appendChild(formulario);

    var errorFormulario = crear(
      "div",
      "aviso aviso-error oculto"
    );
    errorFormulario.setAttribute("role", "alert");
    formulario.appendChild(errorFormulario);

    var docentes = logic.criteriosDocente(detalle.criterios);
    var autos = logic.criteriosAuto(detalle.criterios);
    var campos = {};
    var maximo = logic.maximoDocente(detalle.criterios);
    var sumaPrevia = null;

    function limpiarErrorFormulario() {
      errorFormulario.textContent = "";
      errorFormulario.classList.add("oculto");
    }

    function mostrarErrorFormulario(mensaje) {
      errorFormulario.textContent = mensaje;
      errorFormulario.classList.remove("oculto");
    }

    function deshabilitarBotones(deshabilitado) {
      var botones = formulario.querySelectorAll("button");
      for (var i = 0; i < botones.length; i += 1) {
        botones[i].disabled = deshabilitado;
      }
    }

    function actualizarSuma() {
      if (!sumaPrevia) {
        return;
      }
      var items = docentes.map(function (criterio) {
        var campo = campos[criterio.id];
        var texto = campo.puntos.value.trim();
        return {
          puntos: /^\d+$/.test(texto) ? Number(texto) : 0
        };
      });
      sumaPrevia.textContent = logic.textoSuma(
        logic.sumarPuntos(items),
        maximo
      );
    }

    function enfocarCriterio(criterioId, mensaje) {
      var campo = campos[criterioId];
      if (!campo) {
        return;
      }
      var texto = String(mensaje).toLowerCase();
      if (
        texto.indexOf("retroalimentación") !== -1 ||
        texto.indexOf("corrección") !== -1
      ) {
        campo.retro.focus();
      } else {
        campo.puntos.focus();
      }
    }

    function confirmarAccion(
      estadoAccion,
      items,
      botonOrigen
    ) {
      quitar(formulario.querySelector(".confirmacion"));
      var panel = crear("div", "confirmacion");
      panel.appendChild(
        crear(
          "p",
          null,
          logic.textoConfirmacion(estadoAccion)
        )
      );
      var acciones = crear(
        "div",
        "confirmacion__acciones"
      );
      var si = crear("button", "boton", "Sí, confirmar");
      si.type = "button";
      var cancelar = crear(
        "button",
        "boton-secundario",
        "Cancelar"
      );
      cancelar.type = "button";

      cancelar.addEventListener("click", function () {
        quitar(panel);
        if (botonOrigen) {
          botonOrigen.focus();
        }
      });
      si.addEventListener("click", function () {
        enviarCalificacion(
          estadoAccion,
          items,
          si,
          cancelar,
          panel,
          botonOrigen
        );
      });

      acciones.appendChild(si);
      acciones.appendChild(cancelar);
      panel.appendChild(acciones);
      formulario.appendChild(panel);
      si.focus();
    }

    function enviarCalificacion(
      estadoAccion,
      items,
      botonSi,
      botonSeguir,
      panel,
      botonOrigen
    ) {
      limpiarErrorFormulario();
      deshabilitarBotones(true);
      botonSi.textContent = "Guardando…";
      Cronicas.docente
        .llamar(
          "/api/docente/respuestas/" +
            encodeURIComponent(idRespuesta) +
            "/calificacion",
          {
            metodo: "PUT",
            cuerpo: logic.construirCalificacion(
              estadoAccion,
              items
            )
          }
        )
        .then(function (respuesta) {
          pintar(respuesta);
          mostrarExito(estadoAccion);
        })
        .catch(function (error) {
          if (error && error.status === 401) {
            return;
          }
          if (error && error.status === 409) {
            if (botonSi) {
              botonSi.textContent = "Sí, confirmar";
            }
            mostrarErrorFormulario(error.mensaje + " ");
            var enlace = crear(
              "a",
              "boton",
              "Volver a la bandeja"
            );
            enlace.href = "pendientes.html";
            errorFormulario.appendChild(enlace);
            errorFormulario.classList.remove("oculto");
            deshabilitarBotones(true);
            return;
          }
          mostrarErrorFormulario(
            error && error.mensaje
              ? error.mensaje
              : "No se pudo guardar la calificación. Inténtalo de nuevo."
          );
          deshabilitarBotones(false);
          if (botonSi) {
            botonSi.textContent = "Sí, confirmar";
          }
        });
    }

    function accion(estadoAccion, botonOrigen) {
      limpiarErrorFormulario();
      var entradas = {};
      Object.keys(campos).forEach(function (id) {
        entradas[id] = {
          puntos: campos[id].puntos.value,
          retroalimentacion: campos[id].retro.value
        };
      });
      var validacion = logic.validarCalificacion(
        estadoAccion,
        detalle.criterios,
        entradas
      );
      if (!validacion.ok) {
        mostrarErrorFormulario(validacion.mensaje);
        enfocarCriterio(
          validacion.criterio_id,
          validacion.mensaje
        );
        return;
      }
      confirmarAccion(
        estadoAccion,
        validacion.items,
        botonOrigen
      );
    }

    docentes.forEach(function (criterio, indice) {
      var idPuntos = "puntos-" + indice;
      var idRetro = "retro-" + indice;
      var caja = crear("div", "criterio-calificar");

      var etiquetaPuntos = crear(
        "label",
        null,
        criterio.descripcion +
          " (máximo " +
          criterio.puntos_max +
          ")"
      );
      etiquetaPuntos.setAttribute("for", idPuntos);
      var input = document.createElement("input");
      input.id = idPuntos;
      input.type = "number";
      input.className = "campo-puntos";
      input.min = "0";
      input.max = String(criterio.puntos_max);
      input.step = "1";
      input.setAttribute("inputmode", "numeric");
      input.value =
        criterio.puntos !== null &&
        criterio.puntos !== undefined
          ? String(criterio.puntos)
          : "";
      caja.appendChild(etiquetaPuntos);
      caja.appendChild(input);

      var etiquetaRetro = crear(
        "label",
        null,
        "Retroalimentación para «" +
          criterio.descripcion +
          "» (opcional)"
      );
      etiquetaRetro.setAttribute("for", idRetro);
      var textarea = document.createElement("textarea");
      textarea.id = idRetro;
      textarea.maxLength = logic.RETRO_MAX;
      textarea.value =
        criterio.retroalimentacion !== null &&
        criterio.retroalimentacion !== undefined
          ? criterio.retroalimentacion
          : "";
      caja.appendChild(etiquetaRetro);
      caja.appendChild(textarea);

      formulario.appendChild(caja);
      campos[criterio.id] = {
        puntos: input,
        retro: textarea,
        criterio: criterio
      };
      input.addEventListener("input", actualizarSuma);
    });

    autos.forEach(function (criterio) {
      var cajaAuto = crear("div", "criterio-auto");
      cajaAuto.appendChild(
        crear(
          "p",
          "criterio-auto__descripcion",
          criterio.descripcion
        )
      );
      var puntos =
        criterio.puntos !== null &&
        criterio.puntos !== undefined
          ? criterio.puntos
          : 0;
      cajaAuto.appendChild(
        crear(
          "p",
          null,
          puntos + " de " + criterio.puntos_max
        )
      );
      if (criterio.retroalimentacion) {
        cajaAuto.appendChild(
          crear("p", null, criterio.retroalimentacion)
        );
      }
      formulario.appendChild(cajaAuto);
    });

    if (docentes.length === 0) {
      formulario.appendChild(
        crear("p", null, logic.textoReabrir())
      );
      var accionesReabrir = crear(
        "div",
        "acciones-calificar"
      );
      var reabrir = crear(
        "button",
        "boton-docente-secundario",
        "Reabrir para corrección"
      );
      reabrir.type = "button";
      reabrir.addEventListener("click", function () {
        confirmarAccion("por_corregir", [], reabrir);
      });
      accionesReabrir.appendChild(reabrir);
      formulario.appendChild(accionesReabrir);
    } else {
      sumaPrevia = crear("p", "suma-previa");
      sumaPrevia.setAttribute("aria-live", "polite");
      formulario.appendChild(sumaPrevia);
      actualizarSuma();

      var accionesCalificar = crear(
        "div",
        "acciones-calificar"
      );
      var guardar = crear(
        "button",
        "boton",
        "Guardar calificación"
      );
      guardar.type = "button";
      var corregir = crear(
        "button",
        "boton-docente-secundario",
        "Pedir corrección"
      );
      corregir.type = "button";
      guardar.addEventListener("click", function () {
        accion("calificada", guardar);
      });
      corregir.addEventListener("click", function () {
        accion("por_corregir", corregir);
      });
      accionesCalificar.appendChild(guardar);
      accionesCalificar.appendChild(corregir);
      formulario.appendChild(accionesCalificar);
    }

    elementos.contenido.appendChild(seccionCalificacion);
    if (primeraVez) {
      primeraVez = false;
      elementos.contenido.focus();
    }
  }

  function cargarDetalle() {
    ocultarAviso();
    return Cronicas.docente
      .llamar(
        "/api/docente/respuestas/" +
          encodeURIComponent(idRespuesta)
      )
      .then(function (detalle) {
        pintar(detalle);
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return;
        }
        if (error && error.status === 404) {
          mostrarErrorCarga("La respuesta no existe.");
          return;
        }
        mostrarAvisoConReintento(
          error && error.mensaje
            ? error.mensaje
            : "No se pudo cargar la respuesta."
        );
      });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.calificacionLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    elementos.avisos = document.getElementById("avisos");
    elementos.contenido = document.getElementById("contenido");

    if (!elementos.avisos || !elementos.contenido) {
      return;
    }

    elementos.avisos.setAttribute("tabindex", "-1");
    Cronicas.docente.pintarNavegacion("pendientes.html");

    var parametros = new URLSearchParams(
      window.location.search
    );
    var id = parametros.get("id");
    if (!Cronicas.calificacionLogica.esUuid(id || "")) {
      window.location.href = "pendientes.html";
      return;
    }
    idRespuesta = id;
    cargarDetalle();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
