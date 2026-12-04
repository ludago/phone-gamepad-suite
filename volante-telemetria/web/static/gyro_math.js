// Matemática del giroscopio, sin dependencias del DOM (testeable con Node).
// Convención: el ángulo devuelto alimenta `raw = -angle / range`, igual que
// en la versión original. Ángulo negativo => giro a la derecha.
(function (global) {
  "use strict";

  const DEG = Math.PI / 180;

  function clamp(value, low, high) {
    return Math.min(high, Math.max(low, value));
  }

  function normalizeAngle(angle) {
    while (angle > Math.PI) angle -= Math.PI * 2;
    while (angle < -Math.PI) angle += Math.PI * 2;
    return angle;
  }

  // Cuaternión Z-X'-Y'' según la especificación de DeviceOrientationEvent.
  function quatFromEuler(alpha, beta, gamma) {
    const a = alpha * DEG * 0.5;
    const b = beta * DEG * 0.5;
    const g = gamma * DEG * 0.5;
    const ca = Math.cos(a);
    const sa = Math.sin(a);
    const cb = Math.cos(b);
    const sb = Math.sin(b);
    const cg = Math.cos(g);
    const sg = Math.sin(g);
    return {
      x: ca * sb * cg - sa * cb * sg,
      y: ca * cb * sg + sa * sb * cg,
      z: ca * sb * sg + sa * cb * cg,
      w: ca * cb * cg - sa * sb * sg,
    };
  }

  function quatConj(q) {
    return { x: -q.x, y: -q.y, z: -q.z, w: q.w };
  }

  function quatMul(a, b) {
    return {
      x: a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
      y: a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
      z: a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
      w: a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z,
    };
  }

  // Distancia al plano (beta = 0 pantalla arriba, beta = ±180 pantalla abajo).
  // Devuelve 0..90.
  function flatness(beta) {
    const b = Math.abs(beta);
    return Math.min(b, Math.abs(180 - b));
  }

  // Con histéresis para no cambiar de modo por ruido alrededor del umbral.
  function isFlat(beta, previousFlat) {
    const distance = flatness(beta);
    return previousFlat ? distance < 60 : distance < 45;
  }

  function isFaceDown(beta) {
    const b = ((beta % 360) + 360) % 360;
    return b > 90 && b < 270;
  }

  // 90 / 270 => landscape (según screen.orientation.angle o window.orientation).
  function isLandscape(screenAngle) {
    const a = ((Number(screenAngle) || 0) % 360 + 360) % 360;
    return Math.abs(a - 90) < 30 || Math.abs(a - 270) < 30;
  }

  /**
   * Ángulo de dirección en radianes.
   * - Vertical: giro alrededor de la normal de la pantalla (comportamiento original).
   * - Acostado: se suman el giro en el plano y la inclinación lateral
   *   (para que funcione tanto si gira el celular como si lo inclina).
   */
  function steerAngle(centerQuat, quat, beta, previousFlat, screenAngle) {
    if (!centerQuat || !quat) return 0;

    const rel = quatMul(quatConj(centerQuat), quat);
    const twist = normalizeAngle(2 * Math.atan2(rel.z, rel.w));

    if (!isFlat(beta, previousFlat)) return twist;

    // Inclinación lateral: rotación alrededor del eje Y del celular
    // (eje "arriba-abajo" de la pantalla).
    const tilt = normalizeAngle(2 * Math.atan2(rel.y, rel.w));

    // Con la pantalla hacia arriba, ambos gestos tienen el signo opuesto al
    // modo vertical (la normal de la pantalla pasa a apuntar al cielo).
    // Boca abajo el giro en el plano vuelve a cambiar de signo.
    let angle = isFaceDown(beta) ? twist - tilt : -(twist + tilt);

    // En landscape acostado el sentido percibido del giro se invierte
    // respecto de portrait, así que se corrige acá.
    if (isLandscape(screenAngle)) angle = -angle;
    return angle;
  }

  const api = {
    DEG: DEG,
    clamp: clamp,
    normalizeAngle: normalizeAngle,
    quatFromEuler: quatFromEuler,
    quatConj: quatConj,
    quatMul: quatMul,
    flatness: flatness,
    isFlat: isFlat,
    isFaceDown: isFaceDown,
    isLandscape: isLandscape,
    steerAngle: steerAngle,
  };

  global.VTGyro = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
