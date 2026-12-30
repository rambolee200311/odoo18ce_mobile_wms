/** @odoo-module **/

function jsonValue(value, label) {
    const encoded = JSON.stringify(value ?? null);
    if (encoded === undefined || encoded.length > 256 * 1024) {
        throw new Error(`${label} exceeds the script payload limit.`);
    }
    return JSON.parse(encoded);
}

const SANDBOX_HTML = `<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval' blob:; worker-src blob:; connect-src 'none'; img-src 'none'; media-src 'none'; object-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'; navigate-to 'none'">
<script>
addEventListener("message", function boot(event) {
  if (event.source !== parent || event.data?.type !== "pda-plugin-start" || typeof event.data.nonce !== "string") return;
  removeEventListener("message", boot);
  const nonce = event.data.nonce;
  const workerSource = \`"use strict";
    const deliver = self.postMessage.bind(self);
    for (const name of ["XMLHttpRequest", "WebSocket", "EventSource", "importScripts", "Worker", "SharedWorker", "indexedDB", "caches", "openDatabase"]) {
      try { Object.defineProperty(self, name, { value: undefined, configurable: false, writable: false }); } catch (_) {}
    }
    try { Object.defineProperty(self, "postMessage", { value: undefined, configurable: false, writable: false }); } catch (_) {}
    self.onmessage = async (message) => {
      try {
        const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
        const run = new AsyncFunction("value", "params", "context", message.data.code);
        const result = await run(message.data.value, message.data.params, message.data.context);
        const serialized = JSON.stringify(result ?? null);
        if (serialized.length > 262144) throw new Error("Plugin result exceeds 256 KB.");
        deliver({ ok: true, result: JSON.parse(serialized) });
      } catch (error) {
        deliver({ ok: false, error: String(error?.message || error).slice(0, 512) });
      }
    };
  \`;
  const url = URL.createObjectURL(new Blob([workerSource], { type: "text/javascript" }));
  const worker = new Worker(url, { name: "pda-tv02-isolated-plugin" });
  URL.revokeObjectURL(url);
  worker.onmessage = (message) => {
    parent.postMessage({ type: "pda-plugin-result", nonce, payload: message.data }, "*");
    worker.terminate();
  };
  worker.onerror = (error) => {
    error.preventDefault?.();
    parent.postMessage({ type: "pda-plugin-result", nonce, payload: { ok: false, error: "Plugin worker failed." } }, "*");
    worker.terminate();
  };
  worker.postMessage(event.data.payload);
});
<\/script>`;

/**
 * Execute a database script in a dedicated worker created by an opaque-origin iframe.
 * This blocks ordinary document/host access and network fetch under CSP and keeps an
 * infinite loop off the app event loop. It is still not a process-level sandbox against
 * browser vulnerabilities; database-authored code must remain administrator-reviewed.
 */
export function runDatabaseScript(plugin, value, params = {}, context = {}) {
    if (!plugin || typeof plugin.code !== "string" || plugin.code.length > 10000) {
        return Promise.reject(new Error("The registered JavaScript plugin is invalid or too large."));
    }
    let safeValue, safeParams, safeContext;
    try {
        safeValue = jsonValue(value, "Plugin input");
        safeParams = jsonValue(params, "Plugin parameters");
        safeContext = jsonValue({
            operation: context.operation || context.runtime?.resolvePath?.("state.operation") || null,
            event: context.runtime?.variables?.event?.type || null,
        }, "Plugin context");
    } catch (error) {
        return Promise.reject(error);
    }
    const timeoutMs = Math.max(1, Math.min(Number(plugin.timeout_ms) || 150, 1000));
    return new Promise((resolve, reject) => {
        const frame = document.createElement("iframe");
        frame.setAttribute("sandbox", "allow-scripts");
        frame.setAttribute("aria-hidden", "true");
        frame.tabIndex = -1;
        frame.style.cssText = "position:fixed;width:0;height:0;border:0;left:-10000px;top:-10000px";
    let settled = false;
    const nonce = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
        const cleanup = () => {
            clearTimeout(timer);
            window.removeEventListener("message", receive);
            frame.remove();
        };
        const finish = (callback, result) => {
            if (settled) return;
            settled = true;
            cleanup();
            callback(result);
        };
        const timer = setTimeout(() => finish(reject, new Error(`JavaScript plugin timed out after ${timeoutMs} ms.`)), timeoutMs);
        const receive = (event) => {
            if (event.source !== frame.contentWindow || event.data?.type !== "pda-plugin-result" || event.data.nonce !== nonce) {
                return;
            }
            if (event.data.payload?.ok) finish(resolve, event.data.payload.result);
            else finish(reject, new Error(event.data.payload?.error || "JavaScript plugin failed."));
        };
        window.addEventListener("message", receive);
        frame.addEventListener("load", () => {
            if (settled || !frame.contentWindow) return;
            frame.contentWindow.postMessage({
                type: "pda-plugin-start",
                nonce,
                payload: { code: plugin.code, value: safeValue, params: safeParams, context: safeContext },
            }, "*");
        }, { once: true });
        frame.addEventListener("error", () => finish(reject, new Error("The isolated plugin frame failed to load.")), { once: true });
        frame.srcdoc = SANDBOX_HTML;
        document.body.appendChild(frame);
    });
}
