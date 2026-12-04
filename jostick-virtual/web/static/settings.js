(() => {
  "use strict";
  const $ = VT.$;
  const fields = {
    http_port: $("#http_port"), https_port: $("#https_port"), https_enabled: $("#https_enabled"), backend: $("#backend"),
    stick_deadzone: $("#stick_deadzone"), trigger_deadzone: $("#trigger_deadzone"), stick_curve: $("#stick_curve"),
    invert_ly: $("#invert_ly"), invert_ry: $("#invert_ry"), gyro_target: $("#gyro_target"), gyro_sensitivity: $("#gyro_sensitivity"),
  };
  function syncLabels() {
    $("#dz_val").textContent = Number(fields.stick_deadzone.value).toFixed(2);
    $("#tdz_val").textContent = Number(fields.trigger_deadzone.value).toFixed(2);
    $("#curve_val").textContent = Number(fields.stick_curve.value).toFixed(2);
    $("#gyro_sens_val").textContent = Number(fields.gyro_sensitivity.value).toFixed(1);
  }
  ["stick_deadzone","trigger_deadzone","stick_curve","gyro_sensitivity"].forEach(k => fields[k].addEventListener("input", syncLabels));

  async function load() {
    const cfg = await VT.apiGet("/api/config");
    fields.http_port.value = cfg.http_port; fields.https_port.value = cfg.https_port; fields.https_enabled.checked = !!cfg.https_enabled;
    fields.backend.value = cfg.controller?.backend || "auto";
    fields.stick_deadzone.value = cfg.controller?.stick_deadzone ?? 0.08;
    fields.trigger_deadzone.value = cfg.controller?.trigger_deadzone ?? 0.03;
    fields.stick_curve.value = cfg.controller?.stick_curve ?? 1;
    fields.invert_ly.checked = !!cfg.controller?.invert_ly; fields.invert_ry.checked = !!cfg.controller?.invert_ry;
    fields.gyro_target.value = cfg.gyro?.target || "right"; fields.gyro_sensitivity.value = cfg.gyro?.sensitivity ?? 1;
    syncLabels();
  }

  $("#save").addEventListener("click", async () => {
    const patch = {
      http_port: Number(fields.http_port.value), https_port: Number(fields.https_port.value), https_enabled: fields.https_enabled.checked,
      controller: { backend: fields.backend.value, stick_deadzone: Number(fields.stick_deadzone.value), trigger_deadzone: Number(fields.trigger_deadzone.value), stick_curve: Number(fields.stick_curve.value), invert_ly: fields.invert_ly.checked, invert_ry: fields.invert_ry.checked },
      gyro: { target: fields.gyro_target.value, sensitivity: Number(fields.gyro_sensitivity.value) },
    };
    try {
      const res = await VT.apiPost("/api/config", patch);
      $("#msg").textContent = res.restart_required ? "Guardado. Reiniciá la app para aplicar puertos/backend." : "Guardado.";
      VT.toast("Configuración guardada", "ok");
    } catch (e) { VT.toast(String(e.message || e), "bad", 5000); }
  });

  $("#reset").addEventListener("click", async () => {
    if (!confirm("¿Restablecer configuración?")) return;
    await VT.apiPost("/api/config/reset", {});
    await load(); VT.toast("Configuración restablecida", "ok");
  });
  load().catch(e => VT.toast(String(e), "bad"));
})();
