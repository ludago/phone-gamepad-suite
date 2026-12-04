(() => {
  "use strict";
  const $ = VT.$;
  async function refresh() {
    try {
      const [status, net] = await Promise.all([VT.apiGet("/api/status"), VT.apiGet("/api/network")]);
      VT.setStatus($("#status-pill"), status.backend?.available ? "Listo" : "Revisar", status.backend?.available ? "ok" : "warn");
      $("#backend").textContent = `${status.backend?.name || "-"} — ${status.backend?.message || ""}`;
      $("#clients").textContent = String(status.clients?.control ?? 0);
      $("#last-control").textContent = status.last_control_age == null ? "—" : `${status.last_control_age}s`;
      $("#https-state").textContent = status.https ? "Activo" : "No disponible";
      $("#http-url").value = net.http_url || "";
      $("#https-url").value = net.https_url || "No disponible";
      $("#qr").src = "/api/qr?target=" + (net.https_url ? "https" : "http") + "&t=" + Date.now();
    } catch (e) {
      VT.setStatus($("#status-pill"), "Error", "bad");
    }
  }
  $("#copy-http").addEventListener("click", () => VT.copyText($("#http-url").value));
  $("#copy-https").addEventListener("click", () => { if ($("#https-url").value && $("#https-url").value !== "No disponible") VT.copyText($("#https-url").value); });
  refresh(); setInterval(refresh, 3000);
})();
