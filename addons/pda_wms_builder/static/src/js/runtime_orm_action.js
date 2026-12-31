/** @odoo-module **/

import { registry } from "@web/core/registry";

// CC-04 只注册一次通用处理器；目标 Model/Method 永远由服务端 Action Definition 解析。
registry.category("pda_builder_runtime_actions").add("orm", {
    async execute(runtime, call, { requestKey }) {
        const values = runtime.resolveValue({
            record_ids: call.record_ids || [],
            args: call.args || [],
            kwargs: call.kwargs || {},
        });
        if (!Array.isArray(values.record_ids) || !Array.isArray(values.args)
            || !values.kwargs || typeof values.kwargs !== "object"
            || Array.isArray(values.kwargs)) {
            throw new Error("The ORM Action input mapping is invalid.");
        }
        const outcome = await runtime.orm.call(
            "pda.wms.builder.runtime.service",
            "execute_orm_action",
            [
                runtime.variables.app.key,
                runtime.variables.page.key,
                runtime.variables.app.version,
                call.key,
                call.version,
                values.record_ids,
                values.args,
                values.kwargs,
                requestKey,
            ],
        );
        if (!outcome?.ok) {
            throw new Error(outcome?.error?.message || "The ORM Action could not be completed.");
        }
        return outcome.result;
    },
});
