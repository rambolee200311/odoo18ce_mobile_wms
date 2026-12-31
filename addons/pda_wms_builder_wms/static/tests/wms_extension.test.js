import { animationFrame, expect, test } from "@odoo/hoot";
import { Component, useState, xml } from "@odoo/owl";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import { resolveRuntimePlugin, projectExtensionMetadata } from "@pda_wms_builder/js/plugin_registry";
import { registerRuntimeComponent, resolveRuntimeComponent } from "@pda_wms_builder/js/component_registry";
import { runtimePluginRegistry } from "@pda_wms_builder/js/plugin_registry";
import { RuntimeEventQueue } from "@pda_wms_builder/js/event_queue";
import { PdaBuilderRuntime } from "@pda_wms_builder/js/runtime";
import "../src/js/wms_components";

const productQuantityDescriptor = {
    kind: "component", key: "ProductQuantityInput", version: "1.0",
    registry_key: "beesmart_pda_builder_wms.ProductQuantityInput",
    descriptor: {
        label: "Product and Quantity Input", group: "WMS",
        defaults: { defaultQuantity: 1, focusField: "productCode" },
        props: { properties: {
            product: { type: "object", binding: true },
            productCode: { type: "string", binding: true },
            defaultQuantity: { type: "number", default: 1 },
            quantity: { type: "number", binding: true },
            focusField: { type: "string", enum: ["productCode", "quantity"] },
        } },
        inputs: ["product", "productCode", "quantity", "defaultQuantity", "focusField"],
        outputs: ["identify.code", "confirm.product", "confirm.productCode", "confirm.quantity"],
        events: [
            { name: "identify", parameters: { code: "string" } },
            { name: "confirm", parameters: { product: "object", productCode: "string", quantity: "number" } },
        ],
    },
};

function harnessFor(ComponentToRender, initialNode, runtime) {
    class ComponentHarness extends Component {
        static components = { RenderedComponent: ComponentToRender };
        static template = xml`<RenderedComponent node="state.node" runtime="runtime"/>`;
        setup() {
            this.state = useState({ node: initialNode });
            this.runtime = runtime;
        }
        replaceNode(node) { this.state.node = node; }
    }
    return ComponentHarness;
}

const compositeDescriptor = {
    kind: "component", key: "ProductTrackingInput", version: "1.0",
    registry_key: "beesmart_pda_builder_wms.ProductTrackingInput",
    descriptor: {
        label: "Product Tracking Input", group: "WMS",
        defaults: { tracking: "none", quantity: 1 },
        props: { properties: { tracking: { type: "string", enum: ["serial", "lot", "none"] } } },
        inputs: ["product", "tracking", "quantity"],
        outputs: ["confirm.product", "confirm.tracking", "confirm.lot", "confirm.serial", "confirm.quantity"],
        events: [{ name: "confirm", parameters: { tracking: "string", quantity: "number" } }],
    },
};

test("two different page configurations reuse the same WMS composite component", async () => {
    const pages = [
        { id: "serial_capture", type: "ProductTrackingInput", componentVersion: "1.0", props: { product: { id: 7, name: "Trail Shoe" }, tracking: "serial", quantity: 1 } },
        { id: "lot_capture", type: "ProductTrackingInput", componentVersion: "1.0", props: { product: { id: 9, name: "Protein Bar" }, tracking: "lot", quantity: 24 } },
    ];
    const implementation = resolveRuntimeComponent(pages[0], new Map([["ProductTrackingInput@1.0", compositeDescriptor]]));
    expect(resolveRuntimeComponent(pages[1], new Map([["ProductTrackingInput@1.0", compositeDescriptor]]))).toBe(implementation);
    const rendered = [];
    for (const page of pages) {
        const runtime = {
            componentValues: (node) => node.props,
            titleText: (value) => value || "",
            dispatch: (_node, name, detail) => rendered.push({ page: page.id, name, detail }),
        };
        await mountWithCleanup(implementation, {
            props: { node: page, runtime },
            env: {}, noMainContainer: true, translateFn: (value) => value,
        });
        const node = document.querySelector(`[data-pda-node="${page.id}"]`);
        expect(node.textContent).toMatch(page.props.product.name);
        if (page.props.tracking === "serial") {
            expect(node.querySelector("input[data-field='serial']")).not.toBe(null);
            expect(node.querySelector("input[data-field='quantity']")).toBe(null);
        } else {
            expect(node.querySelector("input[data-field='lot']")).not.toBe(null);
            expect(node.querySelector("input[data-field='quantity']")).not.toBe(null);
            expect(node.querySelector("input[data-field='serial']")).toBe(null);
        }
    }
});

