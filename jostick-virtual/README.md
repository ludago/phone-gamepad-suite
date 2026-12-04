# 🕹️ Jostick Virtual

[![Versión](https://img.shields.io/badge/versi%C3%B3n-0.1.0-blue.svg)](CHANGELOG.md)
[![Licencia](https://img.shields.io/badge/licencia-MIT-yellow.svg)](../LICENSE)

**Gamepad virtual para PC controlado desde el celular por Wi-Fi.** Crea un mando **Xbox 360 virtual** (ViGEmBus) con dos palancas analógicas, gatillos, D-pad y botones estándar.

> El nombre nació como "Jostick"; la palabra correcta en inglés es *joystick*, pero mantuvimos la marca original.

[⬅️ Volver al proyecto principal](../README.md) · [⭐ Dar una estrella](../../stargazers) · [🤝 Colaborar](../CONTRIBUTING.md)

---

## ✨ Qué incluye

- **2 sticks analógicos** táctiles (multitouch).
- **Gatillos analógicos** LT/RT y botones LB/RB.
- **ABXY**, **D-pad**, Back, Start, Guide, L3/R3.
- **Modo giroscopio** opcional para controlar un stick (requiere HTTPS).
- Panel web con **QR**, configuración y página de prueba.
- Backend **ViGEmBus** (Xbox 360 virtual) con fallback a teclado/mock.
- Instalador de Windows que no pide instalar Python.

---

## 🚀 Instalación en 3 pasos

1. Descargá y ejecutá **`JostickVirtual-Setup.exe`** desde la sección [Releases](../../releases/latest).
2. Abrí **Jostick Virtual** desde el menú Inicio. Aparece un ícono en la bandeja y se abre el panel con un **QR**.
3. Escaneá el QR con el celular (misma Wi-Fi) y usá el mando. En el juego, elegí el mando **Xbox 360 Controller**.

> Si el celular no carga la página: confirmá que está en la misma Wi-Fi, que la red sea **privada** y que el firewall permita los puertos **8776** y **8777**.

---

## 🕹️ Uso

### En el celular

- Dos sticks analógicos multitáctiles.
- Gatillos LT/RT analógicos y LB/RB.
- Botones ABXY, D-pad, Back, Start, Guide y L3/R3.
- Modo giroscopio opcional: incliná el teléfono para controlar un stick. Necesita **HTTPS**; aceptá el certificado autofirmado la primera vez.

### En la PC

- **Panel:** QR, IP y accesos rápidos.
- **Configuración:** puertos, backend y ajustes.
- **Prueba:** estado del gamepad, simulador de celular, red y logs.

### Verificar el gamepad

1. Abrí la página **Prueba** (`/test`) y mové los sticks y botones.
2. Presioná `Win + R`, escribí `joy.cpl` y abrí **Propiedades**.
3. Mové los ejes y gatillos: deben responder en el **Xbox 360 Controller**.

También podés leer el mando por XInput:

```powershell
.venv\Scripts\python.exe tools\read_xinput.py
```

---

## 🔒 Seguridad y privacidad

- El servidor escucha en la **red local**. **No lo expongas a Internet.**
- **No hay autenticación:** cualquiera en la misma Wi-Fi puede conectarse.
- **No se envía nada a terceros.**
- El certificado **HTTPS es autofirmado**.
- El cierre de la app solo se permite desde la propia PC.

Para reportar problemas de seguridad, leé [`SECURITY.md`](../SECURITY.md).

---

## 🩺 Solución de problemas

| Síntoma | Solución |
|---|---|
| El celular no encuentra la IP | Usá la IP que muestra el panel, no `localhost`. Misma Wi-Fi, sin VPN. |
| No conecta | Firewall de Windows, red privada, puertos 8776/8777 libres. |
| El giroscopio no responde | Abrí la URL **HTTPS** y aceptá el certificado. |
| El juego no ve el mando | Instalá ViGEmBus y elegí "Xbox 360 Controller" en el juego. |
| Los sticks se mueven solos | Soltá y volvé a tocar el centro del stick; revisá la calibración. |

Para un informe completo:

```powershell
.venv\Scripts\python.exe tools\diagnose.py
```

Para simular un celular sin teléfono:

```powershell
.venv\Scripts\python.exe tools\fake_phone.py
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

Genera `dist\JostickVirtual.exe` y el instalador en `Output\`.

### Estructura

```text
jostick-virtual/
├── jostick_virtual/      # servidor, mapeo, gamepad y certificados
├── web/                  # panel, joystick, ajustes y prueba
├── tools/                # simulador, lector XInput, diagnóstico
├── tests/                # pytest
├── installer.iss         # instalador Inno Setup
├── build.ps1             # build completo
└── run.py                # punto de entrada
```

---

## 🗺️ Roadmap

- [ ] Perfiles y layouts configurables.
- [ ] Mejoras de latencia y reconexión.
- [ ] Soporte para más botones y combos.
- [ ] Traducción del panel al inglés y portugués.

¿Querés una función? Abrí un [feature request](../../issues/new?template=feature_request.yml).

---

## 📄 Licencia

MIT. Ver [`LICENSE`](../LICENSE). Xbox y otras marcas pertenecen a sus dueños; este proyecto no está afiliado a ellos.

---

<div align="center">

⭐ **Si te sirvió, dejá una estrella en el [repositorio principal](../README.md).** Ayuda a que más gente lo encuentre.

</div>
