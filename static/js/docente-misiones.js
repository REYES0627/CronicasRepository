(function () {
  "use strict";

  var misiones = [];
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
      cargarMisiones();
    });
    elementos.avisos.appendChild(boton);
    elementos.avisos.classList.remove("oculto");
  }

  function mostrarError(elemento, mensaje) {
    elemento.textContent = mensaje;
    elemento.classList.remove("oculto");
  }

  function limpiarError(elemento) {
    elemento.textContent = "";
    elemento.classList.add("oculto");
  }

  function actualizarResumen() {
    elementos.resumen.textContent =
      Cronicas.docenteLogica.textoMisionesActivas(misiones);
  }

  function crearBotonPrincipal(mision) {
    var accion = Cronicas.docenteLogica.accionMision(
      mision.activa
    );
    var boton = crear("button", "boton", accion);
    boton.type = "button";
    boton.setAttribute(
      "aria-label",
      accion + " " + mision.numero
    );
    return boton;
  }

  function pintarTarjeta(mision) {
    var tarjeta = crear(
      "article",
      "documento tarjeta-mision-docente"
    );
    tarjeta.appendChild(
      crear(
        "h2",
        null,
        "Misión " + mision.numero + ": " + mision.titulo
      )
    );
    tarjeta.appendChild(crear("p", null, mision.capacidad));
    tarjeta.appendChild(
      crear(
        "p",
        null,
        "Puntaje máximo: " + mision.puntaje_max
      )
    );
    tarjeta.appendChild(
      crear(
        "span",
        "insignia " +
          (mision.activa
            ? "insignia--abierta"
            : "insignia--cerrada"),
        Cronicas.docenteLogica.estadoMision(mision.activa)
      )
    );

    var error = crear("div", "aviso aviso-error oculto");
    error.setAttribute("role", "alert");
    tarjeta.appendChild(error);

    var boton = crearBotonPrincipal(mision);
    boton.addEventListener("click", function () {
      if (mision.activa) {
        mostrarConfirmacion(tarjeta, mision, error, boton);
      } else {
        activarMision(tarjeta, mision, error, boton);
      }
    });
    tarjeta.appendChild(boton);

    return tarjeta;
  }

  function reemplazarTarjeta(tarjetaVieja, nuevaMision) {
    for (var i = 0; i < misiones.length; i += 1) {
      if (misiones[i].id === nuevaMision.id) {
        misiones[i] = nuevaMision;
        break;
      }
    }

    var nuevaTarjeta = pintarTarjeta(nuevaMision);
    var conectada = Boolean(tarjetaVieja.parentNode);
    if (conectada) {
      tarjetaVieja.parentNode.replaceChild(
        nuevaTarjeta,
        tarjetaVieja
      );
    }
    actualizarResumen();

    if (conectada) {
      var boton = nuevaTarjeta.querySelector("button");
      if (boton) {
        boton.focus();
      }
    }
  }

  function activarMision(tarjeta, mision, error, boton) {
    limpiarError(error);
    boton.disabled = true;
    Cronicas.docente
      .llamar("/api/docente/misiones/" + mision.id, {
        metodo: "PATCH",
        cuerpo: { activa: true }
      })
      .then(function (actualizada) {
        reemplazarTarjeta(tarjeta, actualizada);
        Cronicas.docente.anunciar(
          "Misión " + actualizada.numero + " activada"
        );
      })
      .catch(function (fallo) {
        boton.disabled = false;
        mostrarError(
          error,
          fallo && fallo.mensaje
            ? fallo.mensaje
            : "No se pudo activar la misión."
        );
      });
  }

  function mostrarConfirmacion(tarjeta, mision, error, boton) {
    limpiarError(error);
    quitar(tarjeta.querySelector(".confirmacion"));

    var panel = crear("div", "confirmacion");
    panel.appendChild(
      crear(
        "p",
        null,
        "Las brigadas ya no podrán enviar respuestas en esta misión. ¿Cerrar la misión?"
      )
    );

    var acciones = crear("div", "confirmacion__acciones");
    var si = crear("button", "boton", "Sí, cerrar");
    si.type = "button";
    var cancelar = crear(
      "button",
      "boton-secundario",
      "Cancelar"
    );
    cancelar.type = "button";

    cancelar.addEventListener("click", function () {
      quitar(panel);
      boton.focus();
    });

    si.addEventListener("click", function () {
      limpiarError(error);
      si.disabled = true;
      cancelar.disabled = true;
      Cronicas.docente
        .llamar("/api/docente/misiones/" + mision.id, {
          metodo: "PATCH",
          cuerpo: { activa: false }
        })
        .then(function (actualizada) {
          reemplazarTarjeta(tarjeta, actualizada);
          Cronicas.docente.anunciar(
            "Misión " + actualizada.numero + " cerrada"
          );
        })
        .catch(function (fallo) {
          si.disabled = false;
          cancelar.disabled = false;
          mostrarError(
            error,
            fallo && fallo.mensaje
              ? fallo.mensaje
              : "No se pudo cerrar la misión."
          );
        });
    });

    acciones.appendChild(si);
    acciones.appendChild(cancelar);
    panel.appendChild(acciones);
    tarjeta.appendChild(panel);
    si.focus();
  }

  function renderizarMisiones() {
    elementos.lista.textContent = "";
    var ordenadas = misiones
      .slice()
      .sort(function (a, b) {
        return Number(a.numero) - Number(b.numero);
      });

    if (ordenadas.length === 0) {
      elementos.lista.appendChild(
        crear("p", null, "No hay misiones.")
      );
      actualizarResumen();
      return;
    }

    ordenadas.forEach(function (mision) {
      elementos.lista.appendChild(pintarTarjeta(mision));
    });
    actualizarResumen();
  }

  function cargarMisiones() {
    return Cronicas.docente
      .llamar("/api/docente/misiones")
      .then(function (datos) {
        misiones = Array.isArray(datos) ? datos : [];
        ocultarAviso();
        renderizarMisiones();
      })
      .catch(function (error) {
        if (error && error.status === 401) {
          return;
        }
        mostrarAvisoConReintento(
          error && error.mensaje
            ? error.mensaje
            : "No se pudieron cargar las misiones."
        );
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
    elementos.resumen = document.getElementById(
      "resumen-misiones"
    );
    elementos.lista = document.getElementById("lista-misiones");
    elementos.botonActualizar = document.getElementById(
      "boton-actualizar"
    );

    if (
      !elementos.avisos ||
      !elementos.resumen ||
      !elementos.lista
    ) {
      return;
    }

    Cronicas.docente.pintarNavegacion("misiones.html");

    if (elementos.botonActualizar) {
      elementos.botonActualizar.addEventListener(
        "click",
        cargarMisiones
      );
    }

    cargarMisiones();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