test("trusted WMS plugins validate, normalize, parse, merge and compare configured data", async () => {
    const required = runtimePluginRegistry("validator").get("beesmart_pda_builder_wms.required");
    expect(required.validate("").valid).toBe(false);
    expect(required.validate("PLT-1").valid).toBe(true);

    const condition = runtimePluginRegistry("condition").get("beesmart_pda_builder_wms.has_value");
    expect(condition.evaluate({ params: { path: "state.pallet" }, runtime: {
        resolvePath: () => "PLT-1",
    } })).toBe(true);
    const local = runtimePluginRegistry("local_action").get("beesmart_pda_builder_wms.normalize_record");
    expect(local.execute({ params: { value: { lot: " LOT-1 " } } })).toEqual({ lot: "LOT-1" });
    const parser = runtimePluginRegistry("parser").get("beesmart_pda_builder_wms.trim_code");
    expect(parser.parse("  SKU-1  ")).toEqual({ format: "text", value: "SKU-1" });

    const plugins = [
        { kind: "merge_strategy", key: "beesmart_wms.sum_by_key", version: "1.0", registry_key: "beesmart_pda_builder_wms.sum_by_key",
            descriptor: { registry: "pda_runtime_merge_strategies", apiVersion: "1" } },
        { kind: "compare_strategy", key: "beesmart_wms.compare_quantity", version: "1.0", registry_key: "beesmart_pda_builder_wms.compare_quantity",
            descriptor: { registry: "pda_runtime_compare_strategies", apiVersion: "1" } },
    ];
    const index = new Map(plugins.map((item) => [`${item.kind}:${item.key}@${item.version}`, item]));
    const merge = resolveRuntimePlugin("merge_strategy", "beesmart_wms.sum_by_key", "1.0", index).implementation;
    const merged = merge.merge([{ key: "A", quantity: 2 }, { key: "A", quantity: 3 }]);
    expect(merged).toEqual([{ key: "A", quantity: 5 }]);
    const compare = resolveRuntimePlugin("compare_strategy", "beesmart_wms.compare_quantity", "1.0", index).implementation;
    expect(compare.compare([{ key: "A", quantity: 5 }], merged)[0].difference).toBe(0);
});

test("a JSON-configured Runtime scan routes through WMS Parser, Validator, Condition and Local Action", async () => {
    const records = [
        ["parser", "beesmart_wms.trim_code", "beesmart_pda_builder_wms.trim_code", "pda_runtime_parsers"],
        ["validator", "beesmart_wms.required", "beesmart_pda_builder_wms.required", "pda_runtime_validators"],
        ["condition", "beesmart_wms.has_value", "beesmart_pda_builder_wms.has_value", "pda_runtime_conditions"],
        ["local_action", "beesmart_wms.normalize_record", "beesmart_pda_builder_wms.normalize_record", "pda_runtime_local_actions"],
    ].map(([kind, key, registry_key, registryName]) => ({
        kind, key, version: "1.0", registry_key,
        descriptor: { registry: registryName, apiVersion: "1" },
    }));
    const pluginIndex = new Map(records.map((item) => [`${item.kind}:${item.key}@${item.version}`, item]));
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false,
        generation: 1,
        variables: { app: {}, page: { key: "wms_scan" }, context: {}, state: {}, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
        pageState: { definition: { page: { key: "wms_scan" } }, revision: 0, pluginIndex },
    });
    runtime.eventQueue = new RuntimeEventQueue({
        limit: 5,
        isCurrent: (generation, pageKey) => runtime.isCurrent(generation, pageKey),
        process: (item) => runtime.processEvent(item),
        onError: () => {},
    });
    expect(runtime.matches({ plugin: "beesmart_wms.has_value", version: "1.0", params: { path: "state.enabled" } })).toBe(false);
    const scanNode = {
        id: "scanner", props: { parsers: [{ key: "beesmart_wms.trim_code", version: "1.0" }] },
        events: { scan: {
            validators: [{ key: "beesmart_wms.required", version: "1.0", value: { $event: "value" } }],
            calls: [{ type: "local", key: "beesmart_wms.normalize_record", version: "1.0",
                params: { value: { code: { $event: "parsed.value" } } }, assign: { normalized: "result.code" } }],
        } },
    };
    const eventResult = await runtime.dispatch(scanNode, "scan", { value: "  SKU-22  " });
    expect(eventResult.accepted).toBe(true);
    expect(runtime.variables.event.parsed.value).toBe("SKU-22");
    expect(runtime.variables.state.normalized).toBe("SKU-22");
    runtime.eventQueue.close();
});

