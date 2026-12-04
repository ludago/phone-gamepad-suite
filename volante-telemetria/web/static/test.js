/* Página de prueba: Gamepad API, simulador de celular, red y logs. */
(() => {
  "use strict";

  const $ = VT.$;
  const statusEl = $("#test-status");
  const nameEl = $("#gamepad-name");
  const stick = $("#gp-stick span");

  const BUTTON_LABELS = [
    "A", "B", "X", "Y", "LB", "RB", "View", "Menu",
    "L3", "R3", "▲", "▼", "◀", "▶",
  ];
  const buttonChips = [];
  BUTTON_LABELS.forEach((label) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = label;
    $("#gp-buttons").appendChild(chip);
    buttonChips.push(chip);
  });

  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value ?? "—";
  }

  // ------------------------------------------------------------------
  // Gamepad API
  // ------------------------------------------------------------------
  let lastSeen = 0;

  function renderGamepad() {
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    const pad = Array.from(pads).find((p) => p && p.connected);
    if (!pad) {
      if (Date.now() - lastSeen > 1500) {
        nameEl.textContent =
          "Sin mando detectado. Mové un eje o tocá un botón para despertar la Gamepad API.";
        VT.setStatus(statusEl, "Sin mando", "warn");
      }
      requestAnimationFrame(renderGamepad);
      return;
    }
    lastSeen = Date.now();
    nameEl.textContent = `${pad.id} · ${pad.buttons.length} botones · ${pad.axes.length} ejes`;
    VT.setStatus(statusEl, "Mando detectado", "ok");

    const axis0 = pad.axes[0] ?? 0;
    const axis1 = pad.axes[1] ?? 0;
    const brake = (pad.buttons[6]?.value ?? pad.axes[2] ?? 0);
    const throttle = (pad.buttons[7]?.value ?? pad.axes[3] ?? 0);

    $("#gp-axis0").value = axis0;
    $("#gp-axis1").value = axis1;
    setText("gp-axis0-value", axis0.toFixed(2));
    setText("gp-axis1-value", axis1.toFixed(2));
    stick.style.transform = `translate(${axis0 * 34}px, ${axis1 * 34}px)`;

    const brakePct = Math.round(Math.max(0, Math.min(1, brake)) * 100);
    const throttlePct = Math.round(Math.max(0, Math.min(1, throttle)) * 100);
    $("#gp-brake-fill").style.width = `${brakePct}%`;
    $("#gp-throttle-fill").style.width = `${throttlePct}%`;
    setText("gp-brake-value", `${brakePct}%`);
    setText("gp-throttle-value", `${throttlePct}%`);

    buttonChips.forEach((chip, index) => {
      const pressed = !!pad.buttons[index]?.pressed;
      chip.classList.toggle("pressed", pressed);
    });
    requestAnimationFrame(renderGamepad);
  }

  window.addEventListener("gamepadconnected", () => {
    lastSeen = Date.now();
    VT.toast("Gamepad conectado", "ok");
  });
  window.addEventListener("gamepaddisconnected", () => {
    VT.toast("Gamepad desconectado", "warn");
    VT.setStatus(statusEl, "Sin mando", "warn");
  });
  requestAnimationFrame(renderGamepad);

  // ------------------------------------------------------------------
  // Simulador de celular
  // ------------------------------------------------------------------
  const simulated = { steer: 0, throttle: 0, brake: 0, buttons: {} };
  let socket = null;
  let sendTimer = null;

  function sendControl() {
    if (!socket) return;
    socket.send({ t: "control", ...simulated, seq: Date.now(), ts: Date.now() / 1000 });
    setText("test-last", new Date().toLocaleTimeString());
  }

  function release() {
    simulated.steer = 0;
    simulated.throttle = 0;
    simulated.brake = 0;
    simulated.buttons = {};
    sendControl();
  }

  $("#test-connect").addEventListener("click", () => {
    if (socket) {
      socket.close();
      socket = null;
      setText("test-ws", "Desconectado");
      $("#test-connect").textContent = "Conectar";
      return;
    }
    socket = VT.connect("/ws/control?client=test-pc", {
      onStatus: (status) => setText("test-ws", status),
      onMessage: (data) => {
        if (data.t === "hello") setText("test-backend", data.config?.controller?.backend || "—");
      },
    });
    $("#test-connect").textContent = "Desconectar";
  });

  function hold(id, patch, label) {
    const button = $(id);
    const start = (event) => {
      event.preventDefault();
      Object.assign(simulated, patch);
      sendControl();
      clearInterval(sendTimer);
      sendTimer = setInterval(sendControl, 40);
      button.classList.add("active");
      if (label) VT.toast(label, "", 900);
    };
    const stop = () => {
      clearInterval(sendTimer);
      sendTimer = null;
      button.classList.remove("active");
      release();
    };
    button.addEventListener("pointerdown", start);
    button.addEventListener("pointerup", stop);
    button.addEventListener("pointerleave", stop);
    button.addEventListener("pointercancel", stop);
  }

  hold("#test-left", { steer: -1, throttle: 0, brake: 0 }, "Volante a la izquierda");
  hold("#test-right", { steer: 1, throttle: 0, brake: 0 }, "Volante a la derecha");
  hold("#test-throttle", { throttle: 1, brake: 0 }, "Gas al 100%");
  hold("#test-brake", { throttle: 0, brake: 1 }, "Freno al 100%");
  $("#test-center").addEventListener("click", release);

  // ------------------------------------------------------------------
  // Red y logs
  // ------------------------------------------------------------------
  async function loadNetwork() {
    try {
      const info = await VT.apiGet("/api/network");
      setText("net-hostname", info.hostname);
      setText("net-ips", (info.ips || []).join(" · "));
      setText("net-http", info.http_url);
      setText("net-https", info.https_url || "No disponible");
    } catch (error) {
      setText("net-ips", "Sin conexión con la app");
    }
  }

  async function loadLogs() {
    try {
      const data = await VT.apiGet("/api/logs?lines=120");
      $("#log-view").textContent = (data.lines || []).join("\n") || "(vacío)";
    } catch (error) {
      $("#log-view").textContent = "No se pudieron leer los logs: " + error.message;
    }
  }

  $("#log-refresh").addEventListener("click", loadLogs);
  loadNetwork();
  loadLogs();
})();
