# 🔐 Política de seguridad

## Versiones soportadas

Recibimos reportes de seguridad para la versión más reciente de cada programa.

| Programa | Versión soportada |
|---|---|
| Volante Telemetría | 0.1.x |
| Jostick Virtual | 0.1.x |

---

## ⚠️ Modelo de seguridad

Antes de reportar, tené en cuenta cómo está diseñado el proyecto:

- Las apps escuchan **solo en la red local** (LAN). **No deben exponerse a Internet.**
- **No hay autenticación:** cualquier dispositivo en la misma red Wi-Fi puede conectarse mientras la app esté abierta.
- El certificado **HTTPS es autofirmado** y se genera en el primer arranque.
- La app puede inyectar entradas de teclado o crear un mando virtual; eso es parte de su función.
- No se envía telemetría ni datos a terceros.

Estas características son conocidas y **no se consideran vulnerabilidades por sí mismas**. Si encontrás una forma de:

- Ejecutar código arbitrario,
- Escalar privilegios,
- Salir de la red local,
- Leer o escribir archivos fuera de las carpetas de datos,
- Eludir el cierre solo desde la PC,
- O cualquier impacto que vaya más allá del modelo anterior,

entonces sí es un problema de seguridad que queremos conocer.

---

## 📣 Cómo reportar una vulnerabilidad

**Por favor, no abras un issue público** con detalles explotables.

Usá una de estas vías:

1. **GitHub Security Advisories** (preferido): andá a la pestaña **Security** del repositorio → **Report a vulnerability**.
2. Si no está disponible, contactá al mantenedor por GitHub de forma privada.

Incluí:

- Descripción del problema y su impacto.
- Pasos para reproducirlo.
- Versión afectada y sistema operativo.
- Prueba de concepto o logs (sin datos sensibles).
- Si querés, una propuesta de solución.

---

## ⏱️ Qué esperar

- Confirmación de recepción en un plazo razonable.
- Evaluación del impacto y coordinación de la divulgación.
- Crédito en el aviso de seguridad si así lo deseás.

Gracias por ayudar a mantener el proyecto seguro.
