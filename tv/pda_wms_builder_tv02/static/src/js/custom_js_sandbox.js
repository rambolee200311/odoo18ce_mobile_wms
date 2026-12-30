/** @odoo-module **/

function jsonValue(value, label) {
    const encoded = JSON.stringify(value ?? null);
    if (encoded === undefined || encoded.length > 256 * 1024) throw new Error(`${label} exceeds the sandbox payload limit`);
    return JSON.parse(encoded);
}

export function runDatabaseScript(plugin, value, params = {}, context = {}) {
    if (!plugin || typeof plugin.code !== "string" || plugin.code.length > 10000) {
        return Promise.reject(new Error("The registered JavaScript plugin is invalid or too large."));
    }
    const safeValue = jsonValue(value, "Plugin input");
    const safeParams = jsonValue(params, "Plugin parameters");
    const safeContext = jsonValue({
        operation: context.operation || context.runtime?.resolvePath?.("state.operation") || null,
        event: context.runtime?.variables?.event?.type || null,
    }, "Plugin context");
    const source = `
        "use strict";
        for (const name of ["fetch", "XMLHttpRequest", "WebSocket", "EventSource", "importScripts", "Worker", "SharedWorker", "indexedDB", "caches", "openDatabase"]) {
            try { Object.defineProperty(self, name, { value: undefined, configurable: false, writable: false }); } catch (_) {}
        }
        const report = self.postMessage.bind(self);
        try { Object.defineProperty(self, "postMessage", { value: undefined, configurable: false, writable: false }); } catch (_) {}
        const run = async (value, params, context) => { ${plugin.code}\n };
        self.onmessage = async (event) => {
            try {
                const result = await run(event.data.value, event.data.params, event.data.context);
                const encoded = JSON.stringify(result ?? null);
                if (encoded.length > 262144) throw new Error("Plugin result exceeds 256 KB");
                report({ ok: true, result: JSON.parse(encoded) });
            } catch (error) {
                report({ ok: false, error: String(error && error.message || error).slice(0, 512) });
            }
        };
    `;
    const blobUrl = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
    return new Promise((resolve, reject) => {
        let settled = false;
        const worker = new Worker(blobUrl, { name: `pda-tv02-${plugin.key || "script"}` });
        const finish = (callback, value) => {
            if (settled) return;
            settled = true;
            clearTimeout(timer);
            worker.terminate();
            URL.revokeObjectURL(blobUrl);
            callback(value);
        };
        const timer = setTimeout(() => finish(reject, new Error(`JavaScript plugin timed out after ${plugin.timeout_ms} ms`)), plugin.timeout_ms);
        worker.onmessage = (event) => {
            if (event.data?.ok) finish(resolve, event.data.result);
            else finish(reject, new Error(event.data?.error || "JavaScript plugin failed"));
        };
        worker.onerror = (event) => {
            event.preventDefault?.();
            finish(reject, new Error(event.message || "JavaScript plugin worker failed"));
        };
        worker.onmessageerror = () => finish(reject, new Error("JavaScript plugin returned an unreadable result"));
        worker.postMessage({ value: safeValue, params: safeParams, context: safeContext });
    });
}
