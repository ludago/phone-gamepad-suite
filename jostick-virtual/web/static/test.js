(() => {
  "use strict";
  const $ = VT.$;
  const btnNames = ["a","b","x","y","lb","rb","back","start","guide","l3","r3","dpad_up","dpad_down","dpad_left","dpad_right"];
  const btnWrap = $("#buttons");
  btnNames.forEach(n => { const s = document.createElement("span"); s.className = "btnstate"; s.id = "btn-" + n; s.textContent = n; btnWrap.appendChild(s); });

  function setAxis(id, v, centered=true) {
    const pct = centered ? ((v + 1) / 2 * 100) : (v * 100);
    $("#" + id + "b").style.width = Math.max(0, Math.min(100, pct)) + "%";
    $("#" + id + "v").textContent = v.toFixed(3);
  }

  VT.connect("/ws/dashboard", {
    onStatus: (s) => $("#ws").textContent = s,
    onMessage: (msg) => {
      if (!msg || msg.t !== "state") return;
      const st = msg.state || {};
      $("#backend").textContent = `${msg.backend?.name || "-"} — ${msg.backend?.message || ""}`;
      $("#clients").textContent = String(msg.clients?.control ?? 0);
      $("#age").textContent = msg.last_control_age == null ? "—" : msg.last_control_age + "s";
      setAxis("lx", st.lx || 0); setAxis("ly", st.ly || 0); setAxis("rx", st.rx || 0); setAxis("ry", st.ry || 0);
      setAxis("lt", st.lt || 0, false); setAxis("rt", st.rt || 0, false);
      const b = st.buttons || {};
      btnNames.forEach(n => $("#btn-" + n).classList.toggle("on", !!b[n]));
    }
  });

  async function loadLogs() {
    try { const r = await VT.apiGet("/api/logs?lines=120"); $("#logs").textContent = (r.lines || []).join("\n") || "(sin logs)"; }
    catch (e) { $("#logs").textContent = String(e); }
  }
  $("#refresh-logs").addEventListener("click", loadLogs);
  loadLogs();
})();
