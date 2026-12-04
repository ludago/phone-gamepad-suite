# 🏎️ Volante Telemetría

[![Versión](https://img.shields.io/badge/versi%C3%B3n-0.1.3-blue.svg)](CHANGELOG.md)
[![Tests](https://img.shields.io/badge/tests-40%20passing-brightgreen.svg)](tests/)
[![Licencia](https://img.shields.io/badge/licencia-MIT-yellow.svg)](../LICENSE)

**Tu celular funciona como volante inalámbrico para el PC.** La app convierte los movimientos del teléfono en un mando **Xbox 360 virtual**, así que sirve para F1 2018, Assetto Corsa y casi cualquier juego de carreras que acepte gamepad.

> **Estado actual: Fase 1 (volante).** La telemetría real (velocidad, RPM, marcha) llega en la Fase 2. Hoy el dashboard muestra los controles que manda el celular, no los datos del juego.

[⬅️ Volver al proyecto principal](../README.md) · [⭐ Dar una estrella](../../stargazers) · [🤝 Colaborar](../CONTRIBUTING.md)

---

## ✨ Qué incluye

- Instalador de Windows que **no pide instalar Python**.
- App en la **bandeja del sistema** con IP y código QR.
- Volante por **giroscopio** (HTTPS) o por **touch** (HTTP).
- **Gas y freno analógicos**, botones de cambio, DRS, freno de mano y pausa.
- **Calibración** de centro, rango, zona muerta, curva, suavizado e inversión.
- Gamepad **Xbox 360 virtual** (ViGEmBus), con fallback a teclado.
- **Dashboard** de monitor de entrada y **página de prueba** del gamepad.
- **Dos celulares a la vez**: uno de volante y otro de dashboard.
- Logs, diagnóstico y configuración persistente.

---

## 🎮 Compatibilidad

| Uso | Estado |
|---|---|
| Volante en juegos con gamepad / XInput | ✅ Funcional |
| F1 2018 con mando Xbox 360 | ✅ Funcional (falta prueba en pista) |
| Assetto Corsa, ACC, iRacing, Forza, rFactor 2, AMS2, BeamNG | 🟡 Deberían funcionar como mando; sin prueba |
| Dashboard con datos reales del juego | ⏳ **Fase 2, todavía no** |
| Force feedback | ❌ No disponible |
| Juegos online con anti-cheat | ⚠️ Revisá las reglas de cada juego |

La latencia típica por Wi-Fi es de **10 a 30 ms**. Está pensado para jugar cómodo y para arcades; no reemplaza un volante con force feedback en competencia.

---

## 🚀 Instalación en 3 pasos

1. Descargá y ejecutá **`VolanteTelemetria-Setup.exe`** desde la sección [Releases](../../releases/latest).
   El instalador instala la app, el driver **ViGEmBus** y la regla de firewall en redes privadas.
2. Abrí **Volante Telemetría** desde el menú Inicio. Aparece un ícono en la bandeja y se abre el panel con un **QR**.
3. Escaneá el QR con el celular (misma Wi-Fi que la PC), elegí **Volante** y calibrá.
   En el juego, elegí el mando **Xbox 360 Controller**.

> Si el celular no carga la página: confirmá que está en la misma Wi-Fi, que la red sea **privada** y que el firewall permita la app en los puertos **8766** y **8767**.

---

## 🕹️ Uso

### En el celular

- **Giroscopio:** incliná el teléfono como un volante. Necesita **HTTPS**; la primera vez aceptá la advertencia del certificado autofirmado.
- **Touch:** arrastrá el volante en pantalla. Funciona por **HTTP**, sin certificado.
- Pedales a los lados, botones de cambio y DRS abajo.
- `Z` centra el volante, `T` abre la calibración y `G` cambia entre giroscopio y touch.
- La calibración se guarda en el celular.

### En la PC

- **Panel:** QR, IP y accesos rápidos.
- **Dashboard:** monitor en vivo de volante, pedales y botones.
- **Configuración:** puertos, backend, zona muerta, curva, suavizado e inversión.
- **Prueba:** estado del gamepad, simulador de celular, red, checklist y logs.

### Verificar el gamepad sin abrir el juego

1. Abrí la página **Prueba** (`/test`) y mové los controles.
2. Presioná `Win + R`, escribí `joy.cpl` y abrí **Propiedades**.
3. Mové el eje X y los gatillos: deben aparecer en el **Xbox 360 Controller**.

También podés leer el mando por XInput:

```powershell
.venv\Scripts\python.exe tools\read_xinput.py
```

---

## 🔒 Seguridad y privacidad

- El servidor escucha en la **red local**. **No lo expongas a Internet.**
- **No hay autenticación:** cualquiera en la misma Wi-Fi puede conectarse.
- **No se envía nada a terceros**; todo queda entre el celular y la PC.
- El certificado **HTTPS es autofirmado** y se genera en el primer arranque.
- El cierre de la app solo se permite desde la propia PC.

Para reportar problemas de seguridad, leé [`SECURITY.md`](../SECURITY.md).

---

## 🩺 Solución de problemas

| Síntoma | Solución |
|---|---|
| El celular no encuentra la IP | Usá la IP que muestra el panel, no `localhost`. Misma Wi-Fi, sin VPN. |
| No conecta | Firewall de Windows, red privada, puertos 8766/8767 libres. |
| El giroscopio no responde | Abrí la URL **HTTPS** y aceptá el certificado. Si falla, usá touch. |
| La pantalla se apaga | Con HTTPS se activa el wake lock; si no, activá "mantener despierto" en Android. |
| El juego no ve el mando | Instalá ViGEmBus y elegí "Xbox 360 Controller" en el juego. |
| El volante tiembla | Subí la zona muerta o el suavizado en Configuración. |
| El volante va al revés | Activá "Invertir dirección". |
| El mando aparece en modo prueba | El backend `auto` no encontró ViGEm ni teclado; revisá el diagnóstico. |

Para un informe completo:

```powershell
.venv\Scripts\python.exe tools\diagnose.py
```

Para simular un celular sin teléfono:

```powershell
.venv\Scripts\python.exe tools\fake_phone.py --pattern sweep --seconds 10
```

---

## 🧑‍💻 Desarrollo y compilación

Requiere **Python 3.12**, **ViGEmBus** e **Inno Setup** (opcional, para el instalador).

```powershell
# Crear entorno e instalar dependencias
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt

# Arrancar en modo desarrollo
.\.venv\Scripts\python run.py
# o
.\run_dev.bat
```

Tests:

```powershell
.\.venv\Scripts\python -m pytest -q
```

Build completo (tests + icono + `.exe` + instalador):

```powershell
.\build.ps1
```

Genera `dist\VolanteTelemetria.exe` y el instalador en `Output\`.

### Estructura

```text
volante-telemetria/
├── volante_telemetria/   # servidor, mapeo, gamepad, certificados
├── web/                  # panel, volante, dashboard, ajustes y prueba
├── tools/                # simulador, lector XInput, diagnóstico, icono
├── tests/                # pytest (40 tests)
├── installer.iss         # instalador Inno Setup
├── build.ps1             # build completo
└── run.py                # punto de entrada
```

---

## 🗺️ Roadmap

- [ ] **v0.2.0** — Rediseño visual del volante: 4 estilos, 3 temas, HUD y vibración.
- [ ] **v0.3.0** — Telemetría real de F1 por UDP: velocidad, RPM, marcha, DRS, neumáticos y combustible.
- [ ] **v0.4.0** — Soporte para Assetto Corsa, ACC y más juegos.
- [ ] Force feedback (largo plazo).

¿Querés una función? Abrí un [feature request](../../issues/new?template=feature_request.yml).

---

## 📄 Licencia

MIT. Ver [`LICENSE`](../LICENSE). Marcas de terceros (F1, Assetto Corsa, Xbox) pertenecen a sus dueños; este proyecto no está afiliado a ellos.

---

<div align="center">

⭐ **Si te sirvió, dejá una estrella en el [repositorio principal](../README.md).** Ayuda a que más gente lo encuentre.

</div>
