# Changelog

## 0.1.3 — Dirección en landscape acostado

- Corregido el sentido del volante cuando el celular está acostado en
  landscape: girar a la derecha ahora gira el auto a la derecha.
- El indicador distingue "Acostado" de "Acostado L" (landscape).
- Al rotar la pantalla se recentra automáticamente.

## 0.1.2 — Conexión del celular más robusta

- El envío de controles arranca antes de cualquier petición de red: si
  `/api/network` tarda, el celular igual manda volante y pedales.
- Envío de respaldo cada 50 ms independiente de `requestAnimationFrame`,
  para navegadores que frenan el render en segundo plano.
- Timeout en las peticiones HTTP de la web para evitar cuelgues.

## 0.1.1 — Giroscopio acostado

- El volante por giroscopio funciona también con el celular apoyado/acostado:
  se detecta la postura y se combinan el giro en el plano con la inclinación
  lateral, con el signo correcto según la pantalla esté hacia arriba o abajo.
- Al cambiar entre postura vertical y acostada se recentra automáticamente.
- Indicador de postura ("Vertical" / "Acostado") en la página del volante.
- Tests de regresión de la matemática del giroscopio.

## 0.1.0 — Fase 1: volante virtual

- App de Windows en bandeja del sistema, sin necesidad de instalar Python.
- Servidor local HTTP (8766) y HTTPS autofirmado (8767).
- Volante para el celular con giroscopio y touch.
- Pedales analógicos, botones de cambio, DRS, freno de mano y pausa.
- Gamepad Xbox 360 virtual mediante ViGEmBus, con fallback a teclado y modo prueba.
- Calibración: centro, zona muerta, curva, suavizado e inversión.
- Dashboard de monitor de entrada y página de prueba del gamepad.
- Configuración persistente, QR con la IP real, logs y diagnóstico.
- Instalador Inno Setup con driver, firewall y desinstalador.

### No incluido todavía (Fase 2)

- Telemetría real de los juegos (velocidad, RPM, marcha).
- Adaptadores para F1, Assetto Corsa, ACC, iRacing, Forza, etc.
- Force feedback y app Android nativa.
