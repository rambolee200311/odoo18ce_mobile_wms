/** @odoo-module **/

import { registry } from "@web/core/registry";
import { runDatabaseScript } from "./custom_script_sandbox";

const add = (category, key, value) => {
    const entries = registry.category(category);
    if (!entries.contains(key)) entries.add(key, value);
};

add("pda_runtime_validators", "tv02_count_positive", {
    metadata: {
        label: "Positive count quantity",
        description: "Counted quantity must be greater than zero.",
        parameters: { allowDecimals: { type: "boolean", default: true } },
    },
    validate(value, params = {}) {
        const number = Number(value);
        const valid = Number.isFinite(number) && number > 0 && (params.allowDecimals !== false || Number.isInteger(number));
        return { valid, message: valid ? "" : "Enter a positive count quantity." };
    },
});

add("pda_runtime_validators", "tv02_isolated_js", {
    metadata: {
        label: "Reviewed database JavaScript in isolated worker",
        description: "Runs an administrator-reviewed script with JSON-only values inside an opaque-origin iframe Worker.",
        parameters: {
            script_key: { type: "string", required: true },
            input: { type: "object", default: {} },
        },
    },
    async validate(value, params = {}, context = {}) {
        const runtime = context.runtime;
        const plugin = runtime?.resolvePath(`state.js_plugins.${params.script_key}`);
        if (!plugin) throw new Error(`JavaScript plugin '${params.script_key}' was not loaded`);
        const result = await runDatabaseScript(plugin, value, params.input || {}, context);
        return result && typeof result === "object" ? result : { valid: Boolean(result) };
    },
});

add("pda_runtime_actions", "tv02_script", {
    metadata: {
        label: "Run reviewed database JavaScript",
        description: "Runs a page-configured, administrator-reviewed script and binds its JSON result.",
        parameters: {
            script_key: { type: "string", required: true },
            value: { type: "any", required: true },
            params: { type: "object", default: {} },
            bind: { type: "string", default: "state.js_result" },
        },
    },
    async execute(runtime, call) {
        const plugin = runtime.resolvePath(`state.js_plugins.${call.script_key}`);
        if (!plugin) throw new Error(`JavaScript plugin '${call.script_key}' was not loaded`);
        const value = runtime.resolveValue(call.value);
        const params = runtime.resolveValue(call.params || {});
        const result = await runDatabaseScript(plugin, value, params, { runtime });
        runtime.writePath(call.bind || "state.js_result", result);
        return result;
    },
});

add("pda_runtime_conditions", "tv02_count_candidate", {
    metadata: {
        label: "Cycle count barcode candidate",
        parameters: { kind: { type: "selection", required: true, default: "location" } },
    },
    evaluate(runtime, condition) {
        return (runtime.resolvePath("result.candidates") || []).some((candidate) => candidate.type === condition.kind);
    },
});

add("pda_runtime_merges", "tv02_count_accumulate", {
    metadata: {
        label: "Cycle count preview total",
        parameters: { maximum: { type: "number", default: 100000 } },
    },
    apply(current, next, options = {}) {
        const total = Number(current || 0) + Number(next || 0);
        const maximum = Number(options.maximum ?? 100000);
        if (!Number.isFinite(total) || total > maximum) throw new Error(`Count preview cannot exceed ${maximum}.`);
        return total;
    },
});

add("pda_runtime_parsers", "tv02_cycle_count_sheet", {
    metadata: {
        label: "Cycle count ticket barcode",
        parameters: { prefix: { type: "string", default: "CC:" } },
    },
    parse(value, runtime) {
        const prefix = runtime.page?.parsers?.cycle_count_prefix || "CC:";
        const raw = value.trim();
        if (!raw.startsWith(prefix)) return null;
        const ticketCode = raw.slice(prefix.length).trim();
        return ticketCode ? { format: "cycle_count_ticket", value: { ticket_code: ticketCode } } : null;
    },
});

