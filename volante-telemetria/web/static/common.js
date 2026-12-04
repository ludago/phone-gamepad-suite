/* Utilidades compartidas por todas las páginas. */
(() => {
  "use strict";

  const VT = {};

  VT.$ = (selector, root = document) => root.querySelector(selector);
  VT.$$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  VT.clamp = (value, low, high) => Math.max(low, Math.min(high, value));
  VT.lerp = (a, b, t) => a + (b - a) * t;
  VT.round = (value, digits = 2) => Number(value).toFixed(digits);
  VT.isSecure = () => window.isSecureContext === true;

  VT.clientId = () => {
    let id = localStorage.getItem("vt_client_id");
    if (!id) {
      id = "phone-" + Math.random().toString(36).slice(2, 8);
      localStorage.setItem("vt_client_id", id);
    }
    return id;
  };

  VT.apiGet = async (url, timeoutMs = 4000) => {
    const controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    try {
      const response = await fetch(url, { cache: "no-store", signal: controller?.signal });
      if (!response.ok) throw new Error(`HTTP ${response.status} en ${url}`);
      return await response.json();
    } finally {
      if (timer) clearTimeout(timer);
    }
  };

  VT.apiPost = async (url, body) => {
    const response = await fetch(url, {
      method: "POST",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.text || data.message || `HTTP ${response.status}`);
    return data;
  };

  VT.setStatus = (element, text, kind = "") => {
    if (!element) return;
    element.textContent = text;
    element.className = "pill " + kind;
    let dot = element.querySelector(".dot");
    if (!dot) {
      dot = document.createElement("span");
      dot.className = "dot";
      element.prepend(dot);
    }
  };

  VT.toast = (message, kind = "", duration = 2600) => {
    let toast = document.getElementById("vt-toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.id = "vt-toast";
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.className = "toast show " + kind;
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => {
      toast.className = "toast " + kind;
    }, duration);
  };

  VT.haptic = (pattern = 18) => {
    if (navigator.vibrate) {
      try { navigator.vibrate(pattern); } catch (_) {}
    }
  };

  VT.formatAge = (seconds) => {
    if (seconds === null || seconds === undefined) return "—";
    if (seconds < 1) return `${Math.round(seconds * 1000)} ms`;
    return `${seconds.toFixed(1)} s`;
  };

  VT.copyText = async (text) => {
    try {
      await navigator.clipboard.writeText(text);
      VT.toast("Copiado", "ok");
    } catch (_) {
      VT.toast("No se pudo copiar", "bad");
    }
  };

  VT.setupFullscreen = (button) => {
    if (!button) return;
    const base = button.textContent;
    const update = () => {
      const active = !!document.fullscreenElement;
      if (button.dataset.icon) {
        button.title = active ? "Salir de pantalla completa" : "Pantalla completa";
        button.classList.toggle("active", active);
      } else {
        button.textContent = active ? "Salir" : base;
      }
    };
    button.addEventListener("click", async () => {
      try {
        if (!document.fullscreenElement) {
          await document.documentElement.requestFullscreen();
          try { await screen.orientation.lock("landscape"); } catch (_) {}
        } else {
          await document.exitFullscreen();
        }
      } catch (error) {
        VT.toast("Pantalla completa no disponible", "bad");
      }
      update();
    });
    document.addEventListener("fullscreenchange", update);
    update();
  };

  let wakeLock = null;
  VT.requestWakeLock = async () => {
    if (!("wakeLock" in navigator)) return null;
    try {
      wakeLock = await navigator.wakeLock.request("screen");
      wakeLock.addEventListener("release", () => { wakeLock = null; });
      return wakeLock;
    } catch (_) {
      return null;
    }
  };
  document.addEventListener("visibilitychange", async () => {
    if (document.visibilityState === "visible" && !wakeLock) {
      await VT.requestWakeLock();
    }
  });

  class SocketClient {
    constructor(path, handlers = {}) {
      this.path = path;
      this.handlers = handlers;
      this.ws = null;
      this.opened = false;
      this.manual = false;
      this.backoff = 500;
      this.pingTimer = null;
      this.pingId = 0;
      this.pings = new Map();
      this.reconnectTimer = null;
    }

    get url() {
      const scheme = location.protocol === "https:" ? "wss://" : "ws://";
      return scheme + location.host + this.path;
    }

    connect() {
      this.manual = false;
      this._clearReconnect();
      this.handlers.onStatus?.("connecting");
      try {
        this.ws = new WebSocket(this.url);
      } catch (_) {
        this._scheduleReconnect();
        return;
      }
      this.ws.onopen = () => {
        this.opened = true;
        this.backoff = 500;
        this.handlers.onStatus?.("open");
        this.handlers.onOpen?.();
        this._startPing();
      };
      this.ws.onmessage = (event) => {
        let data;
        try { data = JSON.parse(event.data); } catch (_) { return; }
        if (data.t === "pong") {
          const sent = this.pings.get(data.id);
          if (sent !== undefined) {
            this.pings.delete(data.id);
            this.handlers.onLatency?.(Math.max(0, performance.now() - sent));
          }
          return;
        }
        this.handlers.onMessage?.(data);
      };
      this.ws.onclose = () => {
        this.opened = false;
        this._stopPing();
        this.handlers.onStatus?.("closed");
        this.handlers.onClose?.();
        if (!this.manual) this._scheduleReconnect();
      };
      this.ws.onerror = () => {
        try { this.ws.close(); } catch (_) {}
      };
    }

    send(payload) {
      if (!this.opened || !this.ws) return false;
      try {
        this.ws.send(JSON.stringify(payload));
        return true;
      } catch (_) {
        return false;
      }
    }

    ping() {
      if (!this.opened) return;
      const id = ++this.pingId;
      this.pings.set(id, performance.now());
      this.send({ t: "ping", id });
    }

    close() {
      this.manual = true;
      this._clearReconnect();
      this._stopPing();
      if (this.ws) {
        try { this.ws.close(); } catch (_) {}
      }
      this.ws = null;
      this.opened = false;
    }

    _startPing() {
      this._stopPing();
      this.ping();
      this.pingTimer = setInterval(() => this.ping(), 2000);
    }

    _stopPing() {
      if (this.pingTimer) clearInterval(this.pingTimer);
      this.pingTimer = null;
      this.pings.clear();
    }

    _scheduleReconnect() {
      this._clearReconnect();
      this.handlers.onStatus?.("closed");
      this.reconnectTimer = setTimeout(() => {
        this.backoff = Math.min(5000, Math.round(this.backoff * 1.6));
        this.connect();
      }, this.backoff);
    }

    _clearReconnect() {
      if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  VT.connect = (path, handlers) => {
    const client = new SocketClient(path, handlers);
    client.connect();
    return client;
  };

  window.VT = VT;
})();
