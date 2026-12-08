(function () {
  "use strict";

  var TEXTOS_ESTADO = {
    cerrada: "Cerrada",
    abierta: "Abierta",
    enviada: "Enviada, en revisión",
    calificada: "Calificada"
  };

  function iniciar() {
    if (
      !window.Cronicas ||
      !window.Cronicas.sesion ||
      !window.Cronicas.api
    ) {
      return;
    }

    if (!Cronicas.sesion.requerir()) {
      return;
    }

    var nombreBrigada = document.getElementById("nombre-brigada");
    var botonSalir = document.getElementById("boton-salir");
    var avisos = document.getElementById("avisos-misiones");
    var rejilla = document.querySelector(".rejilla-misiones");

    if (!rejilla) {
      return;
    }

    if (nombreBrigada) {
      nombreBrigada.textContent =
        Cronicas.sesion.nombre() || "Brigada";
    }

    if (botonSalir) {
      botonSalir.addEventListener("click", function () {
        Cronicas.sesion.cerrar();
        window.location.href = "index.html";
      });
    }

    var ultimaRespuesta = null;
    var avisoVisible = false;

    function mostrarAviso() {
      if (!avisos || avisoVisible) {
        return;
      }
      avisos.textContent = "Reconectando con el archivo…";
      avisos.classList.remove("oculto");
      avisoVisible = true;
    }

    function ocultarAviso() {
      if (!avisos || !avisoVisible) {
        return;
      }
      avisos.textContent = "";
      avisos.classList.add("oculto");
      avisoVisible = false;
    }

    function crearBarra(porcentaje) {
      var barra = document.createElement("div");
      barra.className = "barra-archivo";
      barra.setAttribute("role", "progressbar");
      barra.setAttribute("aria-valuemin", "0");
      barra.setAttribute("aria-valuemax", "100");
      barra.setAttribute("aria-valuenow", String(porcentaje));
      barra.setAttribute("aria-label", "Archivo restaurado");

      var relleno = document.createElement("div");
      relleno.className = "barra-archivo__relleno";
      relleno.style.width = porcentaje + "%";
      barra.appendChild(relleno);
      return barra;
    }

    function crearSello404() {
      var contenedor = document.createElement("div");
      contenedor.className = "sello-404";
      var imagen = document.createElement("img");
      imagen.src = "img/sello-404.svg";
      imagen.alt = "Sello ERROR 404: misión aún no disponible";
      imagen.width = 220;
      imagen.height = 120;
      contenedor.appendChild(imagen);
      return contenedor;
    }

    function crearDocumento(mision) {
      var articulo = document.createElement("article");
      articulo.className = "documento";
      var cerrada = mision.estado === "cerrada";
      if (cerrada) {
        articulo.classList.add("documento--alterado");
      }

      var titulo = document.createElement("h2");
      titulo.textContent =
        "Misión " + mision.numero + ": " + mision.titulo;
      articulo.appendChild(titulo);

      if (cerrada) {
        articulo.appendChild(crearSello404());
      }

      var capacidad = document.createElement("p");
      capacidad.textContent = mision.capacidad;
      articulo.appendChild(capacidad);

      var insignia = document.createElement("span");
      insignia.className = "insignia insignia--" + mision.estado;
      insignia.textContent =
        TEXTOS_ESTADO[mision.estado] || mision.estado;
      articulo.appendChild(insignia);

      var puntos = document.createElement("p");
      puntos.textContent =
        "Puntos: " +
        mision.puntos +
        " de " +
        mision.puntaje_max;
      articulo.appendChild(puntos);

      articulo.appendChild(crearBarra(mision.porcentaje));

      var porcentaje = document.createElement("p");
      porcentaje.className = "texto-porcentaje";
      porcentaje.textContent =
        "Archivo restaurado: " + mision.porcentaje + " %";
      articulo.appendChild(porcentaje);

      var retos = document.createElement("p");
      retos.textContent =
        "Retos enviados: " +
        mision.retos_enviados +
        " de " +
        mision.retos_total +
        " · Calificados: " +
        mision.retos_calificados;
      articulo.appendChild(retos);

      if (mision.retos_por_corregir > 0) {
        var correccion = document.createElement("p");
        correccion.className = "aviso-correccion";
        correccion.textContent =
          "El docente pidió corregir " +
          mision.retos_por_corregir +
          " reto(s). Revisa la retroalimentación y vuelve a enviar.";
        articulo.appendChild(correccion);
      }

      if (mision.sello) {
        var sello = document.createElement("p");
        sello.className = "sello-mision";
        sello.textContent = "Sello de misión conseguido";
        articulo.appendChild(sello);
      }

      if (cerrada) {
        var noDisponible = document.createElement("p");
        noDisponible.className = "texto-no-disponible";
        noDisponible.textContent =
          "Esta misión aún no está disponible.";
        articulo.appendChild(noDisponible);
      } else {
        var enlace = document.createElement("a");
        enlace.className = "boton";
        enlace.href =
          "mision.html?id=" + encodeURIComponent(mision.id);
        enlace.textContent = "Abrir misión";
        articulo.appendChild(enlace);
      }

      return articulo;
    }

    function pintar(misiones) {
      rejilla.textContent = "";
      misiones
        .slice()
        .sort(function (a, b) {
          return a.numero - b.numero;
        })
        .forEach(function (mision) {
          rejilla.appendChild(crearDocumento(mision));
        });
    }

    function actualizar() {
      return Cronicas.api
        .llamar("/api/misiones")
        .then(function (datos) {
          if (!datos || datos.juego_cerrado) {
            window.location.href = "final.html";
            return;
          }
          ocultarAviso();
          var texto = JSON.stringify(datos);
          if (texto !== ultimaRespuesta) {
            ultimaRespuesta = texto;
            pintar(datos.misiones || []);
          }
        })
        .catch(function () {
          mostrarAviso();
        });
    }

    Cronicas.api.iniciarSondeo(actualizar, 5000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
