import { expect, test } from "@odoo/hoot";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import { registry } from "@web/core/registry";
import { PdaRuntime } from "@pda_wms_builder_tv01/js/runtime";
import { CycleCountCapture, CountTicketPicker } from "../src/js/cycle_count_components";

const components = registry.category("pda_runtime_components");
const validators = registry.category("pda_runtime_validators");
const conditions = registry.category("pda_runtime_conditions");
const actions = registry.category("pda_runtime_actions");
const merges = registry.category("pda_runtime_merges");
const parsers = registry.category("pda_runtime_parsers");

test("the independent addon contributes component and composite registrations", async () => {
    expect(components.contains("CountTicketPicker")).toBe(true);
    expect(components.contains("CycleCountCapture")).toBe(true);
    expect(typeof components.get("CountTicketPicker")).toBe("function");
    expect(typeof components.get("CycleCountCapture")).toBe("function");
    const selected = [];
    const runtime = { resolveValue: (value) => value, emit: (_node, event, detail) => selected.push({ event, detail }) };
    await mountWithCleanup(CountTicketPicker, { props: {
        node: { id: "picker", props: { title: "Choose", tickets: [{ id: 1, code: "TV-CC-01", name: "Count one", state: "draft" }] } },
        runtime,
    }, env: {}, noMainContainer: true, translateFn: (value) => value });
    expect(document.querySelector(".o_tv02_count_ticket").textContent).toMatch(/TV-CC-01/);
    document.querySelector(".o_tv02_count_ticket").click();
    expect(selected).toEqual([{ event: "select", detail: { ticket_code: "TV-CC-01" } }]);
});

test("validator, condition, parser, local action and merge strategy are called from registries", async () => {
    expect(validators.get("tv02_count_positive").metadata.parameters.allowDecimals.default).toBe(true);
    expect(validators.get("tv02_count_positive").validate("2.5", { allowDecimals: true }).valid).toBe(true);
    expect(validators.get("tv02_count_positive").validate(0, {}).valid).toBe(false);

    const vars = {
        result: { candidates: [{ type: "location", id: 7 }] },
        state: { totals: {}, js_plugins: {
            positive: { key: "positive", timeout_ms: 1000, code: "return { valid: Number(value) > 0, message: 'positive only' };" },
            clean: { key: "clean", timeout_ms: 1000, code: "return String(value).trim().toUpperCase() + params.suffix;" },
        } },
        page: { parsers: { cycle_count_prefix: "CC:" } },
    };
    const runtime = {
        variables: vars,
        resolvePath: PdaRuntime.prototype.resolvePath,
        resolveValue: PdaRuntime.prototype.resolveValue,
        writePath: PdaRuntime.prototype.writePath,
        focusNode() {},
    };
    expect(conditions.get("tv02_count_candidate").evaluate(runtime, { kind: "location" })).toBe(true);
    expect(parsers.get("tv02_cycle_count_sheet").parse("CC:TV-CC-01", runtime)).toEqual({
        format: "cycle_count_ticket", value: { ticket_code: "TV-CC-01" },
    });
    expect(merges.get("tv02_count_accumulate").apply(12, 3, { maximum: 20 })).toBe(15);
    const actionResult = { ticket: { id: 1, code: "TV-CC-01" }, plan: [{ quantity: 4 }], facts: [], totals: { planned: 4 } };
    vars.result = actionResult;
    actions.get("cycle_count").execute(runtime, { key: "apply_snapshot" });
    expect(vars.state.ticket.code).toBe("TV-CC-01");
    expect(vars.state.plan).toEqual([{ quantity: 4 }]);

    const isolatedValidator = validators.get("tv02_isolated_js");
    expect(isolatedValidator.metadata.parameters.script_key.required).toBe(true);
    expect(await isolatedValidator.validate(2, { script_key: "positive" }, { runtime })).toEqual({ valid: true, message: "positive only" });
    const transformed = await actions.get("tv02_script").execute(runtime, {
        script_key: "clean", value: " lot-a ", params: { suffix: "-ok" }, bind: "state.cleaned_lot",
    });
    expect(transformed).toBe("LOT-A-ok");
    expect(vars.state.cleaned_lot).toBe("LOT-A-ok");
});

test("the tracking composite renders bound product context and emits save events", async () => {
    const emitted = [];
    const values = {
        product: { id: 9, name: "Tracked item", tracking: "lot" },
        pending: { lot_id: 4, lot: "LOT-4", quantity: 2 },
        scope: { location_id: 2, package_id: false }, facts: [],
    };
    const runtime = { resolveValue: (item) => item, emit: (_node, event, detail) => emitted.push({ event, detail }) };
    await mountWithCleanup(CycleCountCapture, { props: { node: { id: "count_capture", props: values }, runtime }, env: {}, noMainContainer: true, translateFn: (value) => value });
    expect(document.querySelector(".o_tv02_cycle_capture").textContent).toMatch(/Tracked item/);
    document.querySelector(".o_tv02_count_save").click();
    expect(emitted).toEqual([{ event: "confirm", detail: { product_id: 9, lot_id: 4, quantity: 2 } }]);
});
