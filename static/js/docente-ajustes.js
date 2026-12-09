(function () {
  "use strict";

  var L = null;
  var ajustes = [];
  var brigadas = [];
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

  function ocultarAviso() {
    elementos.avisos.textContent = "";
    elementos.avisos.classList.add("oculto");
  }

  function mostrarExito(mensaje) {
    elementos.avisos.textContent = mensaje;
    elementos.avisos.classList.remove("oculto");
    elementos.avisos.focus();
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
      cargarTodo();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
    boton.focus();
  }

  function limpiarErrorFormulario() {
    elementos.avisoFormulario.textContent = "";
    elementos.avisoFormulario.classList.add("oculto");
  }

  function mostrarErrorFormulario(mensaje) {
    elementos.avisoFormulario.textContent = mensaje;
    elementos.avisoFormulario.classList.remove("oculto");
  }

  function enfocarCampo(campo) {
    if (campo === "brigada") {
      elementos.brigada.focus();
    } else if (campo === "tipo") {
      elementos.tipo.focus();
    } else if (campo === "puntos") {
      elementos.puntos.focus();
    } else if (campo === "motivo") {
      elementos.motivo.focus();
    }
  }

  function actualizarContador() {
    elementos.contador.textContent =
      elementos.motivo.value.length +
      " / " +
      L.MOTIVO_MAX;
  }

  function llenarSelect(elemento, textoVacio, lista) {
    var valorAnterior = elemento.value;
    elemento.textContent = "";

    var vacia = document.createElement("option");
    vacia.value = "";
    vacia.textContent = textoVacio;
    elemento.appendChild(vacia);

    lista.forEach(function (brigada) {
      var opcion = document.createElement("option");
      opcion.value = brigada.id;
      opcion.textContent = brigada.nombre;
      elemento.appendChild(opcion);
    });

    if (valorAnterior) {
      elemento.value = valorAnterior;
      if (elemento.value !== valorAnterior) {
        elemento.value = "";
      }
    }
  }

  function actualizarCupos() {
    var brigadaId = elementos.brigada.value;
    if (!brigadaId) {
      elementos.cuposBonos.textContent = "";
      return;
    }
    var filtrados = L.filtrarAjustes(ajustes, brigadaId);
    elementos.cuposBonos.textContent = L.textoCupos(
      L.cuposBonos(filtrados)
    );
  }

  function nombreBrigada(brigadaId) {
    for (var i = 0; i < brigadas.length; i += 1) {
      if (brigadas[i].id === brigadaId) {
        return brigadas[i].nombre;
      }
    }
    return "";
  }

  function errorDeTarjeta(tarjeta) {
    var error = tarjeta.querySelector(".aviso-error");
    if (!error) {
      error = crear("div", "aviso aviso-error oculto");
      error.setAttribute("role", "alert");
      tarjeta.appendChild(error);
    }
    return error;
  }

  function alEliminar(tarjeta, ajuste, boton) {
    if (tarjeta.querySelector(".confirmacion")) {
      return;
    }

    var caja = crear("div", "confirmacion");
    caja.appendChild(
      crear(
        "p",
        null,
        "¿Eliminar este ajuste? El puntaje de la brigada se recalcula y, si era un bono, se libera su tope."
      )
    );

    var acciones = crear("div", "confirmacion__acciones");
    var si = crear("button", "boton", "Sí, eliminar");
    si.type = "button";
    var no = crear(
      "button",
      "boton-secundario",
      "Cancelar"
    );
    no.type = "button";
    acciones.appendChild(si);
    acciones.appendChild(no);
    caja.appendChild(acciones);
    tarjeta.appendChild(caja);
    si.focus();

    no.addEventListener("click", function () {
      if (caja.parentNode === tarjeta) {
        tarjeta.removeChild(caja);
      }
      boton.focus();
    });

    si.addEventListener("click", function () {
      si.disabled = true;
      no.disabled = true;
      si.textContent = "Eliminando…";
      Cronicas.docente.llamar(
        "/api/docente/ajustes/" + encodeURIComponent(ajuste.id),
        { metodo: "DELETE" }
      )
        .then(function () {
          Cronicas.docente.anunciar("Ajuste eliminado");
          return cargarAjustes().then(function () {
            mostrarExito("Ajuste eliminado.");
          });
        })
        .catch(function (error) {
          si.disabled = false;
          no.disabled = false;
          si.textContent = "Sí, eliminar";
          var errorCaja = errorDeTarjeta(tarjeta);
          errorCaja.textContent =
            error && error.mensaje
              ? error.mensaje
              : "No se pudo eliminar el ajuste.";
          errorCaja.classList.remove("oculto");
        });
    });
  }

  function crearTarjeta(ajuste) {
    var tarjeta = crear("article", "documento tarjeta-ajuste");

    var cabecera = crear("div", "tarjeta-ajuste__cabecera");
    cabecera.appendChild(crear("h3", null, ajuste.brigada));
    cabecera.appendChild(
      crear(
        "span",
        "insignia ajuste " + L.claseAjuste(ajuste.puntos),
        L.formatoPuntos(ajuste.puntos) + " puntos"
      )
    );
    tarjeta.appendChild(cabecera);

    tarjeta.appendChild(
      crear(
        "p",
        "tarjeta-ajuste__tipo",
        "Tipo: " + L.etiquetaTipo(ajuste.tipo)
      )
    );
    tarjeta.appendChild(
      crear(
        "p",
        "tarjeta-ajuste__motivo",
        ajuste.motivo
      )
    );
    tarjeta.appendChild(
      crear(
        "p",
        "tarjeta-ajuste__fecha",
        Cronicas.calificacionLogica.formatearFechaHora(
          ajuste.creado_en
        )
      )
    );

    var eliminar = crear(
      "button",
      "boton-docente-secundario",
      "Eliminar"
    );
    eliminar.type = "button";
    eliminar.setAttribute(
      "aria-label",
      "Eliminar ajuste de " +
        ajuste.brigada +
        ": " +
        Cronicas.calificacionLogica.resumir(ajuste.motivo, 40)
    );
    eliminar.addEventListener("click", function () {
      alEliminar(tarjeta, ajuste, eliminar);
    });
    tarjeta.appendChild(eliminar);

    return tarjeta;
  }

  function renderizarLista() {
    elementos.lista.textContent = "";
    var visibles = L.filtrarAjustes(
      ajustes,
      elementos.filtro.value
    );

    if (visibles.length === 0) {
      elementos.estado.textContent =
        "Aún no hay ajustes registrados.";
      elementos.estado.classList.remove("oculto");
      return;
    }

    elementos.estado.classList.add("oculto");
    visibles.forEach(function (ajuste) {
      elementos.lista.appendChild(crearTarjeta(ajuste));
    });
  }

  function cargarBrigadas() {
    return Cronicas.docente.llamar("/api/docente/brigadas")
      .then(function (datos) {
        brigadas = Array.isArray(datos) ? datos : [];
        llenarSelect(
          elementos.brigada,
          "Elige una brigada",
          brigadas
        );
        llenarSelect(
          elementos.filtro,
          "Todas las brigadas",
          brigadas
        );
        actualizarCupos();
        return true;
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return false;
        }
        mostrarAvisoConReintento(
          error && error.mensaje
            ? error.mensaje
            : "No se pudo cargar la lista de brigadas."
        );
        return false;
      });
  }

  function cargarAjustes() {
    return Cronicas.docente.llamar("/api/docente/ajustes")
      .then(function (datos) {
        ajustes = Array.isArray(datos) ? datos : [];
        ocultarAviso();
        renderizarLista();
        actualizarCupos();
        return true;
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return false;
        }
        elementos.estado.textContent =
          "No se pudieron cargar los ajustes.";
        elementos.estado.classList.remove("oculto");
        mostrarAvisoConReintento(
          error && error.mensaje
            ? error.mensaje
            : "No se pudieron cargar los ajustes."
        );
        return false;
      });
  }

  function cargarTodo() {
    cargarBrigadas().then(function (ok) {
      if (ok) {
        cargarAjustes();
      }
    });
  }

  function alCambiarTipo() {
    var fijos = L.puntosFijos(elementos.tipo.value);
    if (fijos !== null) {
      elementos.puntos.value = String(fijos);
      elementos.puntos.readOnly = true;
    } else {
      if (elementos.puntos.readOnly) {
        elementos.puntos.value = "";
      }
      elementos.puntos.readOnly = false;
    }
    elementos.ayuda.textContent = L.textoAyudaTipo(
      elementos.tipo.value
    );
    limpiarErrorFormulario();
  }

  function manejarEnvio(evento) {
    evento.preventDefault();
    limpiarErrorFormulario();

    var validacion = L.validarAjuste(
      elementos.brigada.value,
      elementos.tipo.value,
      elementos.puntos.value,
      elementos.motivo.value
    );
    if (!validacion.ok) {
      mostrarErrorFormulario(validacion.mensaje);
      enfocarCampo(validacion.campo);
      return;
    }

    var boton = elementos.botonRegistrar;
    boton.disabled = true;
    boton.textContent = "Registrando…";

    var brigadaId = validacion.valor.brigada_id;
    var puntos = validacion.valor.puntos;

    Cronicas.docente.llamar("/api/docente/ajustes", {
      metodo: "POST",
      cuerpo: L.construirAjuste(validacion.valor)
    })
      .then(function (datos) {
        elementos.motivo.value = "";
        actualizarContador();
        var nombre =
          datos && datos.brigada
            ? datos.brigada
            : nombreBrigada(brigadaId);
        return cargarAjustes().then(function () {
          mostrarExito(
            "Ajuste registrado: " +
              L.formatoPuntos(puntos) +
              " a " +
              nombre +
              "."
          );
          Cronicas.docente.anunciar("Ajuste registrado");
        });
      })
      .catch(function (error) {
        mostrarErrorFormulario(
          error && error.mensaje
            ? error.mensaje
            : "No se pudo registrar el ajuste."
        );
      })
      .then(function () {
        boton.disabled = false;
        boton.textContent = "Registrar ajuste";
      });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.gestionLogica ||
      !Cronicas.calificacionLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    L = Cronicas.gestionLogica;

    elementos.avisos = document.getElementById("avisos");
    elementos.formulario = document.getElementById(
      "formulario-ajuste"
    );
    elementos.brigada = document.getElementById(
      "ajuste-brigada"
    );
    elementos.tipo = document.getElementById("ajuste-tipo");
    elementos.puntos = document.getElementById("ajuste-puntos");
    elementos.motivo = document.getElementById("ajuste-motivo");
    elementos.contador = document.getElementById(
      "contador-motivo"
    );
    elementos.ayuda = document.getElementById("ayuda-tipo");
    elementos.cuposBonos = document.getElementById(
      "cupos-bonos"
    );
    elementos.filtro = document.getElementById(
      "filtro-ajustes"
    );
    elementos.botonRegistrar = document.getElementById(
      "boton-registrar"
    );
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );
    elementos.estado = document.getElementById(
      "estado-ajustes"
    );
    elementos.lista = document.getElementById("lista-ajustes");
    elementos.tope = document.getElementById("tope-total");
    elementos.avisoFormulario = document.getElementById(
      "aviso-ajuste"
    );

    if (
      !elementos.avisos ||
      !elementos.formulario ||
      !elementos.brigada ||
      !elementos.tipo ||
      !elementos.puntos ||
      !elementos.motivo ||
      !elementos.contador ||
      !elementos.ayuda ||
      !elementos.cuposBonos ||
      !elementos.filtro ||
      !elementos.botonRegistrar ||
      !elementos.botonActualizar ||
      !elementos.estado ||
      !elementos.lista ||
      !elementos.tope ||
      !elementos.avisoFormulario
    ) {
      return;
    }

    elementos.avisos.tabIndex = -1;
    elementos.tope.textContent = L.textoTope();
    elementos.ayuda.textContent = L.textoAyudaTipo("");

    Cronicas.docente.pintarNavegacion("ajustes.html");

    elementos.tipo.addEventListener("change", alCambiarTipo);
    elementos.brigada.addEventListener("change", function () {
      actualizarCupos();
      limpiarErrorFormulario();
    });
    elementos.puntos.addEventListener("input", function () {
      limpiarErrorFormulario();
    });
    elementos.motivo.addEventListener("input", function () {
      actualizarContador();
      limpiarErrorFormulario();
    });
    elementos.filtro.addEventListener(
      "change",
      renderizarLista
    );
    elementos.formulario.addEventListener(
      "submit",
      manejarEnvio
    );
    elementos.botonActualizar.addEventListener("click", function () {
      cargarAjustes();
    });

    actualizarContador();
    cargarTodo();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
