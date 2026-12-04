(() => {
  "use strict";
  const $ = VT.$;
  const clamp = VT.clamp;

  const connEl = $("#conn");
  const latencyEl = $("#latency");
  const gyroPill = $("#gyro-pill");
  const hintEl = $("#hint");

  const state = {
    lx: 0, ly: 0, rx: 0, ry: 0, lt: 0, rt: 0,
    buttons: Object.create(null),
    seq: 0,
    lastSentAt: 0,
    lastSignature: "",
    gyroEnabled: localStorage.getItem("jv_gyro") === "1",
    gyroTarget: localStorage.getItem("jv_gyro_target") || "right",
    gyroActive: false,
    gyroPermission: "unknown",
    gyroListener: false,
    gyroBase: null,
    gyroX: 0, gyroY: 0,
  };

  const stickEls = {
    left: { area: $("#stick-left"), knob: $("#left-knob"), val: $("#left-val"), pointer: null, cx: 0, cy: 0, max: 1, active: false },
    right:{ area: $("#stick-right"), knob: $("#right-knob"), val: $("#right-val"), pointer: null, cx: 0, cy: 0, max: 1, active: false },
  };
  const triggerEls = {
    lt: { area: $("#lt-trigger"), fill: $("#lt-fill"), val: $("#lt-val"), pointer: null },
    rt: { area: $("#rt-trigger"), fill: $("#rt-fill"), val: $("#rt-val"), pointer: null },
  };

  function setStatus(status) {
    if (status === "open") VT.setStatus(connEl, "Conectado", "ok");
    else if (status === "connecting") VT.setStatus(connEl, "Conectando…", "warn");
    else VT.setStatus(connEl, "Reconectando…", "bad");
  }

  function updateDebug() {
    $("#dbg-lx").textContent = state.lx.toFixed(2);
    $("#dbg-ly").textContent = state.ly.toFixed(2);
    $("#dbg-rx").textContent = state.rx.toFixed(2);
    $("#dbg-ry").textContent = state.ry.toFixed(2);
    stickEls.left.val.textContent = `${state.lx.toFixed(2)}, ${state.ly.toFixed(2)}`;
    stickEls.right.val.textContent = `${state.rx.toFixed(2)}, ${state.ry.toFixed(2)}`;
  }

  function setKnob(knob, x, y) {
    knob.style.transform = `translate(calc(-50% + ${(x * 35).toFixed(2)}%), calc(-50% + ${(y * 35).toFixed(2)}%))`;
  }

  function resetStick(name) {
    const s = stickEls[name];
    s.active = false; s.pointer = null;
    if (name === "left") { if (!(state.gyroEnabled && state.gyroTarget === "left")) { state.lx = 0; state.ly = 0; } }
    if (name === "right") { if (!(state.gyroEnabled && state.gyroTarget === "right")) { state.rx = 0; state.ry = 0; } }
    const x = name === "left" ? state.lx : state.rx;
    const y = name === "left" ? state.ly : state.ry;
    setKnob(s.knob, x, y);
  }

  function stickGeom(s) {
    const r = s.area.getBoundingClientRect();
    s.cx = r.left + r.width / 2;
    s.cy = r.top + r.height / 2;
    s.max = Math.max(30, Math.min(r.width, r.height) * 0.32);
  }

  function updateStick(name, clientX, clientY) {
    const s = stickEls[name];
    stickGeom(s);
    let dx = (clientX - s.cx) / s.max;
    let dy = (clientY - s.cy) / s.max;
    const mag = Math.hypot(dx, dy);
    if (mag > 1) { dx /= mag; dy /= mag; }
    dx = clamp(dx, -1, 1); dy = clamp(dy, -1, 1);
    if (name === "left") { state.lx = dx; state.ly = dy; }
    else { state.rx = dx; state.ry = dy; }
    setKnob(s.knob, dx, dy);
  }

  function bindStick(name) {
    const s = stickEls[name];
    s.area.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button")) return;
      if (s.pointer !== null) return;
      s.pointer = e.pointerId; s.active = true;
      try { s.area.setPointerCapture(e.pointerId); } catch (_) {}
      updateStick(name, e.clientX, e.clientY);
      e.preventDefault();
    });
    s.area.addEventListener("pointermove", (e) => {
      if (e.pointerId !== s.pointer) return;
      updateStick(name, e.clientX, e.clientY);
      e.preventDefault();
    });
    const end = (e) => { if (e.pointerId !== s.pointer) return; resetStick(name); e.preventDefault(); };
    s.area.addEventListener("pointerup", end);
    s.area.addEventListener("pointercancel", end);
    s.area.addEventListener("lostpointercapture", end);
  }

  function setTrigger(name, value) {
    value = clamp(value, 0, 1);
    state[name] = value;
    const t = triggerEls[name];
    t.fill.style.height = `${(value * 100).toFixed(1)}%`;
    t.val.textContent = `${Math.round(value * 100)}%`;
  }

  function bindTrigger(name) {
    const t = triggerEls[name];
    const update = (e) => {
      const r = t.area.getBoundingClientRect();
      const v = clamp((r.bottom - e.clientY) / r.height, 0, 1);
      setTrigger(name, v);
    };
    t.area.addEventListener("pointerdown", (e) => {
      if (t.pointer !== null) return;
      t.pointer = e.pointerId;
      try { t.area.setPointerCapture(e.pointerId); } catch (_) {}
      update(e); e.preventDefault();
    });
    t.area.addEventListener("pointermove", (e) => { if (e.pointerId !== t.pointer) return; update(e); e.preventDefault(); });
    const end = (e) => { if (e.pointerId !== t.pointer) return; t.pointer = null; setTrigger(name, 0); e.preventDefault(); };
    t.area.addEventListener("pointerup", end); t.area.addEventListener("pointercancel", end); t.area.addEventListener("lostpointercapture", end);
  }

  const buttonSources = new Map();
  function updateButtonVisual(name, pressed) {
    document.querySelectorAll(`[data-button="${name}"]`).forEach((el) => el.classList.toggle("pressed", pressed));
  }
  function pressButton(name, source) {
    let sources = buttonSources.get(name);
    const was = sources && sources.size > 0;
    if (!sources) { sources = new Set(); buttonSources.set(name, sources); }
    sources.add(source);
    if (!was) { state.buttons[name] = true; updateButtonVisual(name, true); VT.haptic(10); }
  }
  function releaseButton(name, source) {
    const sources = buttonSources.get(name);
    if (!sources) return;
    sources.delete(source);
    if (sources.size === 0) { buttonSources.delete(name); state.buttons[name] = false; updateButtonVisual(name, false); }
  }
  function bindButtons() {
    document.querySelectorAll("[data-button]").forEach((el) => {
      const name = el.dataset.button;
      el.addEventListener("pointerdown", (e) => {
        if (e.pointerType === "mouse" && e.button !== 0) return;
        pressButton(name, `p${e.pointerId}`);
        try { el.setPointerCapture(e.pointerId); } catch (_) {}
        e.preventDefault(); e.stopPropagation();
      });
      const rel = (e) => { releaseButton(name, `p${e.pointerId}`); e.preventDefault(); };
      el.addEventListener("pointerup", rel); el.addEventListener("pointercancel", rel); el.addEventListener("lostpointercapture", rel);
    });
  }

  // Gyro -> stick
  function updateGyroPill() {
    gyroPill.textContent = state.gyroEnabled ? `Gyro: ${state.gyroTarget} ${state.gyroActive ? "ON" : "..."}` : "Gyro: off";
    gyroPill.className = "pill " + (state.gyroEnabled ? (state.gyroActive ? "ok" : "warn") : "");
  }

  function onOrientation(e) {
    if (e.beta == null || e.gamma == null) return;
    if (!state.gyroActive) { state.gyroActive = true; updateGyroPill(); }
    const sens = 1.0;
    // gamma: izquierda/derecha, beta: adelante/atrás. Ajuste simple para uso acostado/landscape.
    let gx = clamp(e.gamma / 35, -1, 1) * sens;
    let gy = clamp((e.beta - 45) / 35, -1, 1) * sens;
    // si está en landscape acostado, la lectura se siente mejor invertida en X según orientación
    const angle = (screen.orientation && screen.orientation.angle) || window.orientation || 0;
    if (Math.abs(angle - 90) < 30) { const t = gx; gx = gy; gy = -t; }
    if (Math.abs(angle - 270) < 30) { const t = gx; gx = -gy; gy = t; }
    state.gyroX = clamp(gx, -1, 1); state.gyroY = clamp(gy, -1, 1);
    if (state.gyroEnabled) {
      if (state.gyroTarget === "right" && !stickEls.right.active) { state.rx = state.gyroX; state.ry = state.gyroY; setKnob(stickEls.right.knob, state.rx, state.ry); }
      if (state.gyroTarget === "left" && !stickEls.left.active) { state.lx = state.gyroX; state.ly = state.gyroY; setKnob(stickEls.left.knob, state.lx, state.ly); }
    }
  }

  async function enableGyro() {
    if (!window.isSecureContext) { VT.toast("Gyro requiere HTTPS", "bad"); return false; }
    if (typeof DeviceOrientationEvent === "undefined") { VT.toast("Giroscopio no disponible", "bad"); return false; }
    if (typeof DeviceOrientationEvent.requestPermission === "function") {
      try {
        const res = await DeviceOrientationEvent.requestPermission();
        if (res !== "granted") { VT.toast("Permiso de giroscopio denegado", "bad"); return false; }
      } catch (_) { VT.toast("No se pudo activar giroscopio", "bad"); return false; }
    }
    if (!state.gyroListener) { window.addEventListener("deviceorientation", onOrientation, true); state.gyroListener = true; }
    state.gyroEnabled = true;
    localStorage.setItem("jv_gyro", "1");
    updateGyroPill();
    VT.toast("Giroscopio activado para stick " + state.gyroTarget, "ok");
    return true;
  }

  function disableGyro() {
    state.gyroEnabled = false; state.gyroActive = false; state.gyroX = 0; state.gyroY = 0;
    localStorage.setItem("jv_gyro", "0");
    if (state.gyroTarget === "right" && !stickEls.right.active) { state.rx = 0; state.ry = 0; setKnob(stickEls.right.knob, 0, 0); }
    if (state.gyroTarget === "left" && !stickEls.left.active) { state.lx = 0; state.ly = 0; setKnob(stickEls.left.knob, 0, 0); }
    updateGyroPill();
  }

  $("#btn-gyro").addEventListener("click", async () => {
    if (state.gyroEnabled) disableGyro(); else await enableGyro();
  });

  // Socket
  const socket = VT.connect(`/ws/control?client=${encodeURIComponent(VT.clientId())}`, {
    onStatus: setStatus,
    onLatency: (ms) => { latencyEl.classList.remove("hidden"); latencyEl.textContent = `${Math.round(ms)} ms`; latencyEl.className = "pill " + (ms < 80 ? "ok" : ms < 180 ? "warn" : "bad"); },
    onMessage: (data) => {
      if (data && data.t === "hello") {
        if (data.config && data.config.gyro) {
          if (data.config.gyro.target) state.gyroTarget = data.config.gyro.target;
        }
        updateGyroPill();
      }
    },
  });

  function activeButtons() { return Object.keys(state.buttons).filter((k) => state.buttons[k]).sort(); }
  function round4(v) { return Math.round(v * 10000) / 10000; }
  function sendState() {
    const buttons = activeButtons();
    const signature = [state.lx, state.ly, state.rx, state.ry, state.lt, state.rt].map((v) => v.toFixed(4)).join("|") + "|" + buttons.join(",");
    const now = performance.now();
    if (now - state.lastSentAt < 80 && signature === state.lastSignature) return;
    state.seq += 1;
    const ok = socket.send({ t: "control", seq: state.seq, lx: round4(state.lx), ly: round4(state.ly), rx: round4(state.rx), ry: round4(state.ry), lt: round4(state.lt), rt: round4(state.rt), buttons });
    if (ok) { state.lastSentAt = now; state.lastSignature = signature; }
  }

  setInterval(sendState, 50);
  function frame() { updateDebug(); sendState(); requestAnimationFrame(frame); }

  VT.setupFullscreen($("#btn-fullscreen"));
  document.addEventListener("pointerdown", () => VT.requestWakeLock(), { passive: true });

  bindStick("left"); bindStick("right");
  bindTrigger("lt"); bindTrigger("rt");
  bindButtons();
  updateGyroPill();
  resetStick("left"); resetStick("right"); setTrigger("lt", 0); setTrigger("rt", 0);
  requestAnimationFrame(frame);

  if (!window.isSecureContext) hintEl.textContent = "Para giroscopio/wake lock usá HTTPS. Los sticks táctiles funcionan igual por HTTP.";
})();
