(() => {
  "use strict";
  const statusEl = document.getElementById("status");
  const banner = document.getElementById("banner");
  const qrImg = document.getElementById("qr");
  const qrUrl = document.getElementById("qr-url");
  let network = null;
  let target = VT.isSecure() ? "https" : "http";

  function setText(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = value;
  }

  function updateQr() {
    if (!network) return;
    const url = target === "https" ? network.https_url : network.http_url;
    if (!url) {
      qrImg.classList.add("hidden");
      qrUrl.textContent = "HTTPS no disponible";
      return;
    }
    qrImg.classList.remove("hidden");
    qrImg.src = `/api/qr?target=${encodeURIComponent(target)}&t=${Date.now()}`;
    qrUrl.textContent = url;
    document.querySelectorAll("[data-target]").forEach((button) => {
      button.classList.toggle("primary", button.dataset.target === target);
    });
  }

  function showBanner() {
    if (VT.isSecure()) {
      banner.className = "banner ok";
      banner.innerHTML = "<div><b>HTTPS activo.</b> El giroscopio y el wake lock están disponibles en este celular.</div>";
      return;
    }
    if (network && network.https_url) {
      banner.className = "banner";
      banner.innerHTML = `
        <div>
          <b>Estás en HTTP.</b> El modo touch funciona, pero para usar el
          giroscopio y mantener la pantalla encendida necesitás HTTPS.
          <a href="${network.https_url}">Abrir versión HTTPS</a>
          (aceptá el aviso de certificado una vez).
        </div>`;
    } else {
      banner.className = "banner bad";
      banner.textContent = "HTTPS no está disponible. El modo touch sigue funcionando por HTTP.";
    }
  }

  async function refresh() {
    try {
      const [status, net] = await Promise.all([
        VT.apiGet("/api/status"),
        VT.apiGet("/api/network"),
      ]);
      network = net;
      const backend = status.backend || {};
      VT.setStatus(
        statusEl,
        backend.available ? "Servidor activo" : "Backend no disponible",
        backend.available ? "ok" : "bad"
      );
      setText("backend", `${backend.name || "—"} · ${backend.message || ""}`);
      setText("clients", `${status.clients.control} volante(s) · ${status.clients.dashboard} dashboard(s)`);
      setText("version", status.version);
      setText("https", status.https ? "Activo" : "No disponible");
      setText("hostname", net.hostname);
      setText("ips", (net.ips || []).join(", "));
      setText("http-url", net.http_url || "—");
      setText("https-url", net.https_url || "—");
      if (!network.https_url) target = "http";
      updateQr();
      showBanner();
    } catch (error) {
      VT.setStatus(statusEl, "Sin conexión", "bad");
      banner.className = "banner bad";
      banner.textContent = "No se pudo hablar con el servidor. Revisá que Volante Telemetría esté abierto en la PC.";
    }
  }

  document.querySelectorAll("[data-target]").forEach((button) => {
    button.addEventListener("click", () => {
      target = button.dataset.target;
      updateQr();
    });
  });

  refresh();
  setInterval(refresh, 3000);
})();
