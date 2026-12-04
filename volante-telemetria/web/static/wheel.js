(() => {
  "use strict";

  const $ = VT.$;
  const DEG = Math.PI / 180;
  const clamp = VT.clamp;

  // ------------------------------------------------------------------
  // Elementos
  // ------------------------------------------------------------------
  const connEl = $("#conn");
  const latencyEl = $("#latency");
  const modePill = $("#mode-pill");
  const orientationPill = $("#orientation-pill");
  const modeBtn = $("#btn-mode");
  const rotor = $("#wheel-rotor");
  const steerReadout = $("#steer-readout");
  const main = $("#wheel-main");
  const hint = $("#hint");
  const hintTitle = $("#hint-title");
  const hintText = $("#hint-text");
  const hintAction = $("#hint-action");
  const hintTouch = $("#hint-touch");
  const calibModal = $("#calib-modal");
  const calibAngle = $("#calib-angle");
  const calibSteer = $("#calib-steer");
  const calibRange = $("#calib-range");
  const calibRangeValue = $("#calib-range-value");
  const calibInvert = $("#calib-invert");

  const pedalEls = {
    brake: {
      root: $("#pedal-brake"),
      fill: $("#pedal-brake .pedal-fill"),
      value: $("#pedal-brake .pedal-value"),
    },
    throttle: {
      root: $("#pedal-throttle"),
      fill: $("#pedal-throttle .pedal-fill"),
      value: $("#pedal-throttle .pedal-value"),
    },
  };

  // ------------------------------------------------------------------
  // Estado
  // ------------------------------------------------------------------
  const savedRange = Number(localStorage.getItem("vt_wheel_range"));
  const settings = {
    mode: localStorage.getItem("vt_wheel_mode") || "gyro",
    range: clamp(Number.isFinite(savedRange) && savedRange ? savedRange : 45, 20, 90),
    invert: localStorage.getItem("vt_wheel_invert") === "1",
  };
  if (settings.mode !== "gyro" && settings.mode !== "touch") settings.mode = "gyro";

  const state = {
    steer: 0,
    throttle: 0,
    brake: 0,
    buttons: Object.create(null),
    seq: 0,
    connected: false,
    latency: null,
    sensorActive: false,
    sensorPermission: "unknown",
    listenerAdded: false,
    sensorStartedAt: 0,
    lastQuat: null,
    centerQuat: null,
    centerAt: 0,
    centerRequested: false,
    gyroAngle: 0,
    gyroSteer: 0,
    lastGyroAt: 0,
    flat: null,
    landscape: false,
    lastBeta: 0,
    touchSteer: 0,
    touchActive: false,
    lastSentAt: 0,
    lastSignature: "",
    helloSeen: false,
    hintKind: "",
    wakeRequested: false,
  };

  function currentScreenAngle() {
    if (screen.orientation && typeof screen.orientation.angle === "number") {
      return screen.orientation.angle;
    }
    if (typeof window.orientation === "number") return window.orientation;
    return 0;
  }

  let network = null;
  let touchPointerId = null;
  let touchStartX = 0;
  let touchStartSteer = 0;
  let touchMaxPx = 180;
  let returnFrom = 0;
  let returnStart = 0;
  let returning = false;

  const keyState = { left: false, right: false, throttle: false, brake: false };
  const buttonSources = new Map(); // nombre -> Set(fuente)
  const pointerButton = new Map(); // pointerId -> nombre

  // ------------------------------------------------------------------
  // Cuaterniones: VTGyro (web/static/gyro_math.js) calcula la dirección
  // tanto parado como acostado; acá solo se consume el resultado.
  // ------------------------------------------------------------------
  const quatFromEuler = VTGyro.quatFromEuler;

  // ------------------------------------------------------------------
  // Modo y avisos
  // ------------------------------------------------------------------
  function updateModeUI() {
    const gyro = settings.mode === "gyro";
    modePill.textContent = gyro ? "Giroscopio" : "Touch";
    modePill.className = "pill " + (gyro ? (state.sensorActive ? "ok" : "warn") : "");
    modeBtn.textContent = gyro ? "G" : "T";
    modeBtn.title = gyro ? "Cambiar a touch" : "Cambiar a giroscopio";
    modeBtn.classList.toggle("active", gyro && state.sensorActive);
    orientationPill.classList.toggle("hidden", !gyro || !state.sensorActive);
    if (gyro && state.sensorActive) {
      orientationPill.textContent = state.flat
        ? state.landscape ? "Acostado L" : "Acostado"
        : state.landscape ? "Vertical L" : "Vertical";
      orientationPill.className = "pill " + (state.flat ? "" : "ok");
    }
  }

  function hideHint() {
    hint.classList.add("hidden");
    state.hintKind = "";
  }

  function showHint(kind) {
    state.hintKind = kind;
    hint.classList.remove("hidden");
    hintAction.classList.remove("hidden");
    hintTouch.classList.remove("hidden");

    if (kind === "https") {
      hintTitle.textContent = "HTTPS necesario para el giroscopio";
      hintText.textContent =
        "Los sensores y el wake lock solo funcionan en una conexión segura. " +
        "Abrí la versión HTTPS y aceptá el aviso de certificado una vez.";
      hintAction.textContent = network && network.https_url ? "Abrir HTTPS" : "Ver opciones";
    } else if (kind === "permission") {
      hintTitle.textContent = "Activar giroscopio";
      hintText.textContent =
        "El navegador necesita tu permiso para leer los sensores de movimiento. " +
        "Tocá Activar y elegí Permitir.";
      hintAction.textContent = "Activar giroscopio";
    } else if (kind === "denied") {
      hintTitle.textContent = "Permiso denegado";
      hintText.textContent =
        "Podés volver a intentar o usar el modo touch, que funciona sin sensores.";
      hintAction.textContent = "Reintentar";
    } else if (kind === "nosignal") {
      hintTitle.textContent = "No se detectó giroscopio";
      hintText.textContent =
        "Este dispositivo no está enviando datos de orientación. " +
        "Probá con el modo touch o revisá los permisos del navegador.";
      hintAction.textContent = "Reintentar";
    } else if (kind === "unsupported") {
      hintTitle.textContent = "Sin sensores disponibles";
      hintText.textContent =
        "Este navegador o dispositivo no soporta orientación. El modo touch funciona igual.";
      hintAction.classList.add("hidden");
    } else {
      hideHint();
      return;
    }
    updateModeUI();
  }

  async function loadNetwork() {
    try {
      network = await VT.apiGet("/api/network");
    } catch (_) {
      network = null;
    }
  }

  function checkBackend() {
    VT.apiGet("/api/status")
      .then((status) => {
        const backend = status.backend || {};
        if (backend.available) return;
        VT.toast(`${backend.name || "Salida"}: ${backend.message || "no disponible"}`, "bad", 6000);
      })
      .catch(() => {});
  }

  // ------------------------------------------------------------------
  // Sensores
  // ------------------------------------------------------------------
  function onOrientation(event) {
    if (event.alpha == null || event.beta == null || event.gamma == null) return;
    const quat = quatFromEuler(event.alpha, event.beta, event.gamma);
    state.lastQuat = quat;
    state.lastBeta = event.beta;

    if (!state.sensorActive) {
      state.sensorActive = true;
      state.sensorPermission = "granted";
      if (settings.mode === "gyro") hideHint();
      updateModeUI();
      VT.toast("Giroscopio activo", "ok", 1600);
    }

    // Detectar si el celular está parado o acostado. Al cambiar de postura
    // se recentra para que el volante no salte de un lado al otro.
    const flat = VTGyro.isFlat(event.beta, state.flat);
    const landscape = VTGyro.isLandscape(currentScreenAngle());
    if (state.flat !== flat || state.landscape !== landscape) {
      const hadOrientation = state.flat !== null;
      state.flat = flat;
      state.landscape = landscape;
      updateModeUI();
      if (hadOrientation) {
        centerNow(false);
        VT.toast(
          landscape ? "Landscape: volante centrado" : flat ? "Acostado: volante centrado" : "Vertical: volante centrado",
          "ok",
          1600
        );
        return;
      }
    }

    if (state.centerRequested) {
      state.centerRequested = false;
      centerNow(false);
      VT.toast("Volante centrado", "ok", 1600);
    }

    if (!state.centerQuat) {
      if (!state.centerAt) state.centerAt = performance.now();
      if (performance.now() - state.centerAt >= 450) centerNow(false);
      return;
    }

    const angle = VTGyro.steerAngle(
      state.centerQuat,
      quat,
      event.beta,
      flat,
      currentScreenAngle()
    );
    state.gyroAngle = angle / DEG;

    let raw = clamp(-angle / (settings.range * DEG), -1, 1);
    if (settings.invert) raw = -raw;

    const now = performance.now();
    const dt = state.lastGyroAt ? Math.min(0.12, (now - state.lastGyroAt) / 1000) : 0.016;
    state.lastGyroAt = now;
    const k = 1 - Math.exp(-dt / 0.04);
    state.gyroSteer += (raw - state.gyroSteer) * k;
    updateCalibReadout();
  }

  function needsPermission() {
    return (
      typeof DeviceOrientationEvent !== "undefined" &&
      typeof DeviceOrientationEvent.requestPermission === "function"
    );
  }

  async function startSensors({ notify = true } = {}) {
    if (state.sensorActive) return true;
    if (!window.isSecureContext) {
      showHint("https");
      return false;
    }
    if (typeof DeviceOrientationEvent === "undefined") {
      showHint("unsupported");
      return false;
    }

    if (needsPermission()) {
      try {
        state.sensorPermission = "prompt";
        const result = await DeviceOrientationEvent.requestPermission();
        state.sensorPermission = result;
        if (result !== "granted") {
          if (notify) VT.toast("Permiso de sensores denegado", "bad");
          showHint("denied");
          return false;
        }
      } catch (error) {
        state.sensorPermission = "denied";
        if (notify) VT.toast("No se pudo activar el giroscopio", "bad");
        showHint("denied");
        return false;
      }
    }

    if (!state.listenerAdded) {
      window.addEventListener("deviceorientation", onOrientation, true);
      state.listenerAdded = true;
    }
    state.sensorStartedAt = performance.now();
    state.centerAt = 0;
    state.centerQuat = null;
    state.flat = null;
    state.landscape = VTGyro.isLandscape(currentScreenAngle());

    window.setTimeout(() => {
      if (!state.sensorActive && settings.mode === "gyro") {
        showHint("nosignal");
      }
    }, 1800);
    return true;
  }

  async function setMode(mode, persist = true) {
    if (mode === "gyro") {
      settings.mode = "gyro";
      if (persist) localStorage.setItem("vt_wheel_mode", "gyro");
      state.touchSteer = 0;
      state.touchActive = false;
      returning = false;
      updateModeUI();
      await startSensors({ notify: true });
      updateModeUI();
      return;
    }

    settings.mode = "touch";
    if (persist) localStorage.setItem("vt_wheel_mode", "touch");
    state.gyroSteer = 0;
    state.touchSteer = 0;
    state.touchActive = false;
    returning = false;
    hideHint();
    updateModeUI();
    if (persist) VT.toast("Modo touch: arrastrá sobre el volante", "", 2400);
  }

  // ------------------------------------------------------------------
  // Centrado y calibración
  // ------------------------------------------------------------------
  function centerNow(notify = true) {
    if (!state.lastQuat) {
      state.centerRequested = true;
      if (notify) VT.toast("Esperando datos del giroscopio…", "", 2200);
      return false;
    }
    state.centerQuat = state.lastQuat;
    state.centerAt = performance.now();
    state.centerRequested = false;
    state.gyroAngle = 0;
    state.gyroSteer = 0;
    state.lastGyroAt = 0;
    if (notify) {
      VT.toast("Volante centrado", "ok", 1600);
      VT.haptic(14);
    }
    updateCalibReadout();
    return true;
  }

  function updateCalibReadout() {
    if (calibModal.classList.contains("hidden")) return;
    calibAngle.textContent = state.lastQuat
      ? `${state.gyroAngle >= 0 ? "+" : ""}${state.gyroAngle.toFixed(1)}°`
      : "—";
    let value = 0;
    if (state.centerQuat) {
      value = clamp(-state.gyroAngle / settings.range, -1, 1);
      if (settings.invert) value = -value;
    }
    calibSteer.textContent = `${Math.round(value * 100)}%`;
    calibRangeValue.textContent = `${settings.range}°`;
  }

  function openCalibration() {
    calibRange.value = String(settings.range);
    calibInvert.checked = settings.invert;
    calibModal.classList.remove("hidden");
    updateCalibReadout();
  }

  function closeCalibration() {
    calibModal.classList.add("hidden");
  }

  // ------------------------------------------------------------------
  // Pedales
  // ------------------------------------------------------------------
  function setPedalVisual(name, value) {
    const pedal = pedalEls[name];
    if (!pedal) return;
    pedal.fill.style.height = `${(value * 100).toFixed(1)}%`;
    pedal.value.textContent = `${Math.round(value * 100)}%`;
  }

  function setupPedal(name) {
    const pedal = pedalEls[name];
    if (!pedal || !pedal.root) return;
    let pointerId = null;

    const update = (event) => {
      const rect = pedal.root.getBoundingClientRect();
      const value = clamp((rect.bottom - event.clientY) / rect.height, 0, 1);
      state[name] = value;
      setPedalVisual(name, value);
    };

    pedal.root.addEventListener("pointerdown", (event) => {
      if (pointerId !== null) return;
      pointerId = event.pointerId;
      try { pedal.root.setPointerCapture(event.pointerId); } catch (_) {}
      update(event);
      event.preventDefault();
    });
    pedal.root.addEventListener("pointermove", (event) => {
      if (event.pointerId !== pointerId) return;
      update(event);
      event.preventDefault();
    });
    const release = (event) => {
      if (event.pointerId !== pointerId) return;
      pointerId = null;
      state[name] = 0;
      setPedalVisual(name, 0);
      event.preventDefault();
    };
    pedal.root.addEventListener("pointerup", release);
    pedal.root.addEventListener("pointercancel", release);
    pedal.root.addEventListener("lostpointercapture", release);
  }

  // ------------------------------------------------------------------
  // Volante por touch
  // ------------------------------------------------------------------
  function isUiTarget(target) {
    return !!target.closest("button, a, .pedal, .hint-overlay, .modal, input, label, select");
  }

  function setupTouchSteering() {
    main.addEventListener("pointerdown", (event) => {
      if (settings.mode !== "touch" || touchPointerId !== null) return;
      if (event.pointerType === "mouse" && event.button !== 0) return;
      if (isUiTarget(event.target)) return;
      touchPointerId = event.pointerId;
      touchStartX = event.clientX;
      touchStartSteer = state.touchSteer;
      touchMaxPx = Math.max(100, Math.min(window.innerWidth * 0.28, 260));
      returning = false;
      state.touchActive = true;
      try { main.setPointerCapture(event.pointerId); } catch (_) {}
      event.preventDefault();
    });

    main.addEventListener("pointermove", (event) => {
      if (event.pointerId !== touchPointerId) return;
      const dx = event.clientX - touchStartX;
      state.touchSteer = clamp(touchStartSteer + dx / touchMaxPx, -1, 1);
      event.preventDefault();
    });

    const end = (event) => {
      if (event.pointerId !== touchPointerId) return;
      touchPointerId = null;
      state.touchActive = false;
      returnFrom = state.touchSteer;
      returnStart = performance.now();
      returning = Math.abs(returnFrom) > 0.005;
      if (!returning) state.touchSteer = 0;
      event.preventDefault();
    };
    main.addEventListener("pointerup", end);
    main.addEventListener("pointercancel", end);
  }

  // ------------------------------------------------------------------
  // Botones
  // ------------------------------------------------------------------
  function updateButtonVisual(name, pressed) {
    document.querySelectorAll(`[data-button="${name}"]`).forEach((element) => {
      element.classList.toggle("pressed", pressed);
    });
  }

  function onButtonPressed(name) {
    VT.haptic(name.startsWith("shift") ? 20 : 8);
  }

  function pressButton(name, source) {
    if (!name) return;
    let sources = buttonSources.get(name);
    const wasPressed = sources && sources.size > 0;
    if (!sources) {
      sources = new Set();
      buttonSources.set(name, sources);
    }
    sources.add(source);
    if (!wasPressed) {
      state.buttons[name] = true;
      updateButtonVisual(name, true);
      onButtonPressed(name);
    }
  }

  function releaseButton(name, source) {
    const sources = buttonSources.get(name);
    if (!sources) return;
    sources.delete(source);
    if (sources.size === 0) {
      buttonSources.delete(name);
      state.buttons[name] = false;
      updateButtonVisual(name, false);
    }
  }

  function setupButtons() {
    document.querySelectorAll("[data-button]").forEach((element) => {
      const name = element.dataset.button;
      element.addEventListener("pointerdown", (event) => {
        if (event.pointerType === "mouse" && event.button !== 0) return;
        pointerButton.set(event.pointerId, name);
        pressButton(name, `p${event.pointerId}`);
        try { element.setPointerCapture(event.pointerId); } catch (_) {}
        event.preventDefault();
        event.stopPropagation();
      });
      const release = (event) => {
        const pressedName = pointerButton.get(event.pointerId);
        if (!pressedName) return;
        pointerButton.delete(event.pointerId);
        releaseButton(pressedName, `p${event.pointerId}`);
        event.preventDefault();
      };
      element.addEventListener("pointerup", release);
      element.addEventListener("pointercancel", release);
      element.addEventListener("lostpointercapture", release);
    });
  }

  function setupKeyboard() {
    const steerKeys = {
      ArrowLeft: "left", KeyA: "left",
      ArrowRight: "right", KeyD: "right",
      ArrowUp: "throttle", KeyW: "throttle",
      ArrowDown: "brake", KeyS: "brake",
    };
    const buttonKeys = {
      KeyQ: "shift_down",
      KeyE: "shift_up",
      Space: "handbrake",
      Enter: "start",
    };

    document.addEventListener("keydown", (event) => {
      if (event.repeat) return;
      if (event.target && event.target.matches && event.target.matches("input, textarea, select")) return;
      const steerAction = steerKeys[event.code];
      if (steerAction) {
        keyState[steerAction] = true;
        event.preventDefault();
        return;
      }
      const buttonName = buttonKeys[event.code];
      if (buttonName) {
        pressButton(buttonName, `k${event.code}`);
        event.preventDefault();
      }
    });

    document.addEventListener("keyup", (event) => {
      const steerAction = steerKeys[event.code];
      if (steerAction) {
        keyState[steerAction] = false;
        event.preventDefault();
        return;
      }
      const buttonName = buttonKeys[event.code];
      if (buttonName) {
        releaseButton(buttonName, `k${event.code}`);
        event.preventDefault();
      }
    });

    window.addEventListener("blur", () => {
      keyState.left = false;
      keyState.right = false;
      keyState.throttle = false;
      keyState.brake = false;
      for (const name of buttonSources.keys()) {
        for (const source of Array.from(buttonSources.get(name) || [])) {
          if (source.startsWith("k")) releaseButton(name, source);
        }
      }
    });
  }

  // ------------------------------------------------------------------
  // Envío al servidor
  // ------------------------------------------------------------------
  function activeButtons() {
    return Object.keys(state.buttons).filter((name) => state.buttons[name]).sort();
  }

  function round4(value) {
    return Math.round(value * 10000) / 10000;
  }

  function sendState(throttle, brake) {
    const buttons = activeButtons();
    const signature = [
      state.steer.toFixed(4),
      throttle.toFixed(4),
      brake.toFixed(4),
      buttons.join(","),
    ].join("|");
    const now = performance.now();
    if (!socket.opened) return;
    if (now - state.lastSentAt < 100 && signature === state.lastSignature) return;

    state.seq += 1;
    const sent = socket.send({
      t: "control",
      seq: state.seq,
      steer: round4(state.steer),
      throttle: round4(throttle),
      brake: round4(brake),
      buttons,
    });
    if (sent) {
      state.lastSentAt = now;
      state.lastSignature = signature;
    }
  }

  // Envío de respaldo independiente de requestAnimationFrame: algunos
  // navegadores frenan rAF al pasar a segundo plano y el watchdog de la PC
  // liberaría los controles aunque el celular siga conectado.
  window.setInterval(() => {
    const steer = settings.mode === "gyro" ? state.gyroSteer : state.touchSteer;
    state.steer = clamp(
      keyState.left || keyState.right
        ? (keyState.right ? 1 : 0) - (keyState.left ? 1 : 0)
        : steer,
      -1,
      1
    );
    sendState(
      clamp(Math.max(state.throttle, keyState.throttle ? 1 : 0), 0, 1),
      clamp(Math.max(state.brake, keyState.brake ? 1 : 0), 0, 1)
    );
  }, 50);

  let lastFrame = performance.now();

  function frame(now) {
    const dt = Math.min(0.1, Math.max(0, (now - lastFrame) / 1000));
    lastFrame = now;

    if (returning) {
      const t = Math.min(1, (now - returnStart) / 170);
      const eased = 1 - Math.pow(1 - t, 3);
      state.touchSteer = returnFrom * (1 - eased);
      if (t >= 1) {
        state.touchSteer = 0;
        returning = false;
      }
    }

    let steer = settings.mode === "gyro" ? state.gyroSteer : state.touchSteer;
    if (keyState.left || keyState.right) {
      steer = (keyState.right ? 1 : 0) - (keyState.left ? 1 : 0);
    }
    state.steer = clamp(steer, -1, 1);

    const throttle = clamp(Math.max(state.throttle, keyState.throttle ? 1 : 0), 0, 1);
    const brake = clamp(Math.max(state.brake, keyState.brake ? 1 : 0), 0, 1);

    rotor.style.transform = `rotate(${(state.steer * 150).toFixed(2)}deg)`;
    steerReadout.textContent = `${Math.round(state.steer * 100)}%`;
    setPedalVisual("throttle", throttle);
    setPedalVisual("brake", brake);

    sendState(throttle, brake);
    requestAnimationFrame(frame);
  }

  // ------------------------------------------------------------------
  // WebSocket
  // ------------------------------------------------------------------
  const socket = VT.connect(
    `/ws/control?client=${encodeURIComponent(VT.clientId())}`,
    {
      onStatus: (status) => {
        state.connected = status === "open";
        if (status === "open") VT.setStatus(connEl, "Conectado", "ok");
        else if (status === "connecting") VT.setStatus(connEl, "Conectando…", "warn");
        else VT.setStatus(connEl, "Reconectando…", "bad");
      },
      onMessage: (data) => {
        if (!data || typeof data !== "object") return;
        if (data.t === "hello") {
          if (!state.helloSeen) {
            state.helloSeen = true;
            checkBackend();
          }
          const showLatency = data.config?.ui?.show_latency !== false;
          latencyEl.classList.toggle("hidden", !showLatency);
        } else if (data.t === "error") {
          VT.toast(data.message || "Error del servidor", "bad");
        }
      },
      onLatency: (ms) => {
        state.latency = ms;
        latencyEl.textContent = `${Math.round(ms)} ms`;
        latencyEl.className = "pill " + (ms < 80 ? "ok" : ms < 180 ? "warn" : "bad");
      },
      onClose: () => {
        state.connected = false;
        VT.setStatus(connEl, "Sin conexión", "bad");
      },
    }
  );

  // ------------------------------------------------------------------
  // Eventos de interfaz
  // ------------------------------------------------------------------
  modeBtn.addEventListener("click", () => {
    setMode(settings.mode === "gyro" ? "touch" : "gyro");
  });

  $("#btn-center").addEventListener("click", () => {
    if (settings.mode !== "gyro") setMode("gyro");
    centerNow(true);
  });

  $("#btn-calibrate").addEventListener("click", openCalibration);
  $("#calib-close").addEventListener("click", closeCalibration);
  calibModal.addEventListener("click", (event) => {
    if (event.target === calibModal) closeCalibration();
  });

  calibRange.addEventListener("input", () => {
    settings.range = clamp(Number(calibRange.value) || 45, 20, 90);
    localStorage.setItem("vt_wheel_range", String(settings.range));
    updateCalibReadout();
  });

  calibInvert.addEventListener("change", () => {
    settings.invert = calibInvert.checked;
    localStorage.setItem("vt_wheel_invert", settings.invert ? "1" : "0");
    updateCalibReadout();
  });

  $("#calib-center").addEventListener("click", async () => {
    if (settings.mode !== "gyro") await setMode("gyro");
    if (!state.sensorActive) await startSensors({ notify: true });
    centerNow(true);
  });

  hintAction.addEventListener("click", () => {
    if (state.hintKind === "https") {
      if (network && network.https_url) location.href = network.https_url;
      else VT.toast("HTTPS no está disponible. Reiniciá la app en la PC.", "bad", 5000);
      return;
    }
    if (state.hintKind === "permission" || state.hintKind === "denied" || state.hintKind === "nosignal") {
      startSensors({ notify: true });
      return;
    }
    hideHint();
  });

  hintTouch.addEventListener("click", () => {
    setMode("touch");
  });

  document.addEventListener("pointerdown", () => {
    if (state.wakeRequested) return;
    state.wakeRequested = true;
    VT.requestWakeLock();
  }, { passive: true });

  VT.setupFullscreen($("#btn-fullscreen"));

  // ------------------------------------------------------------------
  // Arranque
  // ------------------------------------------------------------------
  async function init() {
    setupPedal("brake");
    setupPedal("throttle");
    setupTouchSteering();
    setupButtons();
    setupKeyboard();
    updateModeUI();
    updateCalibReadout();

    await loadNetwork();

    if (settings.mode === "gyro") {
      if (!window.isSecureContext) {
        showHint("https");
      } else if (needsPermission()) {
        showHint("permission");
      } else {
        startSensors({ notify: false });
      }
    } else {
      updateModeUI();
    }

    if (!localStorage.getItem("vt_wheel_seen")) {
      localStorage.setItem("vt_wheel_seen", "1");
      if (settings.mode === "touch") {
        VT.toast("Arrastrá sobre el volante para girar", "", 3200);
      }
    }
  }

  // El bucle de envío arranca ANTES de cualquier await: si /api/network
  // tarda o se corta, el celular tiene que seguir mandando controles.
  requestAnimationFrame(frame);
  init();
})();
