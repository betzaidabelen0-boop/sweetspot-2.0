/* Botón con forma de ojo para mostrar u ocultar cualquier campo de contraseña. */
(function () {
  var OJO = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>';
  var OJO_TACHADO = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 3l18 18"/><path d="M10.6 5.1A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.6 6.6C3.7 8.4 2 12 2 12s3.6 7 10 7c1.9 0 3.5-.6 4.9-1.5"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg>';

  document.querySelectorAll('input[type="password"]').forEach(function (campo) {
    var caja = document.createElement('div');
    caja.className = 'password';
    campo.parentNode.insertBefore(caja, campo);
    caja.appendChild(campo);

    var boton = document.createElement('button');
    boton.type = 'button';
    boton.className = 'password__ver';
    boton.setAttribute('aria-label', 'Mostrar contraseña');
    boton.setAttribute('aria-pressed', 'false');
    boton.innerHTML = OJO;
    caja.appendChild(boton);

    boton.addEventListener('click', function () {
      var visible = campo.type === 'password';
      campo.type = visible ? 'text' : 'password';
      boton.innerHTML = visible ? OJO_TACHADO : OJO;
      boton.setAttribute('aria-pressed', String(visible));
      boton.setAttribute('aria-label', visible ? 'Ocultar contraseña' : 'Mostrar contraseña');
      campo.focus();
    });
  });
})();

/* Medidor de seguridad en los campos de contraseña nueva (autocomplete="new-password").
   Es solo una guía visual; la regla real la valida el servidor (validar_password.py). */
(function () {
  var COMUNES = ['password', 'contraseña', 'contrasena', 'qwerty', 'qwertyuiop', 'asdfghjkl', 'iloveyou',
                 'sweetspot', 'admin123', 'abc12345', 'password1', 'qwerty123', 'mexico123'];
  var SECUENCIAS = ['0123456789', '9876543210', 'abcdefghijklmnopqrstuvwxyz', 'zyxwvutsrqponmlkjihgfedcba',
                    'qwertyuiop', 'asdfghjkl'];
  var NIVELES = [
    { texto: 'Muy débil', clase: 'debil' },
    { texto: 'Débil', clase: 'debil' },
    { texto: 'Aceptable', clase: 'media' },
    { texto: 'Segura', clase: 'segura' },
    { texto: 'Muy segura', clase: 'segura' }
  ];

  function obvia(p) {
    var t = p.toLowerCase(), base = t.replace(/[0-9!.]+$/, '');
    function seq(x) { return new Set(x).size <= 2 || SECUENCIAS.some(function (s) { return s.indexOf(x) !== -1; }); }
    return COMUNES.indexOf(t) !== -1 || COMUNES.indexOf(base) !== -1 || seq(t) || (base.length > 0 && seq(base));
  }

  function puntaje(p) {
    if (p.length < 8 || obvia(p)) return 0;
    var tipos = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/].filter(function (r) { return r.test(p); }).length;
    if (!/[A-Za-zÀ-ÿ]/.test(p) || !/[^A-Za-zÀ-ÿ]/.test(p)) return 1;
    var n = 2;
    if (p.length >= 12) n++;
    if (tipos >= 3) n++;
    return Math.min(n, 4);
  }

  document.querySelectorAll('input[autocomplete="new-password"]').forEach(function (campo) {
    if (campo.id === 'confirmar') return;
    var medidor = document.createElement('div');
    medidor.className = 'medidor';
    medidor.hidden = true;
    medidor.innerHTML = '<div class="medidor__barra"><span></span></div><span class="medidor__texto" aria-live="polite"></span>';
    (campo.closest('.password') || campo).insertAdjacentElement('afterend', medidor);

    campo.addEventListener('input', function () {
      var p = campo.value;
      medidor.hidden = p.length === 0;
      var n = puntaje(p), nivel = NIVELES[n];
      medidor.className = 'medidor medidor--' + nivel.clase;
      medidor.querySelector('.medidor__barra span').style.width = ((n + 1) * 20) + '%';
      medidor.querySelector('.medidor__texto').textContent = p.length < 8 ? 'Faltan ' + (8 - p.length) + ' caracteres' : nivel.texto;
    });
  });
})();
