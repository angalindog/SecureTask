/* SecureTask: interacciones accesibles, sin CDN ni código en línea. */
(function () {
  "use strict";

  const raiz = document.documentElement;
  const botonTema = document.querySelector("[data-theme-toggle]");
  const consultaOscuro = window.matchMedia("(prefers-color-scheme: dark)");

  function temaActual() {
    return raiz.dataset.theme || (consultaOscuro.matches ? "dark" : "light");
  }

  function pintarBotonTema() {
    if (!botonTema) return;
    const oscuro = temaActual() === "dark";
    botonTema.textContent = oscuro ? "Modo claro" : "Modo oscuro";
    botonTema.setAttribute("aria-pressed", String(oscuro));
  }

  // Recupera la preferencia guardada; si no hay, respeta al sistema operativo.
  try {
    const guardado = localStorage.getItem("securetask-tema");
    if (guardado === "dark" || guardado === "light") {
      raiz.dataset.theme = guardado;
    }
  } catch (error) {
    /* El navegador puede bloquear localStorage; se usa el tema del sistema. */
  }
  pintarBotonTema();

  if (botonTema) {
    botonTema.addEventListener("click", function () {
      const nuevo = temaActual() === "dark" ? "light" : "dark";
      raiz.dataset.theme = nuevo;
      try {
        localStorage.setItem("securetask-tema", nuevo);
      } catch (error) {
        /* Sin persistencia también funciona durante la visita. */
      }
      pintarBotonTema();
    });
  }

  consultaOscuro.addEventListener("change", function () {
    if (!raiz.dataset.theme) pintarBotonTema();
  });

  // Mostrar u ocultar contraseña sin enviar nada al servidor.
  document.querySelectorAll("[data-toggle-password]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      const campo = document.getElementById(boton.dataset.target);
      if (!campo) return;
      const oculta = campo.type === "password";
      campo.type = oculta ? "text" : "password";
      boton.textContent = oculta ? "Ocultar" : "Mostrar";
      boton.setAttribute("aria-pressed", String(oculta));
      campo.focus();
    });
  });

  // Indicador de fortaleza: informativo. La validación real está en el servidor.
  const nivelTexto = ["", "Muy débil", "Débil", "Aceptable", "Fuerte"];
  document.querySelectorAll("[data-strength-input]").forEach(function (campo) {
    const caja = campo.closest(".field");
    if (!caja) return;
    const medidor = caja.querySelector("[data-strength-meter]");
    const barra = caja.querySelector("[data-strength-fill]");
    const texto = caja.querySelector("[data-strength-text]");
    if (!medidor || !barra || !texto) return;

    function evaluar() {
      const valor = campo.value;
      if (!valor) {
        medidor.hidden = true;
        barra.className = "strength-fill";
        texto.textContent = "Escribe una contraseña de 12 caracteres o más.";
        return;
      }
      medidor.hidden = false;
      let nivel = 0;
      if (valor.length >= 12) nivel += 1;
      if (valor.length >= 16) nivel += 1;
      if (/[a-z]/.test(valor) && /[A-Z]/.test(valor)) nivel += 1;
      if (/\d/.test(valor)) nivel += 1;
      if (/[^A-Za-z0-9]/.test(valor)) nivel += 1;
      nivel = Math.min(4, Math.max(1, nivel));
      barra.className = "strength-fill level-" + nivel;
      if (valor.length < 12) {
        texto.textContent = "Muy débil: faltan " + (12 - valor.length) + " caracteres como mínimo.";
      } else {
        texto.textContent = "Fortaleza: " + nivelTexto[nivel] +
          " (la longitud mínima de 12 ya se cumple).";
      }
    }
    campo.addEventListener("input", evaluar);
    evaluar();
  });

  // Confirmación de acciones destructivas con el diálogo nativo (accesible).
  document.querySelectorAll("form[data-confirm]").forEach(function (formulario) {
    formulario.addEventListener("submit", function (evento) {
      if (!window.confirm(formulario.dataset.confirm)) {
        evento.preventDefault();
      }
    });
  });

  // Impresión de los códigos de recuperación.
  document.querySelectorAll("[data-print]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      window.print();
    });
  });
})();
