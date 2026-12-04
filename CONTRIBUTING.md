# 🤝 Cómo colaborar

¡Gracias por querer mejorar **Phone Gamepad Suite**! Toda ayuda cuenta: código, documentación, traducciones, capturas, pruebas en distintos juegos o simplemente compartir el proyecto.

Este documento explica cómo proponer cambios y qué esperamos de un Pull Request.

---

## 📚 Antes de empezar

1. Leé el [`README.md`](README.md) y el [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
2. Buscá en los [issues](../../issues) si tu idea o problema ya existe.
3. Si vas a trabajar en algo grande, **abrí un issue primero** para acordar el enfoque y evitar trabajo duplicado.

---

## 🐛 Reportar un bug

Usá la [plantilla de bug](../../issues/new?template=bug_report.yml) e incluí:

- **Qué esperabas** que pasara y **qué pasó** realmente.
- **Pasos para reproducirlo** (numerados).
- **Versión** del programa y de Windows.
- Si es el volante o el joystick.
- **Logs**: `%LOCALAPPDATA%\VolanteTelemetria\logs\` o `%LOCALAPPDATA%\JostickVirtual\logs\`.
- Capturas o video si aplica.

> ⚠️ Para problemas de **seguridad**, no abras un issue público: seguí [`SECURITY.md`](SECURITY.md).

---

## 💡 Proponer una función

Usá la [plantilla de feature](../../issues/new?template=feature_request.yml) y contá:

- El problema que querés resolver.
- Cómo imaginarías la solución.
- Alternativas que consideraste.
- A quién beneficiaría (sim racing, juegos casuales, etc.).

---

## 🔧 Entorno de desarrollo

### Requisitos

- Windows 10/11 64-bit
- Python 3.12+
- Git
- Opcional: [Inno Setup 6](https://jrsoftware.org/isinfo.php) para generar instaladores
- Opcional: ViGEmBus instalado para probar con el mando real

### Preparar el proyecto

```powershell
git clone https://github.com/__OWNER__/phone-gamepad-suite.git
cd phone-gamepad-suite/volante-telemetria

python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python run.py
```

Para el joystick, repetí el proceso en `jostick-virtual/`.

### Tests

Antes de abrir un PR, asegurate de que pasen **todos** los tests de **ambos** proyectos:

```powershell
cd volante-telemetria
.\.venv\Scripts\python -m pytest -q

cd ..\jostick-virtual
.\.venv\Scripts\python -m pytest -q
```

La integración continua (GitHub Actions) corre lo mismo en Windows con cada push y PR.

### Compilar

```powershell
.\build.ps1
```

---

## 🧭 Estilo de código

- **Python:** seguí el estilo existente, usá `from __future__ import annotations`, type hints cuando aporten claridad y docstrings cortos en español.
- **JavaScript / HTML / CSS:** mantené el estilo de `web/static/`; sin frameworks nuevos salvo que el issue lo justifique.
- **Commits:** mensajes claros y en imperativo. Recomendamos [Conventional Commits](https://www.conventionalcommits.org/):
  - `feat: agregar vibración al volante`
  - `fix: corregir signo del giroscopio en landscape`
  - `docs: mejorar guía de instalación`
  - `test: cubrir reconexión del WebSocket`
- **Ramas:** `feat/mi-funcion`, `fix/mi-arreglo`, `docs/mi-doc`.

---

## 🚀 Enviar un Pull Request

1. Hacé un **fork** del repositorio.
2. Creá una rama desde `main`:
   ```powershell
   git checkout -b feat/mi-funcion
   ```
3. Hacé tus cambios y agregá o actualizá tests.
4. Verificá que todo pase:
   ```powershell
   .\.venv\Scripts\python -m pytest -q
   ```
5. Actualizá el `CHANGELOG.md` del proyecto correspondiente si el cambio es visible para el usuario.
6. Hacé commit y push a tu fork.
7. Abrí un Pull Request usando la [plantilla](.github/pull_request_template.md).

### Checklist del PR

- [ ] Los tests de ambos proyectos pasan.
- [ ] Agregué tests para la funcionalidad nueva (si aplica).
- [ ] Actualicé la documentación / README si cambió el comportamiento.
- [ ] El cambio es compatible con Windows 10/11.
- [ ] No incluí archivos generados (`build/`, `dist/`, `Output/`, `.venv/`).
- [ ] Describí claramente qué problema resuelve y cómo probarlo.

---

## 🏷️ Buenos primeros issues

Buscá los issues con la etiqueta **`good first issue`**. Son tareas acotadas, bien explicadas y pensadas para quien contribuye por primera vez.

También son muy útiles:

- Capturas y videos de demostración.
- Traducciones del panel (inglés, portugués).
- Pruebas en juegos y placas de red distintas.
- Mejoras de accesibilidad y diseño del volante/joystick.
- Correcciones de ortografía y documentación.

---

## 📄 Licencia de tus aportes

Al enviar un Pull Request aceptás que tu contribución se publique bajo la licencia **MIT** del proyecto (ver [`LICENSE`](LICENSE)).

---

<div align="center">

¡Gracias por hacer que el proyecto crezca! 🎮

</div>
