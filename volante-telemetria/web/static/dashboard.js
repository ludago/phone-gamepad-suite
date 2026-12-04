(() => {
  "use strict";

  const $ = VT.$;
  const connEl = $("#dash-conn");
  const latencyEl = $("#dash-latency");
  const banner = $("#dash-banner");
  const wheel = $("#dash-wheel");
  const steerEl = $("#dash-steer");
  const brakeFill = $("#dash-brake-fill");
  const brakeValue = $("#dash-brake-value");
  const throttleFill = $("#dash-throttle-fill");
  const throttleValue = $("#dash-throttle-value");
  const buttonsEl = $("#dash-buttons");
  const backendEl = $("#dash-backend");
  const clientEl = $("#dash-client");
  const clientsEl = $("#dash-clients");
  const seqEl = $("#dash-seq");
  const lastEl = $("#dash-last");
  const ageEl = $("#dash-age");

  const BUTTONS = [
    ["a", "A"],
    ["b", "B"],
    ["x", "X"],
    ["y", "Y"],
    ["lb", "LB"],
    ["rb", "RB"],
    ["back", "Ver"],
    ["start", "Menú"],
    ["dpad_up", "▲"],
    ["dpad_down", "▼"],
    ["dpad_left", "◀"],
    ["dpad_right", "▶"],
    ["shift_up", "Cambio +"],
    ["shift_down", "Cambio −"],
    ["drs", "DRS"],
    ["handbrake", "Freno de mano"],
    ["clutch", "Embrague"],
    ["pause", "Pausa"],
  ];

  const chipEls = new Map();
  for (const [name, label] of BUTTONS) {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = label;
    chip.dataset.chip = name;
    buttonsEl.appendChild(chip);
    chipEls.set(name, chip);
  }

  let lastMessage = null;
  let lastMessageAt = 0;

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => {
      switch (character) {
        case "&": return "&amp;";
        case "<": return "&lt;";
        case ">": return "&gt;";
        case '"': return "&quot;";
        case "'": return "&#39;";
        default: return character;
      }
    });
  }

  function updateBanner(message) {
    const backend = message.backend || {};
    const clients = message.clients || {};
    if (!backend.available) {
      banner.className = "banner bad";
      banner.innerHTML =
        "<div><b>Salida no disponible.</b> " +
        escapeHtml(backend.message || "El gamepad virtual no está listo.") +
        ' Revisá <a href="/test">la página de prueba</a>.</div>';
      return;
    }
    if (!clients.control) {
      banner.className = "banner";
      banner.innerHTML =
        '<div><b>Esperando el volante.</b> Abrí <a href="/wheel">/wheel</a> ' +
        "en el celular para empezar a enviar controles.</div>";
      return;
    }
    banner.className = "banner hidden";
    banner.innerHTML = "";
  }

  function updateState(message) {
    const state = message.state || {};
    const backend = message.backend || {};
    const clients = message.clients || {};

    const steer = Number(state.steer) || 0;
    const throttle = VT.clamp(Number(state.throttle) || 0, 0, 1);
    const brake = VT.clamp(Number(state.brake) || 0, 0, 1);

    steerEl.textContent = `${Math.round(steer * 100)}%`;
    wheel.style.transform = `rotate(${(steer * 150).toFixed(2)}deg)`;

    throttleFill.style.width = `${(throttle * 100).toFixed(1)}%`;
    throttleValue.textContent = `${Math.round(throttle * 100)}%`;
    brakeFill.style.width = `${(brake * 100).toFixed(1)}%`;
    brakeValue.textContent = `${Math.round(brake * 100)}%`;

    const buttons = state.buttons || {};
    for (const [name, chip] of chipEls) {
      chip.classList.toggle("on", !!buttons[name]);
    }

    backendEl.textContent = `${backend.name || "—"}${
      backend.available ? "" : " (no disponible)"
    }${backend.message ? " · " + backend.message : ""}`;
    clientEl.textContent = state.client || "—";
    clientsEl.textContent = `${clients.control || 0} volante(s) · ${
      clients.dashboard || 0
    } dashboard(s)`;
    seqEl.textContent = state.seq || 0;

    let age = null;
    if (typeof message.ts === "number" && typeof state.updated_at === "number" && state.updated_at) {
      age = Math.max(0, message.ts - state.updated_at);
    }
    if (age !== null && age < 30) {
      ageEl.textContent = state.active ? VT.formatAge(age) : "sin datos";
      lastEl.textContent = VT.formatAge(age);
    } else {
      ageEl.textContent = "sin datos";
      lastEl.textContent = "—";
    }

    lastMessage = message;
    lastMessageAt = performance.now();
    updateBanner(message);
  }

  function updateConnection(status) {
    if (status === "open") {
      VT.setStatus(connEl, "Conectado", "ok");
      return;
    }
    if (status === "connecting") {
      VT.setStatus(connEl, "Conectando…", "warn");
      return;
    }
    VT.setStatus(connEl, "Sin conexión", "bad");
    banner.className = "banner bad";
    banner.innerHTML =
      "<div><b>Se perdió la conexión con el servidor.</b> Revisá que la PC " +
      "siga encendida y en la misma Wi-Fi.</div>";
  }

  const socket = VT.connect("/ws/dashboard", {
    onStatus: updateConnection,
    onMessage: (data) => {
      if (data && data.t === "state") updateState(data);
    },
    onLatency: (ms) => {
      latencyEl.textContent = `${Math.round(ms)} ms`;
      latencyEl.className = "pill " + (ms < 80 ? "ok" : ms < 180 ? "warn" : "bad");
    },
    onClose: () => {
      updateConnection("closed");
    },
  });

  document.addEventListener("pointerdown", () => {
    VT.requestWakeLock();
  }, { passive: true });

  VT.setupFullscreen($("#dash-fullscreen"));

  // Si el servidor dejó de mandar estados, mostramos que el dato está viejo.
  setInterval(() => {
    if (!lastMessage) return;
    if (performance.now() - lastMessageAt > 2500) {
      ageEl.textContent = "sin datos";
      lastEl.textContent = "—";
      for (const chip of chipEls.values()) chip.classList.remove("on");
    }
  }, 1000);
})();
