(function () {
  "use strict";

  var TEXTOS_ESTADO = {
    cerrada: "Cerrada",
    abierta: "Abierta",
    enviada: "Enviada, en revisión",
    calificada: "Calificada"
  };

  var ICONOS_ESTADO = {
    cerrada: "×",
    abierta: "▸",
    enviada: "…",
    calificada: "✔"
  };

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
      var barra = crear("div", "barra-archivo");
      barra.setAttribute("role", "progressbar");
      barra.setAttribute("aria-valuemin", "0");
      barra.setAttribute("aria-valuemax", "100");
      barra.setAttribute("aria-valuenow", String(porcentaje));
      barra.setAttribute("aria-label", "Archivo restaurado");

      var relleno = crear("div", "barra-archivo__relleno");
      relleno.style.width = porcentaje + "%";
      barra.appendChild(relleno);
      return barra;
    }

    function crearSello404() {
      var contenedor = crear("div", "sello-404");
      var imagen = document.createElement("img");
      imagen.src = "img/sello-404.svg";
      imagen.alt = "Sello ERROR 404: misión aún no disponible";
      imagen.width = 220;
      imagen.height = 120;
      contenedor.appendChild(imagen);
      return contenedor;
    }

    function crearEtiquetaEstado(mision) {
      var insignia = crear(
        "span",
        "insignia insignia--" + mision.estado
      );
      var icono = crear(
        "span",
        "insignia__icono",
        ICONOS_ESTADO[mision.estado] || "•"
      );
      icono.setAttribute("aria-hidden", "true");
      insignia.appendChild(icono);
      insignia.appendChild(
        crear(
          "span",
          "insignia__texto",
          TEXTOS_ESTADO[mision.estado] || mision.estado
        )
      );
      return insignia;
    }

    function crearCabecera(mision) {
      var cabecera = crear("div", "tarjeta-mision__cabecera");
      var numero = Number(mision.numero);
      var textoNumero = numero < 10 ? "0" + numero : String(numero);
      var placa = crear("span", "tarjeta-mision__numero", textoNumero);
      placa.setAttribute("aria-hidden", "true");
      cabecera.appendChild(placa);

      var titulos = crear("div", "tarjeta-mision__titulos");
      titulos.appendChild(
        crear(
          "p",
          "tarjeta-mision__antetitulo",
          "Misión " + mision.numero
        )
      );
      titulos.appendChild(
        crear("h2", "tarjeta-mision__titulo", mision.titulo)
      );
      cabecera.appendChild(titulos);
      return cabecera;
    }

    function crearTarjeta(mision) {
      var cerrada = mision.estado === "cerrada";
      var articulo = crear(
        "article",
        "documento tarjeta-mision mision-" +
          mision.numero +
          (cerrada
            ? " tarjeta-mision--cerrada"
            : " tarjeta-mision--disponible")
      );

      articulo.appendChild(crearCabecera(mision));

      if (cerrada) {
        articulo.appendChild(crearSello404());
      }

      var estado = crear("div", "tarjeta-mision__estado");
      estado.appendChild(crearEtiquetaEstado(mision));
      articulo.appendChild(estado);

      articulo.appendChild(
        crear("p", "tarjeta-mision__capacidad", mision.capacidad)
      );

      articulo.appendChild(
        crear(
          "p",
          "tarjeta-mision__puntos",
          "Puntos: " + mision.puntos + " de " + mision.puntaje_max
        )
      );

      articulo.appendChild(crearBarra(mision.porcentaje));

      articulo.appendChild(
        crear(
          "p",
          "texto-porcentaje",
          "Archivo restaurado: " + mision.porcentaje + " %"
        )
      );

      articulo.appendChild(
        crear(
          "p",
          "tarjeta-mision__retos",
          "Retos enviados: " +
            mision.retos_enviados +
            " de " +
            mision.retos_total +
            " · Calificados: " +
            mision.retos_calificados
        )
      );

      if (mision.retos_por_corregir > 0) {
        articulo.appendChild(
          crear(
            "p",
            "aviso-correccion",
            "El docente pidió corregir " +
              mision.retos_por_corregir +
              " reto(s). Revisa la retroalimentación y vuelve a enviar."
          )
        );
      }

      if (mision.sello) {
        articulo.appendChild(
          crear(
            "p",
            "sello-mision",
            "Sello de misión conseguido"
          )
        );
      }

      if (cerrada) {
        articulo.appendChild(
          crear(
            "p",
            "texto-no-disponible",
            "Esta misión aún no está disponible."
          )
        );
      } else {
        var enlace = crear(
          "a",
          "boton tarjeta-mision__enlace",
          "Abrir misión"
        );
        enlace.href = "mision.html?id=" + encodeURIComponent(mision.id);
        enlace.setAttribute(
          "aria-label",
          "Abrir misión " + mision.numero + ": " + mision.titulo
        );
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
          rejilla.appendChild(crearTarjeta(mision));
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
