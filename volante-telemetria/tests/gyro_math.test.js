"use strict";

const assert = require("node:assert/strict");
const path = require("node:path");
const gyro = require(path.join(__dirname, "..", "web", "static", "gyro_math.js"));

const DEG = gyro.DEG;
const q = (a, b, g) => gyro.quatFromEuler(a, b, g);
const deg = (rad) => rad / DEG;

function near(actual, expected, tolerance = 0.2) {
  assert.ok(
    Math.abs(actual - expected) <= tolerance,
    `esperado ${expected}°, obtenido ${actual.toFixed(2)}°`
  );
}

// Vertical: se conserva el comportamiento original (giro alrededor de Z).
{
  const center = q(10, 90, 0);
  const rightTurn = gyro.quatMul(center, {
    x: 0,
    y: 0,
    z: Math.sin(-15 * DEG),
    w: Math.cos(-15 * DEG),
  });
  near(deg(gyro.steerAngle(center, rightTurn, 90, false)), -30);
}

// Acostado boca arriba: girar el celular en el plano invierte el signo
// respecto del modo vertical (la normal de la pantalla apunta al cielo).
{
  const center = q(10, 0, 0);
  near(deg(gyro.steerAngle(center, q(40, 0, 0), 0, true)), -30);
}

// Acostado boca arriba: inclinar hacia la derecha (gamma > 0) también
// debe generar dirección hacia la derecha.
{
  const center = q(10, 0, 0);
  const angle = gyro.steerAngle(center, q(10, 0, 20), 0, true);
  near(deg(angle), -20);
  const raw = gyro.clamp(-angle / (45 * DEG), -1, 1);
  assert.ok(raw > 0, "la inclinación derecha debe dar dirección positiva");
}

// Acostado boca abajo: el giro en el plano recupera el signo del modo vertical.
{
  const center = q(10, 180, 0);
  near(deg(gyro.steerAngle(center, q(40, 180, 0), 180, true)), -30);
}

// Landscape acostado: el signo se invierte respecto de portrait para que
// girar el celular a la derecha siga girando el auto a la derecha.
{
  const center = q(10, 0, 0);
  const portrait = gyro.steerAngle(center, q(40, 0, 0), 0, true, 0);
  const landscape = gyro.steerAngle(center, q(40, 0, 0), 0, true, 90);
  assert.ok(portrait < 0, "portrait: giro en el plano debe dar dirección derecha");
  assert.ok(landscape > 0, "landscape: mismo giro debe conservar la dirección");
  near(deg(landscape), -deg(portrait));
  assert.equal(gyro.isLandscape(90), true);
  assert.equal(gyro.isLandscape(270), true);
  assert.equal(gyro.isLandscape(0), false);
}

// Detección de postura con histéresis.
{
  assert.equal(gyro.isFlat(0, false), true);
  assert.equal(gyro.isFlat(44, false), true);
  assert.equal(gyro.isFlat(50, false), false);
  assert.equal(gyro.isFlat(55, true), true);
  assert.equal(gyro.isFlat(65, true), false);
  assert.equal(gyro.isFlat(179, false), true);
  assert.equal(gyro.isFlat(90, false), false);
}

// Sin centro calibrado no hay salida.
assert.equal(gyro.steerAngle(null, q(10, 0, 0), 0, true), 0);

console.log("gyro_math: OK");