test("WMS extension metadata projects directly into Designer field and event inputs", async () => {
    const editorModel = projectExtensionMetadata(compositeDescriptor);
    expect(editorModel).toEqual({
        kind: "component", key: "ProductTrackingInput", version: "1.0",
        label: "Product Tracking Input", group: "WMS",
        inputs: ["product", "tracking", "quantity"],
        outputs: ["confirm.product", "confirm.tracking", "confirm.lot", "confirm.serial", "confirm.quantity"],
        events: [{ name: "confirm", parameters: { tracking: "string", quantity: "number" } }],
        properties: [{ name: "tracking", type: "string", required: false, default: "none",
            options: ["serial", "lot", "none"], binding: true, editor: null }],
        customEditor: null,
    });

    const pluginEditorModel = projectExtensionMetadata({
        kind: "validator",
        key: "beesmart_wms.required",
        version: "1.0",
        descriptor: {
            label: "Required Value",
            group: "Validation",
            parameters: {
                message: { type: "string", default: "A value is required." },
                minLength: { type: "integer", required: true, default: 1 },
            },
            input: "any",
            output: "ValidationResult",
            apiVersion: "1",
        },
    });
    expect(pluginEditorModel.kind).toBe("validator");
    expect(pluginEditorModel.properties).toEqual([
        { name: "message", type: "string", required: false, default: "A value is required.", options: [], binding: true, editor: null },
        { name: "minLength", type: "integer", required: true, default: 1, options: [], binding: true, editor: null },
    ]);
});

test("plugin resolution rejects missing extension, version and incompatible API", async () => {
    const descriptor = { kind: "validator", key: "beesmart_wms.required", version: "1.0", registry_key: "beesmart_pda_builder_wms.required",
        descriptor: { registry: "pda_runtime_validators", apiVersion: "9" } };
    const index = new Map([["validator:beesmart_wms.required@1.0", descriptor]]);
    expect(() => resolveRuntimePlugin("validator", "not-installed", "1.0", index)).toThrow(/not available/);
    expect(() => resolveRuntimePlugin("validator", "beesmart_wms.required", "2.0", index)).toThrow(/not available/);
    expect(() => resolveRuntimePlugin("validator", "beesmart_wms.required", "1.0", index)).toThrow(/API version is incompatible/);
});

test("component registry remains closed to missing OWL implementations", async () => {
    class Widget {}
    registerRuntimeComponent("cc03.fixture.Widget", Widget);
    const descriptor = { key: "Fixture", version: "1.0", registry_key: "missing.fixture.Implementation" };
    expect(() => resolveRuntimeComponent({ type: "Fixture", componentVersion: "1.0" },
        new Map([["Fixture@1.0", descriptor]]))).toThrow(/not loaded/);
});

