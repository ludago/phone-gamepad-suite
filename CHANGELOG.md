# Changelog

Todos los cambios importantes del proyecto se documentan en este archivo.

El repositorio reúne dos aplicaciones con versionado independiente. El detalle completo de cada una está en su propio changelog:

- 🏎️ [Changelog de Volante Telemetría](volante-telemetria/CHANGELOG.md)
- 🕹️ [Changelog de Jostick Virtual](jostick-virtual/CHANGELOG.md)

---

## [Sin publicar]

### Repositorio
- Unificación de los dos programas en un solo repositorio.
- README principal con descripción, capturas, instalación, seguridad, roadmap y guía de colaboración.
- Licencia MIT unificada, código de conducta, política de seguridad y plantillas de issues/PR.
- Integración continua con GitHub Actions para correr los tests de ambos proyectos en Windows.
- Scripts `Publicar.cmd` y `Actualizar.cmd` para facilitar el flujo con Git.

---

## 🏎️ Volante Telemetría

### 0.1.3 — Dirección en landscape acostado
- Corregido el sentido del volante cuando el celular está acostado en landscape.
- El indicador distingue "Acostado" de "Acostado L".
- Al rotar la pantalla se recentra automáticamente.

### 0.1.2 — Conexión del celular más robusta
- El envío de controles arranca antes de cualquier petición de red.
- Envío de respaldo cada 50 ms independiente de `requestAnimationFrame`.
- Timeout en las peticiones HTTP de la web.

### 0.1.1 — Giroscopio acostado
- El volante por giroscopio funciona con el celular apoyado/acostado.
- Recentrado automático al cambiar de postura.
- Tests de regresión de la matemática del giroscopio.

### 0.1.0 — Fase 1: volante virtual
- App de Windows en bandeja del sistema, sin necesidad de instalar Python.
- Servidor local HTTP (8766) y HTTPS autofirmado (8767).
- Volante para el celular con giroscopio y touch.
- Pedales analógicos, botones de cambio, DRS, freno de mano y pausa.
- Gamepad Xbox 360 virtual mediante ViGEmBus, con fallback a teclado y modo prueba.
- Calibración, dashboard, página de prueba e instalador con driver y firewall.

---

## 🕹️ Jostick Virtual

### 0.1.0 — MVP inicial
- Gamepad Xbox 360 virtual por ViGEmBus.
- Dos sticks analógicos multitáctiles.
- Gatillos LT/RT analógicos y LB/RB.
- ABXY, D-pad, Back/Start/Guide y L3/R3.
- Modo giroscopio opcional para un stick.
- Panel web, configuración, página de prueba, QR e instalador de Windows.
