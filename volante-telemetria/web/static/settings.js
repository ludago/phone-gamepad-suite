/* Configuración, red y diagnóstico. */
(() => {
  "use strict";

  const $ = VT.$;
  const statusEl = $("#settings-status");
  const form = $("#config-form");
  const restartBanner = $("#restart-banner");
  const qrImg = $("#qr");
  const qrUrl = $("#qr-url");

  let network = null;
  let target = VT.isSecure() ? "https" : "http";
  let loading = true;

  const fields = {
    http_port: $("#http_port"),
    https_port: $("#https_port"),
    host: $("#host"),
    https_enabled: $("#https_enabled"),
    backend: $("#backend"),
    deadzone: $("#deadzone"),
    trigger_deadzone: $("#trigger_deadzone"),
    steer_curve: $("#steer_curve"),
    smoothing: $("#smoothing"),
    steer_invert: $("#steer_invert"),
    haptics: $("#haptics"),
    show_latency: $("#show_latency"),
    telemetry_source: $("#telemetry_source"),
    f1_port: $("#f1_port"),
  };

  const rangeOutputs = {
    deadzone: $("#deadzone-value"),
    trigger_deadzone: $("#trigger_deadzone-value"),
    steer_curve: $("#steer_curve-value"),
    smoothing: $("#smoothing-value"),
  };

  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value ?? "—";
  }

  function updateRange(key) {
    const input = fields[key];
    const output = rangeOutputs[key];
    if (!input || !output) return;
    const digits = key === "steer_curve" ? 2 : 2;
    output.textContent = Number(input.value).toFixed(digits);
  }

  function fillForm(config) {
    loading = true;
    fields.http_port.value = config.http_port ?? 8766;
    fields.https_port.value = config.https_port ?? 8767;
    fields.host.value = config.host ?? "0.0.0.0";
    fields.https_enabled.checked = config.https_enabled !== false;

    const controller = config.controller || {};
    fields.backend.value = controller.backend || "auto";
    fields.deadzone.value = controller.deadzone ?? 0.04;
    fields.trigger_deadzone.value = controller.trigger_deadzone ?? 0.03;
    fields.steer_curve.value = controller.steer_curve ?? 1;
    fields.smoothing.value = controller.smoothing ?? 0;
    fields.steer_invert.checked = controller.steer_invert === true;
    Object.keys(rangeOutputs).forEach(updateRange);

    const ui = config.ui || {};
    fields.haptics.checked = ui.haptics !== false;
    fields.show_latency.checked = ui.show_latency !== false;

    const telemetry = config.telemetry || {};
    fields.telemetry_source.value = telemetry.source || "none";
    fields.f1_port.value = telemetry.f1_port ?? 20777;
    loading = false;
  }

  function readForm() {
    return {
      http_port: Number(fields.http_port.value),
      https_port: Number(fields.https_port.value),
      host: fields.host.value,
      https_enabled: fields.https_enabled.checked,
      controller: {
        backend: fields.backend.value,
        deadzone: Number(fields.deadzone.value),
        trigger_deadzone: Number(fields.trigger_deadzone.value),
        steer_curve: Number(fields.steer_curve.value),
        smoothing: Number(fields.smoothing.value),
        steer_invert: fields.steer_invert.checked,
      },
      ui: {
        haptics: fields.haptics.checked,
        show_latency: fields.show_latency.checked,
      },
    };
  }

  function showRestartBanner(required) {
    if (!required) {
      restartBanner.className = "banner hidden";
      return;
    }
    restartBanner.className = "banner warn";
    restartBanner.innerHTML =
      "<div><b>Hay cambios que requieren reiniciar la app</b> " +
      "(puertos, HTTPS, backend o red). Cerrá y abrí Volante Telemetría para aplicarlos.</div>";
  }

  function updateQr() {
    if (!network) return;
    const url = target === "https" ? network.https_url : network.http_url;
    if (!url) {
      qrImg.classList.add("hidden");
      qrUrl.textContent = "HTTPS no disponible";
    } else {
      qrImg.classList.remove("hidden");
      qrImg.src = `/api/qr?target=${target}&t=${Date.now()}`;
      qrUrl.textContent = url;
    }
    VT.$$("[data-target]").forEach((button) => {
      button.classList.toggle("primary", button.dataset.target === target);
    });
  }

  function fillNetwork(info) {
    network = info;
    setText("net-hostname", info.hostname);
    setText("net-ips", (info.ips || []).join(" · "));
    setText("net-http", info.http_url);
    setText("net-https", info.https_url || "No disponible");
    updateQr();
  }

  function fillStatus(status) {
    setText("status-backend", status.backend?.name || "—");
    setText("status-https", status.https ? "Activo" : "Desactivado");
    setText("status-version", status.version || "—");
    setText(
      "status-clients",
      `${status.clients?.control || 0} volante · ${status.clients?.dashboard || 0} dashboard`
    );
    setText("status-datadir", status.data_dir);
    setText("status-logfile", status.log_file);
    if (status.server_error) {
      restartBanner.className = "banner bad";
      restartBanner.innerHTML = `<div><b>Error del servidor:</b> ${status.server_error}</div>`;
    }
  }

  async function load() {
    try {
      const [config, info, status] = await Promise.all([
        VT.apiGet("/api/config"),
        VT.apiGet("/api/network"),
        VT.apiGet("/api/status"),
      ]);
      fillForm(config);
      fillNetwork(info);
      fillStatus(status);
      VT.setStatus(statusEl, "Listo", "ok");
    } catch (error) {
      VT.setStatus(statusEl, "Sin conexión", "bad");
      VT.toast(error.message || "No se pudo cargar la configuración", "bad");
    }
  }

  Object.keys(rangeOutputs).forEach((key) => {
    fields[key].addEventListener("input", () => updateRange(key));
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (loading) return;
    const button = $("#save-btn");
    button.disabled = true;
    try {
      const result = await VT.apiPost("/api/config", readForm());
      showRestartBanner(result.restart_required);
      VT.toast("Configuración guardada", "ok");
      const [info, status] = await Promise.all([
        VT.apiGet("/api/network"),
        VT.apiGet("/api/status"),
      ]);
      fillNetwork(info);
      fillStatus(status);
    } catch (error) {
      VT.toast(error.message || "No se pudo guardar", "bad");
    } finally {
      button.disabled = false;
    }
  });

  $("#reset-btn").addEventListener("click", async () => {
    if (!window.confirm("¿Restablecer toda la configuración a los valores originales?")) return;
    try {
      const result = await VT.apiPost("/api/config/reset", {});
      fillForm(result.config);
      showRestartBanner(result.restart_required);
      VT.toast("Configuración restablecida", "ok");
      await load();
    } catch (error) {
      VT.toast(error.message || "No se pudo restablecer", "bad");
    }
  });

  $("#shutdown-btn").addEventListener("click", async () => {
    if (!window.confirm("¿Cerrar Volante Telemetría?")) return;
    try {
      await VT.apiPost("/api/shutdown", {});
      document.body.innerHTML =
        '<div class="page"><div class="card center"><h2>App cerrada</h2>' +
        "<p>Ya podés cerrar esta pestaña.</p></div></div>";
    } catch (error) {
      VT.toast(error.message || "No se pudo cerrar", "bad");
    }
  });

  VT.$$("[data-target]").forEach((button) => {
    button.addEventListener("click", () => {
      target = button.dataset.target;
      updateQr();
    });
  });

  $("#copy-http").addEventListener("click", () => VT.copyText(network?.http_url || ""));
  $("#copy-https").addEventListener("click", () => VT.copyText(network?.https_url || ""));
  $("#copy-datadir").addEventListener("click", () =>
    VT.copyText(document.getElementById("status-datadir")?.textContent || "")
  );

  load();
})();