test("all six original WMS composites mount and perform their declared interactions", async () => {
    const events = [];
    const runtime = {
        componentValues: (node) => node.props || {},
        titleText: (value) => typeof value === "object" ? value?.en_US || "" : String(value || ""),
        dispatch: (node, name, detail) => events.push({ id: node.id, name, detail }),
        pageState: { pluginIndex: new Map([
            ["merge_strategy:beesmart_wms.sum_by_key@1.0", { registry_key: "beesmart_pda_builder_wms.sum_by_key", descriptor: { registry: "pda_runtime_merge_strategies", apiVersion: "1" } }],
            ["compare_strategy:beesmart_wms.compare_quantity@1.0", { registry_key: "beesmart_pda_builder_wms.compare_quantity", descriptor: { registry: "pda_runtime_compare_strategies", apiVersion: "1" } }],
        ]) },
    };
    const mount = async (type, id, props) => {
        const node = { id, type, componentVersion: "1.0", props };
        const descriptor = { key: type, version: "1.0", registry_key: `beesmart_pda_builder_wms.${type}` };
        const Implementation = resolveRuntimeComponent(node, new Map([[`${type}@1.0`, descriptor]]));
        await mountWithCleanup(Implementation, {
            props: { node, runtime }, env: {}, noMainContainer: true, translateFn: (value) => value,
        });
        await Promise.resolve();
        return document.querySelector(`[data-pda-node="${id}"]`);
    };

    let root = await mount("OperationSummary", "summary_behavior", {
        title: "Inbound", subtitle: "Dock 4", metrics: [{ key: "lines", label: "Lines", value: 3 }],
    });
    expect(root.textContent).toMatch(/Inbound/);
    expect(root.textContent).toMatch(/Dock 4/);
    expect(root.textContent).toMatch(/3/);

    root = await mount("RecordEditor", "editor_behavior", {
        record: { id: "fact-1", quantity: 2 }, fields: [{ key: "quantity", label: "Quantity", type: "number" }],
    });
    const quantity = root.querySelector("input");
    expect(quantity.value).toBe("2");
    quantity.value = "5";
    quantity.dispatchEvent(new Event("input", { bubbles: true }));
    root.querySelector("button").click();
    expect(events.at(-1)).toEqual({ id: "editor_behavior", name: "save", detail: { record: { id: "fact-1", quantity: 5 } } });
    root.querySelectorAll("button")[1].click();
    expect(events.at(-1)).toEqual({ id: "editor_behavior", name: "delete", detail: { id: "fact-1" } });

    root = await mount("PlanFactBoard", "board_behavior", {
        plan: [{ key: "SKU-1", quantity: 4 }], fact: [{ key: "SKU-1", quantity: 6 }],
        mergeStrategy: { key: "beesmart_wms.sum_by_key", version: "1.0" },
        compareStrategy: { key: "beesmart_wms.compare_quantity", version: "1.0" },
    });
    expect(root.querySelector("article").className.includes("is_difference")).toBe(true);
    expect(root.querySelector("article").textContent).toMatch(/2/);
    root.querySelector("button").click();
    expect(events.at(-1).name).toBe("edit");
    root.querySelectorAll("button")[1].click();
    expect(events.at(-1)).toEqual({ id: "board_behavior", name: "delete", detail: { id: "SKU-1" } });

    root = await mount("SourceTargetContext", "context_behavior", {
        source: "A-01", target: "B-02", sourceLabel: "From", targetLabel: "To",
    });
    expect(root.textContent).toMatch(/A-01/);
    expect(root.textContent).toMatch(/B-02/);

    root = await mount("PalletContent", "pallet_behavior", {
        pallet: { name: "PLT-1" }, items: [{ id: 8, product: "Trail Shoe", quantity: 3, lot: "LOT-1" }],
    });
    expect(root.textContent).toMatch(/PLT-1/);
    expect(root.textContent).toMatch(/Trail Shoe/);
    expect(root.textContent).toMatch(/LOT-1/);
});

