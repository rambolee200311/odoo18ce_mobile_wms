/** @odoo-module **/

import { registry } from "@web/core/registry";

const actions = registry.category("pda_runtime_actions");

actions.add("orm", {
    async execute(runtime, call) {
        const args = runtime.resolveValue(call.args || []);
        const kwargs = runtime.resolveValue(call.kwargs || {});
        const recordIds = runtime.resolveValue(call.record_ids || []);
        const response = await runtime.orm.call(
            "pda.runtime.executor", "execute_action", [call.key, args, kwargs, recordIds]
        );
        return response.result;
    },
});

actions.add("local", {
    async execute(runtime, call) {
        const params = runtime.resolveValue(call.params || {});
        switch (call.key) {
            case "set":
                runtime.writePath(params.path, params.value);
                return params.value;
            case "message":
                runtime.showMessage(params.text || "", params.tone || "info");
                return { shown: true };
            case "focus":
                runtime.focusNode(params.node || "scan");
                return { focused: params.node || "scan" };
            case "navigate":
                if (!runtime.page?.allowed_pages?.includes(params.page)) {
                    throw new Error("The requested PDA page is not allowed by this page definition.");
                }
                await runtime.loadPage(params.page);
                return { page: params.page };
            case "merge": {
                const merge = registry.category("pda_runtime_merges").get(params.strategy, null);
                if (!merge) throw new Error(`Merge strategy '${params.strategy}' is not registered`);
                const current = runtime.resolvePath(params.target);
                const next = runtime.resolveValue(params.value);
                const merged = await merge.apply(current, next, params.options || {}, runtime);
                runtime.writePath(params.target, merged);
                return merged;
            }
            default:
                throw new Error(`Local action '${call.key}' is not supported`);
        }
    },
});
