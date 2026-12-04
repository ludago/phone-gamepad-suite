<div align="center">

<img src="docs/banner.svg" alt="Phone Gamepad Suite" width="100%">

# 🎮 Phone Gamepad Suite

**Convertí tu celular en un volante y en un joystick para PC, por Wi-Fi.**
Sin cables, sin cuentas y sin instalar nada en el teléfono.

[![CI](https://github.com/ludago/phone-gamepad-suite/actions/workflows/ci.yml/badge.svg)](https://github.com/ludago/phone-gamepad-suite/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/Licencia-MIT-yellow.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Windows](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6.svg?logo=windows&logoColor=white)](#-requisitos)
[![PRs Welcome](https://img.shields.io/badge/PRs-bienvenidos-brightgreen.svg)](CONTRIBUTING.md)

[⬇️ Descargar](../../releases/latest) · [🏎️ Volante](volante-telemetria/README.md) · [🕹️ Joystick](jostick-virtual/README.md) · [🤝 Colaborar](#-colaborar)

</div>

---

> ⭐ **Si el proyecto te resulta útil, dejá una estrella.** Es gratis y ayuda a que más gente lo encuentre. También podés abrir un issue con ideas o enviar un Pull Request: toda ayuda suma.

---

## 📌 ¿Qué es esto?

**Phone Gamepad Suite** reúne dos aplicaciones para Windows que transforman tu celular en un mando de juego, usando únicamente el navegador del teléfono y la red Wi-Fi de tu casa.

La PC crea un **mando Xbox 360 virtual** (gracias a [ViGEmBus](https://github.com/nefarius/ViGEmBus)), y el celular envía los datos por la red local. Para el juego, es como si tuvieras un mando de Xbox conectado por USB. **Nada sale a Internet**: todo viaja entre tu teléfono y tu PC.

| | Problema | Solución |
|---|---|---|
| 🏎️ **Volante Telemetría** | No todos tienen un volante para simuladores | El celular gira con el **giroscopio** o se usa como volante **táctil** |
| 🕹️ **Joystick Virtual** | Los juegos de PC piden mando y el celular no sirve | Dos **sticks analógicos** multitáctiles + gatillos + botones en el navegador |

---

## 📦 Los dos programas

### 🏎️ Volante Telemetría — `v0.1.3`

Tu celular se convierte en un **volante inalámbrico** con pedales, cambios y botones. Pensado para F1, Assetto Corsa y cualquier juego de carreras que acepte gamepad.

| Función | Detalle |
|---|---|
| 🎡 Volante por giroscopio | Funciona con el celular vertical o acostado (landscape) |
| 👆 Volante táctil | Alternativa sin sensores, funciona por HTTP |
| 🦶 Pedales analógicos | Gas y freno con recorrido real (no on/off) |
| 🔧 Calibración | Centro, rango, zona muerta, curva, suavizado e inversión |
| 🔘 Botones | Subir/bajar cambio, DRS, freno de mano y pausa |
| 🖥️ Dashboard | Monitor en vivo de volante, pedales y botones |
| 📱 Dos celulares | Uno como volante y otro como dashboard |
| 🧪 Página de prueba | Verifica el mando y el estado de la red sin abrir el juego |

➡️ **[Documentación completa del volante](volante-telemetria/README.md)**

### 🕹️ Joystick Virtual — `v0.1.0`

Un **gamepad completo** en la pantalla del celular: dos sticks, gatillos, D-pad y todos los botones de un mando Xbox 360.

| Función | Detalle |
|---|---|
| 🕹️ Dos sticks analógicos | Multitáctiles, con precisión continua |
| 🎮 Gatillos | LT/RT analógicos + LB/RB |
| 🔘 Botones | ABXY, D-pad, Back, Start, Guide, L3 y R3 |
| 🌀 Giroscopio opcional | Para controlar un stick inclinando el teléfono (requiere HTTPS) |
| 📷 Panel con QR | Escaneás y el celular se conecta |
| 🧪 Página de prueba | Simulador de celular y diagnóstico de red |
| ⌨️ Fallback | Si ViGEmBus no está, puede simular teclado o modo de prueba |

➡️ **[Documentación completa del joystick](jostick-virtual/README.md)**

### Comparación rápida

| | 🏎️ Volante Telemetría | 🕹️ Joystick Virtual |
|---|---|---|
| Enfoque | Simuladores de carreras | Juegos en general |
| Control principal | Giroscopio / touch | Dos sticks multitáctiles |
| Pedales | Analógicos (gas/freno) | Gatillos LT/RT |
| Puertos | HTTP 8766 · HTTPS 8767 | HTTP 8776 · HTTPS 8777 |
| Versión | 0.1.3 | 0.1.0 |
| Estado | Fase 1 (sin telemetría real todavía) | MVP estable |

---

## 🖼️ Capturas

<div align="center">
  <img src="docs/screenshots/panel-volante.jpg" alt="Panel de Volante Telemetría con IP, código QR y accesos rápidos" width="85%">
  <p><em>Panel en la PC: IP local, código QR y accesos rápidos.</em></p>
</div>

> Las capturas del volante y del joystick en el celular se irán sumando en [`docs/screenshots/`](docs/screenshots/). Si querés colaborar con las tuyas, ¡son bienvenidas!

---

## 🧠 Cómo funciona

```mermaid
flowchart LR
    A["📱 Celular<br/>Navegador (giroscopio / touch)"] -- "Wi-Fi local<br/>HTTP / HTTPS" --> B["💻 App en Windows<br/>Servidor local + panel web"]
    B --> C["🎮 ViGEmBus"]
    C --> D["Xbox 360 Controller<br/>(mando virtual)"]
    D --> E["🏁 Juego"]
    B -. "dashboard y ajustes" .-> A
```

1. La app abre un servidor local y muestra un **código QR** con la IP de la PC.
2. Escaneás el QR con el celular y se abre el panel en el navegador.
3. El celular manda los controles por Wi-Fi.
4. La app los traduce a un **mando Xbox 360 virtual**.
5. El juego lo detecta como un gamepad común.

No hay nube, no hay cuentas y no se envía nada a terceros.

---

## ⬇️ Descargas

Los instaladores están en la sección **[Releases](../../releases/latest)** del repositorio.

| Programa | Instalador | Requiere |
|---|---|---|
| 🏎️ Volante Telemetría | `VolanteTelemetria-Setup.exe` | Windows 10/11 64-bit |
| 🕹️ Joystick Virtual | `JostickVirtual-Setup.exe` | Windows 10/11 64-bit |

El instalador incluye la app, el driver **ViGEmBus** y la regla de firewall para redes privadas.

> **Aviso de Windows SmartScreen:** como los instaladores no están firmados con un certificado comercial, Windows puede mostrar "Windows protegió tu PC". Es normal en proyectos open source: hacé clic en **Más información → Ejecutar de todas formas**. El código es público y podés revisarlo acá mismo.

---

## ✅ Requisitos

- **Windows 10 u 11 de 64 bits.**
- Un **celular** con navegador moderno (Chrome, Edge, Safari, Firefox).
- **La PC y el celular en la misma red Wi-Fi.**
- Red configurada como **privada** en Windows (para que el firewall permita la conexión).
- **ViGEmBus** instalado (el instalador lo hace por vos).
- Para desarrollo: **Python 3.12+** y, opcionalmente, **Inno Setup 6** para generar el instalador.

> ❌ No funciona en macOS ni Linux: ViGEmBus es exclusivo de Windows.
> ❌ No reemplaza un volante con force feedback en competencia.

---

## 🚀 Instalación en 3 pasos

1. **Descargá** `VolanteTelemetria-Setup.exe` o `JostickVirtual-Setup.exe` desde [Releases](../../releases/latest) y ejecutalo.
2. **Abrí la app** desde el menú Inicio. Aparece un ícono en la bandeja del sistema y se abre el panel con un **código QR**.
3. **Escaneá el QR** con el celular (misma Wi-Fi), elegí el modo y jugá. En el juego, seleccioná el mando **Xbox 360 Controller**.

> Si el celular no carga la página: verificá que estén en la misma Wi-Fi, que la red sea **privada** y que el firewall permita la app en los puertos correspondientes.

---

## 🔒 Seguridad y privacidad

- El servidor escucha **solo en la red local**. **No lo expongas a Internet.**
- **No hay autenticación:** cualquiera en tu misma Wi-Fi podría conectarse mientras la app esté abierta.
- **No se envía nada a terceros.** No hay telemetría, ni cuentas, ni nube.
- El certificado **HTTPS es autofirmado** y se genera en el primer arranque (necesario para el giroscopio).
- El cierre de la app solo se permite desde la PC.
- En juegos **online con anti-cheat**, revisá las reglas de cada juego antes de usar un mando virtual.

Para reportar un problema de seguridad, leé [`SECURITY.md`](SECURITY.md). **No abras un issue público** con detalles explotables.

---

## 🗺️ Roadmap

El proyecto está en desarrollo activo. Estas son las próximas metas:

### Volante Telemetría
- [ ] **v0.2.0** — Rediseño visual del volante: 4 estilos, 3 temas, HUD de carrera y vibración.
- [ ] **v0.3.0** — **Telemetría real** de F1 (UDP 20777): velocidad, RPM, marcha, DRS, neumáticos y combustible.
- [ ] **v0.4.0** — Soporte para Assetto Corsa, ACC y más juegos.
- [ ] Force feedback (a largo plazo).

### Joystick Virtual
- [ ] Más perfiles y layouts configurables.
- [ ] Mejoras de latencia y reconexión.
- [ ] Soporte para más botones y combos.

### General
- [ ] App Android nativa (opcional, para reducir latencia).
- [ ] Capturas y videos de demostración.
- [ ] Traducción del panel al inglés y portugués.

> ¿Querés una función? Abrí un [feature request](../../issues/new?template=feature_request.yml) o sumate a la discusión.

---

## 🧑‍💻 Desarrollo

### Estructura del repositorio

```text
phone-gamepad-suite/
├── volante-telemetria/        # 🏎️ App del volante
│   ├── volante_telemetria/    # Servidor, mapeo, gamepad y certificados
│   ├── web/                   # Panel, volante, dashboard y ajustes
│   ├── tools/                 # Simulador, lector XInput y diagnóstico
│   ├── tests/                 # pytest (40 tests)
│   ├── installer.iss          # Instalador Inno Setup
│   └── build.ps1              # Build completo
├── jostick-virtual/           # 🕹️ App del joystick
│   ├── jostick_virtual/       # Servidor, mapeo y gamepad
│   ├── web/                   # Panel, joystick y ajustes
│   ├── tools/                 # Utilidades de diagnóstico
│   ├── tests/                 # pytest
│   ├── installer.iss
│   └── build.ps1
├── docs/                      # Banner, capturas y documentación extra
├── .github/                   # CI, plantillas de issues y PR
└── README.md
```

### Levantar un proyecto en modo desarrollo

```powershell
git clone https://github.com/ludago/phone-gamepad-suite.git
cd phone-gamepad-suite/volante-telemetria

python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python run.py
```

Para el joystick, repetí el proceso en `jostick-virtual/`.

### Tests

```powershell
cd volante-telemetria
.\.venv\Scripts\python -m pytest -q

cd ..\jostick-virtual
.\.venv\Scripts\python -m pytest -q
```

La integración continua corre ambos conjuntos de tests en Windows con cada push y Pull Request.

### Compilar el ejecutable y el instalador

```powershell
cd volante-telemetria   # o jostick-virtual
.\build.ps1
```

Genera `dist\*.exe` y el instalador en `Output\` (requiere Inno Setup 6).

---

## 🤝 Colaborar

¡Toda ayuda es bienvenida! No hace falta ser experto.

### Formas de colaborar

- ⭐ **Dale una estrella** al repo: es la forma más fácil de apoyar.
- 🐛 **Reportá un bug** con la [plantilla de bugs](../../issues/new?template=bug_report.yml).
- 💡 **Proponé una idea** con la [plantilla de features](../../issues/new?template=feature_request.yml).
- 🔧 **Enviá un Pull Request**: correcciones, mejoras, documentación o traducciones.
- 📣 **Compartilo** con quien tenga un simulador o juegue en PC.
- 📸 **Sumá capturas** o videos de demostración.

### Primeros pasos para contribuir

1. Leé [`CONTRIBUTING.md`](CONTRIBUTING.md).
2. Buscá issues con la etiqueta **`good first issue`**.
3. Hacé un fork, creá una rama y abrí un Pull Request.
4. Respetá el [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

> Los PRs que incluyen tests y mantienen la compatibilidad con Windows tienen prioridad.

---

## ❓ Preguntas frecuentes

<details>
<summary><strong>¿Tengo que instalar una app en el celular?</strong></summary>
No. Todo funciona desde el navegador. Escaneás el QR y listo.
</details>

<details>
<summary><strong>¿Funciona sin Internet?</strong></summary>
Sí. Solo necesita que la PC y el celular estén en la misma red Wi-Fi. No usa Internet.
</details>

<details>
<summary><strong>¿Por qué pide permisos de administrador?</strong></summary>
El instalador instala el driver ViGEmBus y agrega una regla de firewall. Es un requisito del sistema, no de la app.
</details>

<details>
<summary><strong>Windows dice que el instalador no es seguro. ¿Es virus?</strong></summary>
No. Es un aviso normal de SmartScreen porque el instalador no está firmado con un certificado comercial. Podés revisar el código y compilarlo vos mismo con <code>build.ps1</code>.
</details>

<details>
<summary><strong>¿Sirve para juegos online?</strong></summary>
Depende del anti-cheat de cada juego. Un mando virtual puede detectarse como dispositivo no permitido. Revisá las reglas del juego antes de usarlo en línea.
</details>

<details>
<summary><strong>¿Por qué se llama "Jostick"?</strong></summary>
Es el nombre con el que nació el proyecto. La palabra correcta en inglés es <em>joystick</em>, pero mantuvimos la marca original.
</details>

<details>
<summary><strong>¿Funciona en Mac o Linux?</strong></summary>
No. ViGEmBus y la emulación de mando Xbox 360 son exclusivos de Windows.
</details>

<details>
<summary><strong>¿Puedo usar los dos programas a la vez?</strong></summary>
Sí, usan puertos distintos (8766/8767 y 8776/8777), pero cada uno crea su propio mando virtual.
</details>

---

## 📄 Licencia

Distribuido bajo licencia **MIT**. Ver [`LICENSE`](LICENSE).

Las marcas F1, Assetto Corsa, Xbox y cualquier otra mencionada pertenecen a sus respectivos dueños. Este proyecto **no está afiliado ni respaldado** por ellos.

---

## 🌍 English summary

**Phone Gamepad Suite** turns your phone into a wireless racing wheel and a full gamepad for Windows PC, using only the phone's browser over local Wi-Fi and a virtual Xbox 360 controller (ViGEmBus).

- **Volante Telemetría** — gyroscope or touch steering wheel with analog pedals, paddle shifts and DRS.
- **Jostick Virtual** — two multitouch analog sticks, triggers, D-pad and ABXY buttons.

No cloud, no accounts, no data leaves your local network. Windows 10/11 only. MIT licensed.

⭐ **If you find it useful, please star the repo and contribute!**

---

<div align="center">

Hecho con ❤️ para la comunidad de simuladores y juegos de PC.

**[⬆️ Volver arriba](#-phone-gamepad-suite)**

</div>