test("ProductTrackingInput handles serial lot none, product switching, cleanup and focus", async () => {
    const events = [];
    const runtime = {
        componentValues: (node) => node.props || {},
        titleText: (value) => String(value || ""),
        dispatch: (node, name, detail) => events.push({ id: node.id, name, detail }),
    };
    const node = (id, product, tracking, quantity) => ({
        id, type: "ProductTrackingInput", componentVersion: "1.0",
        props: { product, tracking, quantity },
    });
    const initial = node("tracking_switch", { id: 10, name: "Lot Product" }, "lot", 7);
    const Harness = harnessFor(resolveRuntimeComponent(initial, new Map([
        ["ProductTrackingInput@1.0", compositeDescriptor],
    ])), initial, runtime);
    const harness = await mountWithCleanup(Harness, {
        props: { initialNode: initial, runtime }, env: {}, noMainContainer: true, translateFn: (value) => value,
    });
    await animationFrame();
    let root = document.querySelector('[data-pda-node="tracking_switch"]');
    expect(root.querySelector("input[data-field='lot']")).not.toBe(null);
    expect(root.querySelector("input[data-field='quantity']")).not.toBe(null);
    expect(root.querySelector("input[data-field='serial']")).toBe(null);
    root.querySelector("input[data-field='lot']").value = "LOT-OLD";
    root.querySelector("input[data-field='lot']").dispatchEvent(new Event("input", { bubbles: true }));
    root.querySelector("input[data-field='quantity']").value = "9";
    root.querySelector("input[data-field='quantity']").dispatchEvent(new Event("input", { bubbles: true }));

    harness.replaceNode(node("tracking_switch", { id: 11, name: "Serial Product" }, "serial", 99));
    await animationFrame();
    root = document.querySelector('[data-pda-node="tracking_switch"]');
    expect(root.querySelector("input[data-field='lot']")).toBe(null);
    expect(root.querySelector("input[data-field='quantity']")).toBe(null);
    expect(root.querySelector("input[data-field='serial']")).not.toBe(null);
    expect(document.activeElement).toBe(root.querySelector("input[data-field='serial']"));
    root.querySelector("input[data-field='serial']").value = "SN-11";
    root.querySelector("input[data-field='serial']").dispatchEvent(new Event("input", { bubbles: true }));
    root.querySelector("button").click();
    expect(events.at(-1).detail).toEqual({
        product: { id: 11, name: "Serial Product" }, tracking: "serial", lot: "", serial: "SN-11", quantity: 1,
    });

    harness.replaceNode(node("tracking_switch", { id: 12, name: "Untracked Product" }, "none", 3));
    await animationFrame();
    root = document.querySelector('[data-pda-node="tracking_switch"]');
    expect(root.querySelector("input[data-field='serial']")).toBe(null);
    expect(root.querySelector("input[data-field='lot']")).toBe(null);
    expect(root.querySelector("input[data-field='quantity']").value).toBe("3");
    expect(document.activeElement).toBe(root.querySelector("input[data-field='quantity']"));
});

