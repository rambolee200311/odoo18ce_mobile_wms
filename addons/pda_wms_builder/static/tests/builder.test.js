/** @odoo-module **/

import { animationFrame, expect, test } from "@odoo/hoot";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import {
    actionArgumentDescriptors,
    makeComponentNode,
    makePageDefinition,
    parseJsonContractDraft,
    PdaBuilderUIPreview,
    rebuildPageReferences,
} from "../src/js/builder";
import "../src/js/runtime_components";
import "../src/js/runtime_orm_action";

test("page metadata and references are built from the same editable JSON", () => {
    const page = makePageDefinition("lookup", "Lookup", "form");
    const actionButton = {
        id: "run_lookup",
        type: "ActionButton",
        componentVersion: "1.0",
        props: { label: "Look up" },
        bindings: {},
        events: { click: { calls: [{ type: "orm", key: "orm_lookup", version: "2" }] } },
    };
    page.page.regions.actionBar.push(actionButton);

    rebuildPageReferences(page);

    expect(page.references.components).toEqual(["ActionButton"]);
    expect(page.references.actions).toEqual([{ key: "orm_lookup", revision: "2" }]);
    expect(page.references.plugins).toEqual([]);
    expect(makeComponentNode({
        key: "TextInput", version: "1.0", descriptor: { defaults: { value: "" } },
    }).props).toEqual({ value: "" });
});

test("ORM Action contract editor parses JSON strictly before model binding", () => {
    expect(parseJsonContractDraft('[{"name":"query","type":"string"}]')).toEqual([
        { name: "query", type: "string" },
    ]);
    let rejected = false;
    try {
        parseJsonContractDraft('{ invalid');
    } catch {
        rejected = true;
    }
    expect(rejected).toBe(true);
});

test("ORM Action argument metadata supports list and bounded JSON Schema contracts", () => {
    const listed = [{ name: "query", type: "string", required: true }];
    expect(actionArgumentDescriptors({ args_schema: listed })).toEqual(listed);
    expect(actionArgumentDescriptors({ args_schema: {
        type: "array", prefixItems: [{ title: "query", type: "string" }], required: ["query"],
    } })).toEqual([{ name: "query", type: "string", required: true, default: undefined }]);
    expect(actionArgumentDescriptors({ args_schema: { type: "array", items: {}, maxItems: 0 } })).toEqual([]);
    expect(actionArgumentDescriptors({ args_schema: { type: "array", items: { type: "string" }, minItems: 1, maxItems: 1 } }))
        .toEqual([{ name: "arg_1", type: "string", required: true, default: undefined }]);
});

test("UI Preview renders shared OWL components but never calls configured ORM Actions", async () => {
    const rpcCalls = [];
    const descriptors = ["PageHeader", "ActionBar", "ActionButton"].map((key) => ({
        key,
        version: "1.0",
        registry_key: `beesmart_pda_builder.${key}`,
        descriptor: { defaults: {}, props: { properties: {} } },
    }));
    const page = makePageDefinition("preview", "Preview", "operation");
    page.page.regions.header.push({
        id: "preview_header", type: "PageHeader", componentVersion: "1.0",
        props: { title: "Preview" }, bindings: {}, events: {},
    });
    page.page.regions.actionBar.push({
        id: "preview_bar", type: "ActionBar", componentVersion: "1.0",
        props: {}, bindings: {}, events: {}, children: [{
            id: "dangerous_button", type: "ActionButton", componentVersion: "1.0",
            props: { label: "Validate" }, bindings: {},
            // Preview 会清除事件行为，确保真实 Action 不会进入 Runtime 执行链。
            events: { click: { calls: [{ type: "orm", key: "orm_real_write", version: "1" }] } },
        }],
    });
    page.page.regions.content.push({
        id: "conditional_header", type: "PageHeader", componentVersion: "1.0",
        props: { title: { $condition: { plugin: "test.condition", params: {} } } },
        bindings: {}, events: {}, visibleWhen: { plugin: "test.condition" },
    });

    const runtime = await mountWithCleanup(PdaBuilderUIPreview, {
        props: {
            action: { params: {
                page_key: "preview", preview_page: page,
                application: { title: "Preview App", version: "Draft" },
            } },
        },
        env: { services: {
            orm: { call: async (...args) => {
                rpcCalls.push(args);
                if (args[1] === "get_component_descriptors") return descriptors;
                throw new Error(`Unexpected ORM call: ${args[1]}`);
            } },
            action: { doAction: async () => { throw new Error("Navigation is disabled in UI Preview."); } },
            user: { context: { lang: "en_US" } },
        } },
        noMainContainer: true,
        translateFn: (value) => value,
    });
    await animationFrame();

    expect(Boolean(document.querySelector(".o_pda_builder_runtime"))).toBe(true);
    expect(document.querySelector('[data-pda-node="dangerous_button"]').textContent).toMatch(/Validate/);
    expect(rpcCalls.map((call) => call[1])).toEqual(["get_component_descriptors"]);

    document.querySelector('[data-pda-node="dangerous_button"]').click();
    await animationFrame();
    await animationFrame();

    expect(runtime.ui.message).toMatch(/configured actions are disabled/i);
    expect(rpcCalls.map((call) => call[1])).toEqual(["get_component_descriptors"]);
    expect(runtime.pageState.pluginIndex.size).toBe(0);
});