add("pda_runtime_actions", "cycle_count", {
    metadata: {
        label: "Cycle count state actions",
        parameters: {
            key: { type: "selection", required: true },
            options: { type: "object", default: {} },
        },
    },
    execute(runtime, call) {
        const options = runtime.resolveValue(call.options || {});
        const result = runtime.resolvePath("result") || {};
        switch (call.key) {
            case "load_tickets":
                runtime.writePath("state.tickets", result || []);
                return result;
            case "apply_snapshot":
                runtime.writePath("state.ticket", result.ticket || runtime.resolvePath("state.ticket"));
                runtime.writePath("state.plan", result.plan || []);
                runtime.writePath("state.facts", result.facts || []);
                runtime.writePath("state.differences", result.differences || []);
                runtime.writePath("state.totals", result.totals || {});
                if (result.lock?.session_token) runtime.writePath("state.session_token", result.lock.session_token);
                return result;
            case "select_candidate": {
                const candidate = (runtime.resolvePath("result.candidates") || []).find((item) => item.type === options.kind);
                if (!candidate) throw new Error(`No ${options.kind} candidate was returned.`);
                runtime.writePath("state.candidate", candidate);
                return candidate;
            }
            case "set_location":
                runtime.writePath("state.scope.location_id", result.location_id);
                runtime.writePath("state.scope.location", result.location);
                runtime.writePath("state.scope.package_id", false);
                runtime.writePath("state.scope.package", "");
                runtime.writePath("state.product", null);
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                return result;
            case "set_package":
                runtime.writePath("state.scope.location_id", result.location_id);
                runtime.writePath("state.scope.location", result.location);
                runtime.writePath("state.scope.package_id", result.package_id);
                runtime.writePath("state.scope.package", result.package);
                runtime.writePath("state.product", null);
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                return result;
            case "set_product":
                runtime.writePath("state.product", result);
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                runtime.writePath("state.scan_label", result.tracking === "serial" ? "Scan a serial number" : "Scan a Lot/SN or enter a count");
                runtime.focusNode(result.tracking === "serial" ? "scan" : "count_capture");
                return result;
            case "set_lot": {
                const candidate = runtime.resolvePath("state.candidate");
                const product = runtime.resolvePath("state.product");
                if (!product || product.tracking !== "lot") throw new Error("Select a Lot tracked product first.");
                if (candidate.product_id && candidate.product_id !== product.id) throw new Error("This Lot belongs to another product.");
                runtime.writePath("state.pending.lot_id", candidate.id || false);
                runtime.writePath("state.pending.lot", candidate.name || candidate.value || "");
                runtime.writePath("state.pending.dirty", true);
                runtime.focusNode("count_capture");
                return candidate;
            }
            case "record_input":
                runtime.writePath(`state.pending.${runtime.variables.event.field}`, runtime.variables.event.value);
                runtime.writePath("state.pending.dirty", true);
                return runtime.variables.event;
            case "clear_pending":
                runtime.writePath("state.pending", { lot_id: false, lot: "", quantity: null, dirty: false });
                runtime.focusNode("scan");
                return { cleared: true };
            case "persist_token":
                if (runtime.resolvePath("state.session_token")) {
                    window.localStorage.setItem(`tv02-count:${runtime.resolvePath("state.ticket.code")}`, runtime.resolvePath("state.session_token"));
                }
                return { saved: true };
            case "restore_token": {
                const ticketCode = runtime.resolvePath("state.ticket_code");
                runtime.writePath("state.resume_token", window.localStorage.getItem(`tv02-count:${ticketCode}`) || "");
                return { restored: Boolean(runtime.resolvePath("state.resume_token")) };
            }
            case "clear_token": {
                const ticketCode = runtime.resolvePath("state.ticket.code") || runtime.resolvePath("state.ticket_code");
                if (ticketCode) window.localStorage.removeItem(`tv02-count:${ticketCode}`);
                return { cleared: true };
            }
            default:
                throw new Error(`Cycle count action '${call.key}' is not registered.`);
        }
    },
});