test("ProductQuantityInput keeps quantity available for every tracking mode and emits identify and confirm", async () => {
    const events = [];
    const runtime = {
        componentValues: (node) => node.props || {},
        titleText: (value) => String(value || ""),
        dispatch: (node, name, detail) => events.push({ id: node.id, name, detail }),
    };
    const ComponentToRender = resolveRuntimeComponent({ type: "ProductQuantityInput", componentVersion: "1.0" }, new Map([
        ["ProductQuantityInput@1.0", productQuantityDescriptor],
    ]));
    const initial = { id: "quantity_switch", type: "ProductQuantityInput", componentVersion: "1.0",
        props: { product: null, defaultQuantity: 6, focusField: "productCode" } };
    const Harness = harnessFor(ComponentToRender, initial, runtime);
    const harness = await mountWithCleanup(Harness, {
        props: { initialNode: initial, runtime }, env: {}, noMainContainer: true, translateFn: (value) => value,
    });
    await animationFrame();
    let root = document.querySelector('[data-pda-node="quantity_switch"]');
    const code = root.querySelector("input[data-field='productCode']");
    expect(document.activeElement?.dataset.field).toBe("productCode");
    code.value = "SKU-42";
    code.dispatchEvent(new Event("input", { bubbles: true }));
    code.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    expect(events.at(-1)).toEqual({ id: "quantity_switch", name: "identify", detail: { code: "SKU-42" } });

    for (const [index, tracking] of ["serial", "lot", "none"].entries()) {
        const product = { id: index + 42, name: `${tracking} tracked item`, tracking };
        harness.replaceNode({ id: "quantity_switch", type: "ProductQuantityInput", componentVersion: "1.0",
            props: { product, defaultQuantity: index + 2 } });
        await animationFrame();
        root = document.querySelector('[data-pda-node="quantity_switch"]');
        const quantity = root.querySelector("input[data-field='quantity']");
        expect(quantity).not.toBe(null);
        expect(root.querySelector("input[data-field='lot']")).toBe(null);
        expect(root.querySelector("input[data-field='serial']")).toBe(null);
        expect(quantity.value).toBe(String(index + 2));
        expect(root.querySelector("strong").textContent).toBe(`${tracking} tracked item`);
        expect(document.activeElement?.dataset.field).toBe("quantity");
        if (tracking === "serial") {
            quantity.value = "4";
            quantity.dispatchEvent(new Event("input", { bubbles: true }));
            root.querySelector("button").click();
            expect(events.at(-1)).toEqual({ id: "quantity_switch", name: "confirm", detail: {
                product, productCode: "", quantity: 4,
            } });
        }
    }
});

test("combined Conditions and Number Range Validator accept valid values and reject bad configuration", async () => {
    const hasValueDescriptor = {
        kind: "condition", key: "beesmart_wms.has_value", version: "1.0",
        registry_key: "beesmart_pda_builder_wms.has_value",
        descriptor: { registry: "pda_runtime_conditions", apiVersion: "1" },
    };
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        variables: { app: {}, page: {}, context: {}, state: { product: { id: 1 }, quantity: 4 }, event: {}, result: null },
        pageState: { pluginIndex: new Map([
            [`condition:beesmart_wms.has_value@1.0`, hasValueDescriptor],
        ]) },
    });
    const hasProduct = { plugin: "beesmart_wms.has_value", version: "1.0", params: { path: "state.product" } };
    const positiveQuantity = { path: "state.quantity", op: "gt", value: 0 };
    expect(runtime.matches({ all: [hasProduct, positiveQuantity] })).toBe(true);
    expect(runtime.matches({ any: [{ path: "state.quantity", op: "lt", value: 0 }, hasProduct] })).toBe(true);
    expect(runtime.matches({ not: { all: [hasProduct, { path: "state.quantity", op: "lt", value: 0 }] } })).toBe(true);

    const range = runtimePluginRegistry("validator").get("beesmart_pda_builder_wms.number_range");
    expect(range.validate(4, { min: 1, max: 5 }).valid).toBe(true);
    expect(range.validate(5, { min: 1, max: 5, maxInclusive: false }).valid).toBe(false);
    expect(range.validate(-1, { min: 0 }).valid).toBe(false);
    expect(() => range.validate(2, { min: 3, max: 1 })).toThrow(/cannot exceed/);
    expect(() => range.validate(2, { minimum: 1 })).toThrow(/Unknown number range parameter/);

    const editorMetadata = projectExtensionMetadata(productQuantityDescriptor);
    expect(editorMetadata.properties.find((property) => property.name === "quantity").binding).toBe(true);
    expect(editorMetadata.properties.find((property) => property.name === "defaultQuantity").default).toBe(1);
    expect(editorMetadata.events.map((event) => event.name)).toEqual(["identify", "confirm"]);
    const validatorMetadata = projectExtensionMetadata({
        kind: "validator", key: "beesmart_wms.number_range", version: "1.0",
        descriptor: { label: "Number Range", apiVersion: "1", parameters: {
            min: { type: "number" }, max: { type: "number" },
            minInclusive: { type: "boolean", default: true }, maxInclusive: { type: "boolean", default: true },
        } },
    });
    expect(validatorMetadata.properties.map((property) => property.name)).toEqual([
        "min", "max", "minInclusive", "maxInclusive",
    ]);
});
