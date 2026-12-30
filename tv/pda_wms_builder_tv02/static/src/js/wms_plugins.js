/** @odoo-module **/

import { registry } from "@web/core/registry";
import { runDatabaseScript } from "./custom_js_sandbox";

const add = (category, key, value) => {
    const bucket = registry.category(category);
    if (!bucket.contains(key)) bucket.add(key, value);
};

const conditions = registry.category("pda_runtime_conditions");
add("pda_runtime_conditions", "candidate", {
    metadata: { label: "Barcode candidate", parameters: { kind: { type: "selection", required: true } } },
    evaluate(runtime, condition) {
        return (runtime.resolvePath("result.candidates") || []).some((item) => item.type === condition.kind);
    },
});
add("pda_runtime_conditions", "candidate_matches_product", {
    metadata: { label: "Candidate belongs to current product", parameters: {} },
    evaluate(runtime) {
        const productId = runtime.resolvePath("state.product.id");
        return (runtime.resolvePath("result.candidates") || []).some((candidate) =>
            ["lot", "tracking_candidate"].includes(candidate.type) && candidate.product_id === productId
        );
    },
});
add("pda_runtime_conditions", "parser_format", {
    metadata: { label: "Parsed barcode format", parameters: { format: { type: "string", required: true } } },
    evaluate(runtime, condition) { return runtime.resolvePath("event.parsed.format") === condition.format; },
});

const validators = registry.category("pda_runtime_validators");
const validator = (key, label, validate, parameters) => add("pda_runtime_validators", key, {
    metadata: { label, parameters }, validate,
});
validator("required", "Required", (value) => ({ valid: value !== undefined && value !== null && value !== "" }), {});
validator("positive", "Positive number", (value) => ({ valid: Number.isFinite(Number(value)) && Number(value) > 0, message: "Enter a quantity greater than zero." }), {});
validator("integer", "Integer", (value) => ({ valid: Number.isInteger(Number(value)), message: "Enter a whole number." }), {});
validator("range", "Numeric range", (value, params) => ({ valid: Number(value) >= params.min && Number(value) <= params.max, message: `Enter a value from ${params.min} to ${params.max}.` }), { min: { type: "number", required: true }, max: { type: "number", required: true } });
validator("duplicate", "Reject duplicate values", (value, params, context) => {
    const values = Array.isArray(value) ? value : context.values;
    return { valid: Array.isArray(values) && new Set(values).size === values.length, message: "Duplicate values are not allowed." };
}, { values: { type: "array" } });
validator("database_js", "Database-configured JavaScript", async (value, params, context) => {
    const plugin = context.runtime.resolvePath(`state.js_plugins.${params.script_key}`);
    if (!plugin) throw new Error(`JavaScript plugin '${params.script_key}' was not loaded`);
    const result = await runDatabaseScript(plugin, value, params.input || {}, context);
    return result && typeof result === "object" ? result : { valid: Boolean(result) };
}, { script_key: { type: "string", required: true }, input: { type: "object" } });

const merges = registry.category("pda_runtime_merges");
add("pda_runtime_merges", "sum", { metadata: { label: "Add quantities", parameters: {} }, apply(current, next) { return Number(current || 0) + Number(next || 0); } });
add("pda_runtime_merges", "replace", { metadata: { label: "Replace", parameters: {} }, apply(_current, next) { return next; } });
add("pda_runtime_merges", "append", { metadata: { label: "Append list", parameters: {} }, apply(current, next) { return [...(Array.isArray(current) ? current : []), ...(Array.isArray(next) ? next : [next])]; } });
add("pda_runtime_merges", "reject_duplicate", { metadata: { label: "Append without duplicates", parameters: {} }, apply(current, next) {
    const existing = Array.isArray(current) ? current : [];
    const additions = Array.isArray(next) ? next : [next];
    if (additions.some((item) => existing.includes(item)) || new Set(additions).size !== additions.length) throw new Error("Duplicate values are not allowed.");
    return [...existing, ...additions];
} });
add("pda_runtime_merges", "custom_script", { metadata: { label: "Database JavaScript", parameters: { script_key: { type: "string" } } }, async apply(current, next, options, runtime) {
    const script = runtime.resolvePath(`state.js_plugins.${options.script_key}`);
    if (!script) throw new Error(`JavaScript plugin '${options.script_key}' was not loaded`);
    return runDatabaseScript(script, { current, next }, options.params || {}, { operation: runtime.resolvePath("state.operation") });
} });

