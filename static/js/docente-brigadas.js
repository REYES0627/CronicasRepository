(function () {
  "use strict";

  var brigadas = [];
  var miniFormularios = {};
  var enfocarMini = null;
  var siguienteFilaId = 0;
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

  function mostrarAvisoConReintento(mensaje) {
    elementos.avisos.textContent = "";
    elementos.avisos.appendChild(
      document.createTextNode(mensaje + " ")
    );
    var boton = crear("button", "boton", "Reintentar");
    boton.type = "button";
    boton.addEventListener("click", function () {
      ocultarAviso();
      cargarBrigadas();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
  }

  function mostrarAvisoExito(mensaje) {
    elementos.avisos.textContent = mensaje;
    elementos.avisos.classList.remove("oculto");
    elementos.avisos.focus();
  }

  function limpiarErrorCreacion() {
    elementos.avisoCreacion.textContent = "";
    elementos.avisoCreacion.classList.add("oculto");
  }

  function mostrarErrorCreacion(texto) {
    elementos.avisoCreacion.textContent = texto;
    elementos.avisoCreacion.classList.remove("oculto");
  }

  function crearSelectRol(valor) {
    var select = document.createElement("select");
    var sinRol = document.createElement("option");
    sinRol.value = "";
    sinRol.textContent = "Sin rol";
    select.appendChild(sinRol);

    Cronicas.docenteLogica.ROLES.forEach(function (rol) {
      var opcion = document.createElement("option");
      opcion.value = rol;
      opcion.textContent = Cronicas.docenteLogica.etiquetaRol(rol);
      select.appendChild(opcion);
    });
    select.value = valor || "";
    return select;
  }

  function actualizarBotonAgregar() {
    elementos.botonAgregar.disabled =
      elementos.filas.children.length >=
      Cronicas.docenteLogica.MAX_INTEGRANTES;
  }

  function agregarFila() {
    if (
      elementos.filas.children.length >=
      Cronicas.docenteLogica.MAX_INTEGRANTES
    ) {
      return;
    }

    siguienteFilaId += 1;
    var numero = siguienteFilaId;
    var fila = crear("div", "fila-integrante");

    var campoNombre = crear("div", "campo-integrante");
    var etiquetaNombre = crear(
      "label",
      null,
      "Nombre del integrante " + numero
    );
    etiquetaNombre.setAttribute(
      "for",
      "integrante-nombre-" + numero
    );
    var input = document.createElement("input");
    input.id = "integrante-nombre-" + numero;
    input.type = "text";
    input.maxLength = Cronicas.docenteLogica.NOMBRE_MAX;
    input.autocomplete = "off";
    campoNombre.appendChild(etiquetaNombre);
    campoNombre.appendChild(input);

    var campoRol = crear("div", "campo-integrante");
    var etiquetaRol = crear(
      "label",
      null,
      "Rol del integrante " + numero
    );
    var idRol = "integrante-rol-" + numero;
    etiquetaRol.setAttribute("for", idRol);
    var select = crearSelectRol("");
    select.id = idRol;
    campoRol.appendChild(etiquetaRol);
    campoRol.appendChild(select);

    var quitarBoton = crear(
      "button",
      "boton-docente-secundario quitar-integrante",
      "Quitar"
    );
    quitarBoton.type = "button";
    quitarBoton.setAttribute("aria-label", "Quitar integrante");
    quitarBoton.addEventListener("click", function () {
      elementos.filas.removeChild(fila);
      actualizarBotonAgregar();
      elementos.botonAgregar.focus();
    });

    fila.appendChild(campoNombre);
    fila.appendChild(campoRol);
    fila.appendChild(quitarBoton);
    elementos.filas.appendChild(fila);
    actualizarBotonAgregar();
    input.focus();
  }

  function leerFilas() {
    var filas = [];
    for (
      var i = 0;
      i < elementos.filas.children.length;
      i += 1
    ) {
      var fila = elementos.filas.children[i];
      var input = fila.querySelector("input");
      var select = fila.querySelector("select");
      filas.push({
        nombre: input ? input.value : "",
        rol: select ? select.value : ""
      });
    }
    return filas;
  }

  function limpiarFormulario() {
    elementos.nombre.value = "";
    elementos.codigo.value = "";
    elementos.filas.textContent = "";
    siguienteFilaId = 0;
    actualizarBotonAgregar();
    limpiarErrorCreacion();
  }

  function copiarCodigo(codigo, caja) {
    var aviso = caja.querySelector(".codigo-creado__aviso");
    if (!aviso) {
      aviso = crear("p", "codigo-creado__aviso");
      caja.appendChild(aviso);
    }

    try {
      if (
        navigator.clipboard &&
        navigator.clipboard.writeText
      ) {
        navigator.clipboard
          .writeText(codigo)
          .then(function () {
            aviso.textContent = "Código copiado.";
            Cronicas.docente.anunciar("Código copiado");
          })
          .catch(function () {
            aviso.textContent =
              "No se pudo copiar. Selecciona el código y cópialo a mano.";
          });
      } else {
        aviso.textContent =
          "No se pudo copiar. Selecciona el código y cópialo a mano.";
      }
    } catch (error) {
      aviso.textContent =
        "No se pudo copiar. Selecciona el código y cópialo a mano.";
    }
  }

  function mostrarCodigoCreado(brigada) {
    elementos.codigoCreado.textContent = "";
    var caja = crear("div", "codigo-creado");
    caja.appendChild(
      crear("p", null, "Brigada creada: " + brigada.nombre)
    );
    caja.appendChild(
      crear("span", "codigo-creado__valor", brigada.codigo)
    );
    var boton = crear("button", "boton", "Copiar código");
    boton.type = "button";
    boton.addEventListener("click", function () {
      copiarCodigo(brigada.codigo, caja);
    });
    caja.appendChild(boton);
    elementos.codigoCreado.appendChild(caja);
  }

  function crearMiniFormulario(
    brigada,
    mini,
    mostrarError,
    limpiarError
  ) {
    var contenedor = crear("div", "mini-formulario");

    var campoNombre = crear("div", "campo");
    var etiquetaNombre = document.createElement("label");
    etiquetaNombre.textContent = "Nombre";
    var input = document.createElement("input");
    input.type = "text";
    input.maxLength = Cronicas.docenteLogica.NOMBRE_MAX;
    input.autocomplete = "off";
    input.value = mini.nombre || "";
    etiquetaNombre.appendChild(input);
    campoNombre.appendChild(etiquetaNombre);
    contenedor.appendChild(campoNombre);

    var campoRol = crear("div", "campo");
    var etiquetaRol = document.createElement("label");
    etiquetaRol.textContent = "Rol";
    var select = crearSelectRol(mini.rol || "");
    etiquetaRol.appendChild(select);
    campoRol.appendChild(etiquetaRol);
    contenedor.appendChild(campoRol);

    input.addEventListener("input", function () {
      mini.nombre = input.value;
      limpiarError();
    });
    select.addEventListener("change", function () {
      mini.rol = select.value;
      limpiarError();
    });

    var acciones = crear("div", "mini-formulario__acciones");
    var guardar = crear("button", "boton", "Guardar");
    guardar.type = "button";
    var cancelar = crear(
      "button",
      "boton-docente-secundario",
      "Cancelar"
    );
    cancelar.type = "button";

    cancelar.addEventListener("click", function () {
      delete miniFormularios[brigada.id];
      renderizarLista();
    });

    guardar.addEventListener("click", function () {
      limpiarError();
      var validacion = Cronicas.docenteLogica.validarNombre(
        input.value
      );
      if (!validacion.ok) {
        mostrarError(validacion.mensaje);
        input.focus();
        return;
      }

      guardar.disabled = true;
      cancelar.disabled = true;
      Cronicas.docente
        .llamar(
          "/api/docente/brigadas/" +
            brigada.id +
            "/integrantes",
          {
            metodo: "POST",
            cuerpo: Cronicas.docenteLogica.construirIntegrante(
              validacion.valor,
              select.value
            )
          }
        )
        .then(function () {
          delete miniFormularios[brigada.id];
          Cronicas.docente.anunciar("Integrante agregado");
          return cargarBrigadas();
        })
        .catch(function (error) {
          guardar.disabled = false;
          cancelar.disabled = false;
          mostrarError(
            error && error.mensaje
              ? error.mensaje
              : "No se pudo agregar el integrante."
          );
        });
    });

    acciones.appendChild(guardar);
    acciones.appendChild(cancelar);
    contenedor.appendChild(acciones);
    return contenedor;
  }

  function abrirConfirmacion(
    tarjeta,
    texto,
    textoSi,
    claseSi,
    alConfirmar,
    botonOrigen
  ) {
    if (tarjeta.querySelector(".confirmacion")) {
      return;
    }

    var caja = crear("div", "confirmacion");
    caja.appendChild(crear("p", null, texto));

    var acciones = crear("div", "confirmacion__acciones");
    var si = crear("button", claseSi, textoSi);
    si.type = "button";
    var no = crear("button", "boton-secundario", "Cancelar");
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
      botonOrigen.focus();
    });

    si.addEventListener("click", function () {
      alConfirmar(si, no, caja);
    });
  }

  function crearAcciones(
    tarjeta,
    brigada,
    mostrarError,
    limpiarError
  ) {
    var acciones = crear("div", "acciones-brigada");
    var L = Cronicas.listadoLogica;
    var accion = L.accionActivaBrigada(brigada.activa);

    var botonActiva = crear(
      "button",
      "boton-docente-secundario",
      accion
    );
    botonActiva.type = "button";
    botonActiva.setAttribute(
      "aria-label",
      accion + ": " + brigada.nombre
    );

    var botonBorrar = crear(
      "button",
      "boton-peligro",
      "Borrar brigada"
    );
    botonBorrar.type = "button";
    botonBorrar.setAttribute(
      "aria-label",
      "Borrar la brigada " + brigada.nombre
    );

    acciones.appendChild(botonActiva);
    acciones.appendChild(botonBorrar);
    tarjeta.appendChild(acciones);

    function deshabilitar(estado) {
      var botones = tarjeta.querySelectorAll("button");
      for (var i = 0; i < botones.length; i += 1) {
        botones[i].disabled = estado;
      }
    }

    function aplicarActiva(
      nuevaActiva,
      si,
      no,
      caja
    ) {
      deshabilitar(true);
      if (si) {
        si.disabled = true;
        no.disabled = true;
      }
      Cronicas.docente
        .llamar("/api/docente/brigadas/" + brigada.id, {
          metodo: "PATCH",
          cuerpo: { activa: nuevaActiva }
        })
        .then(function () {
          limpiarError();
          if (caja && caja.parentNode === tarjeta) {
            tarjeta.removeChild(caja);
          }
          var mensaje = L.textoResultadoActiva(
            nuevaActiva,
            brigada.nombre
          );
          return cargarBrigadas().then(function () {
            mostrarAvisoExito(mensaje);
            Cronicas.docente.anunciar(mensaje);
          });
        })
        .catch(function (error) {
          deshabilitar(false);
          if (si) {
            si.disabled = false;
            no.disabled = false;
          }
          mostrarError(
            error && error.mensaje
              ? error.mensaje
              : "No se pudo actualizar la brigada."
          );
        });
    }

    function aplicarBorrado(si, no, caja) {
      deshabilitar(true);
      si.disabled = true;
      no.disabled = true;
      Cronicas.docente
        .llamar("/api/docente/brigadas/" + brigada.id, {
          metodo: "DELETE"
        })
        .then(function () {
          limpiarError();
          if (caja.parentNode === tarjeta) {
            tarjeta.removeChild(caja);
          }
          var mensaje = L.textoResultadoBorrado(
            brigada.nombre
          );
          return cargarBrigadas().then(function () {
            mostrarAvisoExito(mensaje);
            Cronicas.docente.anunciar(mensaje);
          });
        })
        .catch(function (error) {
          deshabilitar(false);
          si.disabled = false;
          no.disabled = false;
          mostrarError(
            error && error.mensaje
              ? error.mensaje
              : "No se pudo borrar la brigada."
          );
        });
    }

    // Reactivar es inmediato; desactivar y borrar piden confirmación.
    botonActiva.addEventListener("click", function () {
      limpiarError();
      if (brigada.activa) {
        abrirConfirmacion(
          tarjeta,
          L.textoConfirmacionDesactivar(),
          "Sí, desactivar",
          "boton",
          function (si, no, caja) {
            aplicarActiva(false, si, no, caja);
          },
          botonActiva
        );
      } else {
        aplicarActiva(true, null, null, null);
      }
    });

    botonBorrar.addEventListener("click", function () {
      limpiarError();
      abrirConfirmacion(
        tarjeta,
        L.textoConfirmacionBorrar(),
        "Sí, borrar",
        "boton-peligro",
        function (si, no, caja) {
          aplicarBorrado(si, no, caja);
        },
        botonBorrar
      );
    });
  }

  function crearTarjeta(brigada) {
    var tarjeta = crear("article", "documento tarjeta-brigada");
    var cabecera = crear("div", "tarjeta-brigada__cabecera");
    cabecera.appendChild(crear("h3", null, brigada.nombre));
    cabecera.appendChild(
      crear(
        "span",
        "insignia " +
          (brigada.activa
            ? "insignia--abierta"
            : "insignia--cerrada"),
        Cronicas.docenteLogica.estadoBrigada(brigada.activa)
      )
    );
    tarjeta.appendChild(cabecera);

    tarjeta.appendChild(
      crear("span", "codigo-brigada", brigada.codigo)
    );

    var integrantes = Array.isArray(brigada.integrantes)
      ? brigada.integrantes
      : [];
    tarjeta.appendChild(
      crear(
        "p",
        "cupo",
        Cronicas.docenteLogica.textoCupo(integrantes.length)
      )
    );

    if (integrantes.length === 0) {
      tarjeta.appendChild(
        crear(
          "p",
          "sin-integrantes",
          "Sin integrantes registrados."
        )
      );
    } else {
      var lista = crear("ul", "lista-integrantes");
      integrantes.forEach(function (integrante) {
        var item = document.createElement("li");
        item.textContent = integrante.nombre;
        item.appendChild(
          crear(
            "span",
            "etiqueta-rol",
            Cronicas.docenteLogica.etiquetaRol(integrante.rol)
          )
        );
        lista.appendChild(item);
      });
      tarjeta.appendChild(lista);
    }

    var error = crear("div", "aviso aviso-error oculto");
    error.setAttribute("role", "alert");
    tarjeta.appendChild(error);

    function mostrarError(mensaje) {
      error.textContent = mensaje;
      error.classList.remove("oculto");
    }

    function limpiarError() {
      error.textContent = "";
      error.classList.add("oculto");
    }

    if (Cronicas.docenteLogica.puedeAgregarIntegrante(brigada)) {
      var mini = miniFormularios[brigada.id];
      if (mini) {
        tarjeta.appendChild(
          crearMiniFormulario(
            brigada,
            mini,
            mostrarError,
            limpiarError
          )
        );
      } else {
        var agregar = crear(
          "button",
          "boton-docente-secundario",
          "Agregar integrante"
        );
        agregar.type = "button";
        agregar.addEventListener("click", function () {
          miniFormularios[brigada.id] = {
            nombre: "",
            rol: ""
          };
          enfocarMini = brigada.id;
          renderizarLista();
        });
        tarjeta.appendChild(agregar);
      }
    } else {
      tarjeta.appendChild(crear("p", "cupo", "Cupo completo."));
    }

    crearAcciones(tarjeta, brigada, mostrarError, limpiarError);

    return tarjeta;
  }

  function podarMiniFormularios() {
    var existentes = {};
    brigadas.forEach(function (brigada) {
      existentes[brigada.id] = true;
    });
    Object.keys(miniFormularios).forEach(function (id) {
      if (!existentes[id]) {
        delete miniFormularios[id];
      }
    });
  }

  function renderizarLista() {
    elementos.lista.textContent = "";
    if (brigadas.length === 0) {
      elementos.lista.appendChild(
        crear(
          "p",
          "sin-brigadas",
          "Aún no hay brigadas. Crea la primera arriba."
        )
      );
      return;
    }

    brigadas.forEach(function (brigada) {
      var tarjeta = crearTarjeta(brigada);
      elementos.lista.appendChild(tarjeta);
      if (enfocarMini === brigada.id) {
        var input = tarjeta.querySelector(
          ".mini-formulario input"
        );
        if (input) {
          input.focus();
        }
      }
    });
    enfocarMini = null;
  }

  function cargarBrigadas() {
    return Cronicas.docente
      .llamar("/api/docente/brigadas")
      .then(function (datos) {
        brigadas = Array.isArray(datos) ? datos : [];
        ocultarAviso();
        podarMiniFormularios();
        renderizarLista();
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return;
        }
        mostrarAvisoConReintento(
          error && error.mensaje
            ? error.mensaje
            : "No se pudieron cargar las brigadas."
        );
      });
  }

  function manejarCreacion(evento) {
    evento.preventDefault();
    limpiarErrorCreacion();

    var nombre = Cronicas.docenteLogica.validarNombre(
      elementos.nombre.value
    );
    if (!nombre.ok) {
      mostrarErrorCreacion(nombre.mensaje);
      elementos.nombre.focus();
      return;
    }

    var codigo = Cronicas.docenteLogica.validarCodigo(
      elementos.codigo.value
    );
    if (!codigo.ok) {
      mostrarErrorCreacion(codigo.mensaje);
      elementos.codigo.focus();
      return;
    }

    var integrantes = Cronicas.docenteLogica.validarIntegrantes(
      leerFilas()
    );
    if (!integrantes.ok) {
      mostrarErrorCreacion(integrantes.mensaje);
      var primerInput = elementos.filas.querySelector("input");
      if (primerInput) {
        primerInput.focus();
      } else {
        elementos.botonAgregar.focus();
      }
      return;
    }

    var boton = elementos.botonCrear;
    boton.disabled = true;
    boton.textContent = "Creando…";
    Cronicas.docente
      .llamar("/api/docente/brigadas", {
        metodo: "POST",
        cuerpo: Cronicas.docenteLogica.construirBrigada(
          nombre.valor,
          codigo.valor,
          integrantes.valor
        )
      })
      .then(function (datos) {
        limpiarFormulario();
        elementos.nombre.focus();
        mostrarCodigoCreado(datos);
        Cronicas.docente.anunciar("Brigada creada");
        return cargarBrigadas();
      })
      .catch(function (error) {
        mostrarErrorCreacion(
          error && error.mensaje
            ? error.mensaje
            : "No se pudo crear la brigada."
        );
      })
      .then(function () {
        boton.disabled = false;
        boton.textContent = "Crear brigada";
      });
  }

  function iniciar() {
    if (
      !window.Cronicas ||
      !Cronicas.docente ||
      !Cronicas.docenteLogica
    ) {
      return;
    }
    if (!Cronicas.docente.requerir()) {
      return;
    }

    elementos.avisos = document.getElementById("avisos");
    elementos.nombre = document.getElementById("nombre-brigada");
    elementos.codigo = document.getElementById("codigo-nueva");
    elementos.filas = document.getElementById("filas-integrantes");
    elementos.botonAgregar = document.getElementById(
      "boton-agregar-integrante"
    );
    elementos.botonCrear = document.getElementById(
      "boton-crear-brigada"
    );
    elementos.avisoCreacion = document.getElementById(
      "aviso-creacion"
    );
    elementos.codigoCreado = document.getElementById(
      "codigo-creado"
    );
    elementos.lista = document.getElementById("lista-brigadas");
    elementos.formulario = document.getElementById(
      "formulario-brigada"
    );
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );
    elementos.botonImprimir = document.getElementById(
      "boton-imprimir"
    );

    if (
      !elementos.avisos ||
      !elementos.nombre ||
      !elementos.codigo ||
      !elementos.filas ||
      !elementos.botonAgregar ||
      !elementos.botonCrear ||
      !elementos.avisoCreacion ||
      !elementos.lista ||
      !elementos.formulario
    ) {
      return;
    }

    Cronicas.docente.pintarNavegacion("brigadas.html");

    elementos.avisos.tabIndex = -1;

    elementos.botonAgregar.addEventListener("click", agregarFila);
    elementos.formulario.addEventListener(
      "submit",
      manejarCreacion
    );
    if (elementos.botonActualizar) {
      elementos.botonActualizar.addEventListener(
        "click",
        cargarBrigadas
      );
    }
    if (elementos.botonImprimir) {
      elementos.botonImprimir.addEventListener("click", function () {
        window.print();
      });
    }

    actualizarBotonAgregar();
    cargarBrigadas();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