const actions = registry.category("pda_runtime_actions");
add("pda_runtime_actions", "wms", {
    metadata: {
        label: "WMS interaction actions",
        parameters: { key: { type: "selection", required: true }, params: { type: "object" } },
    },
    async execute(runtime, call) {
        const params = runtime.resolveValue(call.params || {});
        switch (call.key) {
            case "restore_session": {
                const token = window.localStorage.getItem(`pda-tv02:${params.operation_code}`) || "";
                runtime.writePath("state.resume_token", token);
                return { restored: Boolean(token) };
            }
            case "persist_session":
                if (params.session_token) window.localStorage.setItem(`pda-tv02:${params.operation_code}`, params.session_token);
                return { saved: Boolean(params.session_token) };
            case "clear_session":
                window.localStorage.removeItem(`pda-tv02:${params.operation_code}`);
                return { cleared: true };
            case "select_candidate": {
                const candidates = runtime.resolvePath("result.candidates") || [];
                const candidate = candidates.find((item) => item.type === params.kind);
                if (!candidate) throw new Error(`No ${params.kind} barcode candidate was returned.`);
                runtime.writePath("state.selected_candidate", candidate);
                return candidate;
            }
            case "reset_lower_scope":
                runtime.writePath("state.product", null);
                runtime.writePath("state.selected_candidate", null);
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                runtime.writePath("state.scan_label", "Scan a barcode");
                return { reset: true };
            case "product_changed": {
                const product = runtime.resolvePath("state.product");
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                runtime.writePath("state.scan_label", product?.tracking === "serial" ? "Scan a serial number" : product?.tracking === "lot" ? "Scan a lot number" : "Scan a barcode");
                if (product?.tracking === "lot" || product?.tracking === "none") runtime.focusNode("tracking");
                else runtime.focusNode("scan");
                return product || {};
            }
            case "set_pending_lot": {
                const candidate = runtime.resolvePath("state.selected_candidate");
                const product = runtime.resolvePath("state.product");
                if (!product || product.tracking !== "lot") throw new Error("Scan a lot tracked product first.");
                if (candidate.product_id && candidate.product_id !== product.id) throw new Error("This Lot belongs to a different product.");
                runtime.writePath("state.pending.lot_id", candidate.id || false);
                runtime.writePath("state.pending.lot", candidate.name || candidate.value || "");
                runtime.writePath("state.pending.dirty", true);
                runtime.focusNode("tracking");
                return candidate;
            }
            case "track_input": {
                const detail = runtime.variables.event || {};
                runtime.writePath(`state.pending.${detail.field}`, detail.value);
                runtime.writePath("state.pending.dirty", true);
                return { field: detail.field, value: detail.value };
            }
            case "clear_pending":
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                runtime.focusNode("scan");
                return { cleared: true };
            case "apply_snapshot": {
                const snapshot = runtime.resolvePath("result");
                if (!snapshot || !snapshot.operation) throw new Error("The ORM action did not return an operation snapshot.");
                runtime.writePath("state.snapshot", snapshot);
                runtime.writePath("state.plan", snapshot.plan || []);
                runtime.writePath("state.facts", snapshot.facts || []);
                runtime.writePath("state.differences", snapshot.differences || []);
                runtime.writePath("state.totals", snapshot.totals || {});
                runtime.writePath("state.operation", snapshot.operation);
                if (snapshot.lock?.session_token) runtime.writePath("state.session_token", snapshot.lock.session_token);
                return snapshot;
            }
            case "load_js_plugins": {
                const response = await runtime.orm.call("pda.runtime.executor", "execute_action", ["tv02.js.bundle", [params.keys || []], {}, []]);
                runtime.writePath("state.js_plugins", response.result || {});
                return response.result || {};
            }
            case "choose_gs1": {
                const result = runtime.resolvePath("result");
                if (!result?.product || !result?.lot) throw new Error("The GS1 resolver returned an incomplete product and lot.");
                runtime.writePath("state.product", result.product);
                runtime.writePath("state.selected_candidate", result.lot);
                runtime.writePath("state.pending", { lot_id: result.lot.id, lot: result.lot.name, quantity: null, dirty: true });
                runtime.focusNode("tracking");
                return result;
            }
            default:
                throw new Error(`WMS interaction action '${call.key}' is not registered.`);
        }
    },
});

const parsers = registry.category("pda_runtime_parsers");
add("pda_runtime_parsers", "tv02_multi_sn", {
    metadata: { label: "TV-02 JSON multi-serial", parameters: { format: "JSON {product,sns}" } },
    parse(value) {
        if (!value.trim().startsWith("{")) return null;
        let payload;
        try { payload = JSON.parse(value); } catch { return null; }
        if (typeof payload?.product !== "string" || !Array.isArray(payload?.sns) || !payload.sns.length || payload.sns.length > 100 || payload.sns.some((item) => typeof item !== "string")) return null;
        return { format: "multi_sn", value: { product: payload.product, sns: payload.sns } };
    },
});
add("pda_runtime_parsers", "tv02_gs1", {
    metadata: { label: "GS1 AI 01/10", parameters: { ai: ["01", "10"] } },
    parse(value) {
        const raw = value.replace(/^\]C1/, "");
        const parenthesized = raw.match(/^\(01\)(\d{14})\(10\)([\s\S]+)$/);
        if (parenthesized) return { format: "gs1", value: { gtin: parenthesized[1], lot: parenthesized[2].replace(/[\x1d\r\n]+$/, "") } };
        const ai = raw.match(/^01(\d{14})10([\s\S]+)$/);
        if (ai) return { format: "gs1", value: { gtin: ai[1], lot: ai[2].replace(/[\x1d\r\n]+$/, "") } };
        return null;
    },
});

for (const [category, key] of [
    ["pda_runtime_components", "ProductTrackingInput"],
    ["pda_runtime_components", "PlanFactBoard"],
]) {
    // WMS component code registers these entries. This loop only ensures Registry categories exist.
    registry.category(category);
}
