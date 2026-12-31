import { animationFrame, expect, test } from "@odoo/hoot";
import { mountWithCleanup } from "@web/../tests/web_test_helpers";
import { registry } from "@web/core/registry";
import { RuntimeEventQueue } from "../src/js/event_queue";
import { registerRuntimeComponent, resolveRuntimeComponent, runtimeComponentRegistry } from "../src/js/component_registry";
import { PdaBuilderRuntime } from "../src/js/runtime";
import "../src/js/runtime_components";
import "../src/js/runtime_orm_action";

function deferred() {
    let resolve;
    const promise = new Promise((done) => { resolve = done; });
    return { promise, resolve };
}

test("trusted descriptors resolve only the registered OWL implementation", async () => {
    const descriptor = {
        key: "ActionButton", version: "1.0", registry_key: "beesmart_pda_builder.ActionButton",
        descriptor: { props: { properties: { label: { type: "string" } } } },
    };
    const Component = resolveRuntimeComponent(
        { type: descriptor.key, componentVersion: descriptor.version },
        new Map([[`${descriptor.key}@${descriptor.version}`, descriptor]])
    );
    expect(typeof Component).toBe("function");
    expect(() => resolveRuntimeComponent(
        { type: descriptor.key, componentVersion: "99.0" },
        new Map([[`${descriptor.key}@${descriptor.version}`, descriptor]])
    )).toThrow(/not available/);
    expect(runtimeComponentRegistry().contains(descriptor.registry_key)).toBe(true);
});

test("independent OWL component registration is namespaced and rejects duplicates", async () => {
    class ExtensionWidget {}
    const key = `test_extension.Widget_${Date.now()}`;
    registerRuntimeComponent(key, ExtensionWidget);
    expect(runtimeComponentRegistry().get(key)).toBe(ExtensionWidget);
    expect(() => registerRuntimeComponent(key, ExtensionWidget)).toThrow(/already registered/);
});

test("the minimal registered component mounts and routes its click event", async () => {
    const calls = [];
    const descriptor = {
        key: "ActionButton", version: "1.0", registry_key: "beesmart_pda_builder.ActionButton",
    };
    const Component = resolveRuntimeComponent(
        { type: descriptor.key, componentVersion: descriptor.version },
        new Map([[`${descriptor.key}@${descriptor.version}`, descriptor]])
    );
    const runtime = {
        ui: { loading: false },
        componentValues: () => ({ label: "Validate", variant: "primary" }),
        titleText: (value) => value,
        dispatch: (...args) => calls.push(args),
    };
    await mountWithCleanup(Component, {
        props: { node: { id: "validate", props: {} }, runtime },
        env: {}, noMainContainer: true, translateFn: (value) => value,
    });
    const button = document.querySelector('[data-pda-node="validate"]');
    expect(button.textContent).toMatch(/Validate/);
    button.click();
    expect(calls).toEqual([[{ id: "validate", props: {} }, "click", {}]]);
});

test("a published Application response resolves and renders its configured OWL page", async () => {
    const descriptors = [
        ["PageHeader", "PageHeader"], ["ScanInput", "ScanInput"],
        ["StatusMessage", "StatusMessage"], ["TextInput", "TextInput"],
        ["ActionButton", "ActionButton"], ["ActionBar", "ActionBar"],
    ].map(([key, implementation]) => ({
        key, version: "1.0", registry_key: `beesmart_pda_builder.${implementation}`,
        descriptor: { props: { properties: {} } },
    }));
    const publishedResponse = {
        application: { key: "app_cc02_integration", title: "CC-02 JSON Application", version: 1 },
        start_page_key: "home",
        page: {
            page: {
                key: "home", title: { en_US: "PDA Home" }, template: "home",
                regions: {
                    header: [{ id: "home_header", type: "PageHeader", componentVersion: "1.0",
                        props: { title: { en_US: "PDA Home" }, subtitle: { en_US: "Configuration-driven Runtime" } },
                        bindings: {}, events: {} }],
                    content: [
                        { id: "scan_input", type: "ScanInput", componentVersion: "1.0",
                            props: { label: "Scan a barcode", placeholder: "Scan and press Enter" }, bindings: {},
                            events: { scan: { calls: [{ type: "local", key: "set",
                                params: { path: "last_scan", value: { $event: "value" } } }],
                                message: { text: { $bind: "state.last_scan" }, type: "success" } } } },
                        { id: "scan_message", type: "StatusMessage", componentVersion: "1.0",
                            props: { text: { $bind: "state.last_scan" }, tone: "info" }, bindings: {}, events: {} },
                    ],
                    actionBar: [{ id: "home_actions", type: "ActionBar", componentVersion: "1.0",
                        props: {}, bindings: {}, events: {}, children: [{
                            id: "ready_button", type: "ActionButton", componentVersion: "1.0",
                            props: { label: "Ready", variant: "primary" }, bindings: {},
                            events: { click: { message: { text: "Runtime is ready", type: "success" } } },
                        }] }],
                },
            },
            variables: { initial: { state: { last_scan: "" } } }, events: {}, navigation: {},
            references: { components: ["PageHeader", "ScanInput", "StatusMessage", "ActionBar", "ActionButton"],
                plugins: [], actions: [], scripts: [] },
        },
        component_descriptors: descriptors,
    };
    const rpcCalls = [];
    const env = { services: {
        orm: { call: async (...args) => { rpcCalls.push(args); return publishedResponse; } },
        action: { doAction: async () => {} },
        user: { context: { lang: "en_US" } },
    } };
    const runtime = await mountWithCleanup(PdaBuilderRuntime, {
        props: { action: { params: { application_key: "app_cc02_integration", page_key: "home" } } },
        env, noMainContainer: true, translateFn: (value) => value,
    });
    await animationFrame();
    expect(rpcCalls).toEqual([[
        "pda.wms.builder.runtime.service", "get_published_page", ["app_cc02_integration", "home"],
    ]]);
    expect(document.querySelector(".o_pda_builder_runtime").dataset.page).toBe("home");
    expect(document.querySelector(".o_pda_builder_header_title h1").textContent).toBe("PDA Home");
    expect(document.querySelector('[data-pda-node="home_header"] h2').textContent).toBe("PDA Home");
    expect(document.querySelector('[data-pda-node="ready_button"]').textContent).toMatch(/Ready/);

    const input = document.querySelector('[data-pda-node="scan_input"] input');
    const scanResults = [];
    const dispatch = runtime.dispatch.bind(runtime);
    runtime.dispatch = (...args) => {
        const result = dispatch(...args);
        scanResults.push(result);
        return result;
    };
    input.value = "SKU-001";
    input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    expect(scanResults).toHaveLength(1);
    await Promise.all(scanResults);
    expect(runtime.variables.event.type).toBe("scan");
    expect(runtime.variables.event.value).toBe("SKU-001");
    expect(runtime.ui.message).toBe("SKU-001");
    expect(runtime.variables.state.last_scan).toBe("SKU-001");
    await animationFrame();
    expect(document.querySelector('[data-pda-node="scan_message"]')?.textContent).toBe("SKU-001");
    expect(document.querySelector(".o_pda_builder_status_area").textContent).toMatch(/SKU-001/);
});

test("one registered ORM handler resolves bindings and applies a published Action result", async () => {
    const action = {
        type: "orm", key: "orm_partner_lookup", version: "3",
        args: [{ $bind: "state.query" }],
        kwargs: { limit: { $event: "limit" } },
        record_ids: [], assign: { matches: "result" },
    };
    const descriptors = ["PageHeader", "ActionButton"].map((key) => ({
        key, version: "1.0", registry_key: `beesmart_pda_builder.${key}`,
        descriptor: { props: { properties: {} } },
    }));
    const publishedResponse = {
        application: { key: "app_cc04", title: "CC-04", version: 7 },
        start_page_key: "lookup",
        page: {
            page: {
                key: "lookup", title: { en_US: "Lookup" }, template: "form",
                regions: {
                    header: [{ id: "header", type: "PageHeader", componentVersion: "1.0",
                        props: { title: "Lookup" }, bindings: {}, events: {} }],
                    content: [],
                    actionBar: [{ id: "lookup_button", type: "ActionButton", componentVersion: "1.0",
                        props: { label: "Lookup" }, bindings: {}, events: { click: { calls: [action] } } }],
                },
            },
            variables: { initial: { state: { query: "boots" } } },
            events: {}, navigation: {},
            references: { components: ["PageHeader", "ActionButton"], plugins: [],
                actions: ["orm_partner_lookup"], scripts: [] },
        },
        component_descriptors: descriptors,
        plugin_descriptors: [],
    };
    const calls = [];
    const env = { services: {
        orm: { call: async (...args) => {
            calls.push(args);
            if (args[1] === "get_published_page") return publishedResponse;
            return { ok: true, result: { matches: [{ id: 42, name: "Boots" }] } };
        } },
        action: { doAction: async () => {} },
        user: { context: { lang: "en_US" } },
    } };
    const runtime = await mountWithCleanup(PdaBuilderRuntime, {
        props: { action: { params: { application_key: "app_cc04", page_key: "lookup" } } },
        env, noMainContainer: true, translateFn: (value) => value,
    });
    await animationFrame();
    await runtime.dispatch(publishedResponse.page.page.regions.actionBar[0], "click", { limit: 5 });
    expect(calls[1].slice(0, 2)).toEqual([
        "pda.wms.builder.runtime.service", "execute_orm_action",
    ]);
    expect(calls[1][2].slice(0, 8)).toEqual([
        "app_cc04", "lookup", 7, "orm_partner_lookup", "3", [], ["boots"], { limit: 5 },
    ]);
    expect(typeof calls[1][2][8]).toBe("string");
    expect(runtime.variables.state.matches).toEqual({ matches: [{ id: 42, name: "Boots" }] });
});

test("event queue serializes asynchronous work and retains FIFO order", async () => {
    const gate = deferred();
    const started = [];
    const queue = new RuntimeEventQueue({
        limit: 20,
        isCurrent: () => true,
        process: async (item) => {
            started.push(item.detail.value);
            if (item.detail.value === "one") await gate.promise;
        },
        onError: () => {},
    });
    const first = queue.enqueue({ generation: 1, pageKey: "a", detail: { value: "one" } });
    const second = queue.enqueue({ generation: 1, pageKey: "a", detail: { value: "two" } });
    await Promise.resolve();
    expect(started).toEqual(["one"]);
    gate.resolve();
    await Promise.all([first, second]);
    expect(started).toEqual(["one", "two"]);
});

test("asynchronous Parser calls are serialized and each event sees its own payload", async () => {
    const gate = deferred();
    const parserKey = `cc02_serial_parser_${Date.now()}`;
    const parserStarts = [];
    const eventValuesSeenByParser = [];
    let activeParsers = 0;
    let maxActiveParsers = 0;
    registry.category("pda_runtime_parsers").add(parserKey, {
        parse: async (value, runtime) => {
            activeParsers++;
            maxActiveParsers = Math.max(maxActiveParsers, activeParsers);
            parserStarts.push(value);
            eventValuesSeenByParser.push(runtime.variables.event.value);
            if (value === "first") await gate.promise;
            activeParsers--;
            return { value };
        },
    });
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false, generation: 3,
        variables: { app: {}, page: { key: "p" }, context: {}, state: { scanned: [] }, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
        pageState: { definition: { page: { key: "p" }, variables: {} }, descriptorIndex: new Map() },
    });
    runtime.eventQueue = new RuntimeEventQueue({
        limit: 20, isCurrent: (generation, pageKey) => runtime.isCurrent(generation, pageKey),
        process: (item) => runtime.processEvent(item), onError: () => {},
    });
    const node = { id: "scan", props: { parsers: [parserKey] }, events: {
        scan: { calls: [{ type: "local", key: "set", params: {
            path: "scanned", value: { $event: "value" },
        } }] },
    } };
    const first = runtime.dispatch(node, "scan", { value: "first" });
    const second = runtime.dispatch(node, "scan", { value: "second" });
    await Promise.resolve();
    expect(parserStarts).toEqual(["first"]);
    expect(Object.isFrozen(runtime.variables.event)).toBe(true);
    gate.resolve();
    await Promise.all([first, second]);
    expect(parserStarts).toEqual(["first", "second"]);
    expect(eventValuesSeenByParser).toEqual(["first", "second"]);
    expect(maxActiveParsers).toBe(1);
    expect(runtime.variables.state.scanned).toBe("second");
    expect(runtime.variables.event.value).toBe("second");
});

test("a stale asynchronous parser result cannot update a newly loaded page", async () => {
    const gate = deferred();
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false,
        generation: 1,
        variables: { app: {}, page: { key: "old" }, context: {}, state: { fact: "old" }, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
        parseScan: () => gate.promise,
    });
    const node = {
        id: "scan_old", props: {},
        events: { scan: { calls: [{ type: "local", key: "set", params: { path: "fact", value: "stale" } }] } },
    };
    const work = runtime.processEvent({
        node, eventName: "scan", detail: { value: "old-code" },
        pageKey: "old", generation: 1, requestKey: "old-event",
    });
    await Promise.resolve();
    runtime.generation = 2;
    runtime.variables.page = { key: "new" };
    runtime.variables.state = { fact: "new-page-value" };
    runtime.variables.event = {};
    runtime.variables.result = null;
    gate.resolve({ value: "late" });
    await work;
    expect(runtime.variables.state.fact).toBe("new-page-value");
    expect(runtime.variables.event).toEqual({});
    expect(runtime.variables.result).toBe(null);
    expect(runtime.ui.message).toBe("");
});

test("a late event result is ignored after Runtime unmount", async () => {
    const gate = deferred();
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false,
        generation: 4,
        variables: { app: {}, page: { key: "mounted" }, context: {}, state: { fact: "before" }, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
        parseScan: () => gate.promise,
    });
    const node = { id: "scan", props: {}, events: { scan: { calls: [{ type: "local", key: "set", params: { path: "fact", value: "late" } }] } } };
    const work = runtime.processEvent({ node, eventName: "scan", detail: { value: "x" }, pageKey: "mounted", generation: 4, requestKey: "late" });
    await Promise.resolve();
    runtime.isDestroyed = true;
    runtime.generation++;
    runtime.variables.state = { fact: "after-unmount" };
    gate.resolve({ value: "late" });
    await work;
    expect(runtime.variables.state.fact).toBe("after-unmount");
    expect(runtime.variables.result).toBe(null);
});

test("late async Action output cannot assign state or run old-page follow-up work", async () => {
    const gate = deferred();
    const actionType = `cc02_delayed_${Date.now()}`;
    registry.category("pda_builder_runtime_actions").add(actionType, {
        execute: () => gate.promise,
    });
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false,
        generation: 7,
        variables: { app: {}, page: { key: "old" }, context: {}, state: { fact: "old" }, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
    });
    const node = {
        id: "confirm", props: {},
        events: { click: { calls: [{ type: actionType, key: "delayed", assign: { fact: "result.value" } }],
            assign: { follow_up: "result.value" } } },
    };
    const work = runtime.processEvent({
        node, eventName: "click", detail: {}, pageKey: "old", generation: 7, requestKey: "delayed-action",
    });
    await Promise.resolve();
    runtime.generation = 8;
    runtime.variables.page = { key: "new" };
    runtime.variables.state = { fact: "new-page-value" };
    runtime.variables.event = {};
    runtime.variables.result = null;
    gate.resolve({ value: "late-result" });
    await work;
    expect(runtime.variables.state).toEqual({ fact: "new-page-value" });
    expect(runtime.variables.event).toEqual({});
    expect(runtime.variables.result).toBe(null);
});

test("late async Validator output cannot emit feedback or continue the old event", async () => {
    const gate = deferred();
    const validatorKey = `cc02_late_validator_${Date.now()}`;
    registry.category("pda_runtime_validators").add(validatorKey, {
        validate: () => gate.promise,
    });
    const runtime = Object.create(PdaBuilderRuntime.prototype);
    Object.assign(runtime, {
        isDestroyed: false, generation: 5,
        variables: { app: {}, page: { key: "old" }, context: {}, state: { fact: "old" }, event: {}, result: null },
        ui: { loading: false, message: "", messageType: "info" },
    });
    const node = { id: "confirm", props: {}, events: { click: {
        validators: [{ key: validatorKey }],
        calls: [{ type: "local", key: "set", params: { path: "fact", value: "late" } }],
        message: { text: "old-page message" }, focus: "scan", navigate: "old-target",
    } } };
    const work = runtime.processEvent({
        node, eventName: "click", detail: {}, pageKey: "old", generation: 5, requestKey: "late-validator",
    });
    await Promise.resolve();
    runtime.generation = 6;
    runtime.variables.page = { key: "new" };
    runtime.variables.state = { fact: "new-page-value" };
    runtime.variables.event = {};
    runtime.variables.result = null;
    const navigations = [];
    runtime.loadPage = async (key) => navigations.push(key);
    gate.resolve({ valid: true });
    await work;
    expect(runtime.variables.state).toEqual({ fact: "new-page-value" });
    expect(runtime.variables.event).toEqual({});
    expect(runtime.variables.result).toBe(null);
    expect(runtime.ui.message).toBe("");
    expect(navigations).toEqual([]);
});

test("queue resumes after a rejected item and cancels pending events from the old page", async () => {
    const gate = deferred();
    const processed = [];
    const queue = new RuntimeEventQueue({
        limit: 2,
        isCurrent: (generation) => generation === 2,
        process: async (item) => {
            processed.push(item.detail.value);
            if (item.detail.value === "fail") throw new Error("expected");
            if (item.detail.value === "wait") await gate.promise;
        },
        onError: () => {},
    });
    const stale = queue.enqueue({ generation: 1, pageKey: "old", detail: { value: "stale" } });
    const status = await stale;
    expect(status.cancelled).toBe(true);
    const failure = queue.enqueue({ generation: 2, pageKey: "new", detail: { value: "fail" } });
    const next = queue.enqueue({ generation: 2, pageKey: "new", detail: { value: "ok" } });
    await Promise.all([failure, next]);
    expect(processed).toEqual(["fail", "ok"]);
});

test("queue overflow is explicit while the active item is awaiting", async () => {
    const gate = deferred();
    const queue = new RuntimeEventQueue({
        limit: 1,
        isCurrent: () => true,
        process: async (item) => { if (item.detail.value === "active") await gate.promise; },
        onError: () => {},
    });
    const active = queue.enqueue({ generation: 1, pageKey: "p", detail: { value: "active" } });
    await Promise.resolve();
    const pending = queue.enqueue({ generation: 1, pageKey: "p", detail: { value: "pending" } });
    const overflow = await queue.enqueue({ generation: 1, pageKey: "p", detail: { value: "overflow" } });
    expect(overflow).toEqual({ accepted: false, reason: "overflow" });
    gate.resolve();
    await Promise.all([active, pending]);
});

test("every registered PDA base component mounts, binds its controls and routes configured events", async () => {
    const componentNames = [
        "PageHeader", "ScanInput", "TextInput", "NumberInput", "SelectionInput",
        "RecordCardList", "StatusMessage", "ActionButton", "ActionBar", "Container", "Section",
    ];
    const descriptors = new Map(componentNames.map((key) => [
        `${key}@1.0`, { key, version: "1.0", registry_key: `beesmart_pda_builder.${key}` },
    ]));
    const events = [];
    const focusCalls = [];
    const runtime = {
        ui: { loading: false }, generation: 1, pageState: { revision: 0 },
        componentValues: (node) => node.props || {},
        titleText: (value) => typeof value === "object" ? value?.en_US || "" : String(value || ""),
        dispatch: (node, name, detail) => events.push({ id: node.id, name, detail }),
        focusNode: (nodeId) => {
            focusCalls.push(nodeId);
            document.querySelector(`[data-pda-node="${CSS.escape(nodeId)}"] input`)?.focus();
        },
        getComponent: (node) => resolveRuntimeComponent(node, descriptors),
        isVisible: () => true,
    };
    const mount = async (node) => {
        const Component = resolveRuntimeComponent(node, descriptors);
        await mountWithCleanup(Component, {
            props: { node, runtime }, env: {}, noMainContainer: true, translateFn: (value) => value,
        });
        await animationFrame();
        return document.querySelector(`[data-pda-node="${CSS.escape(node.id)}"]`);
    };

    let root = await mount({ id: "base_header", type: "PageHeader", componentVersion: "1.0",
        props: { title: "Receipt", subtitle: "Dock 2" } });
    expect(root.querySelector("h2").textContent).toBe("Receipt");
    expect(root.querySelector("p").textContent).toBe("Dock 2");

    root = await mount({ id: "base_scan", type: "ScanInput", componentVersion: "1.0",
        props: { label: "Scan item", placeholder: "Barcode" } });
    const scanInput = root.querySelector("input");
    expect(scanInput.placeholder).toBe("Barcode");
    expect(document.activeElement).toBe(scanInput);
    expect(focusCalls.includes("base_scan")).toBe(true);
    scanInput.value = "SKU-77";
    scanInput.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true }));
    expect(scanInput.value).toBe("");
    expect(events.at(-1)).toEqual({ id: "base_scan", name: "scan", detail: { value: "SKU-77" } });

    root = await mount({ id: "base_text", type: "TextInput", componentVersion: "1.0",
        props: { label: "Reference", placeholder: "Enter reference", value: "IN-1" } });
    const textInput = root.querySelector("input");
    expect(textInput.value).toBe("IN-1");
    textInput.value = "IN-2";
    textInput.dispatchEvent(new Event("input", { bubbles: true }));
    expect(events.at(-1)).toEqual({ id: "base_text", name: "input", detail: { value: "IN-2" } });

    root = await mount({ id: "base_number", type: "NumberInput", componentVersion: "1.0",
        props: { label: "Quantity", min: 1, max: 12, step: 1, value: 2 } });
    const numberInput = root.querySelector("input");
    expect(numberInput.type).toBe("number");
    expect(numberInput.min).toBe("1");
    expect(numberInput.max).toBe("12");
    expect(numberInput.step).toBe("1");
    numberInput.value = "4";
    numberInput.dispatchEvent(new Event("input", { bubbles: true }));
    expect(events.at(-1).detail.value).toBe("4");

    root = await mount({ id: "base_select", type: "SelectionInput", componentVersion: "1.0",
        props: { label: "Tracking", value: "lot", options: [
            { value: "none", label: "Untracked" }, { value: "lot", label: "Lot" },
        ] } });
    const select = root.querySelector("select");
    expect(select.value).toBe("lot");
    select.value = "none";
    select.dispatchEvent(new Event("change", { bubbles: true }));
    expect(events.at(-1)).toEqual({ id: "base_select", name: "input", detail: { value: "none" } });

    root = await mount({ id: "base_cards", type: "RecordCardList", componentVersion: "1.0",
        props: { title: "Lines", items: [{ id: 1, title: "Trail Shoe", subtitle: "SKU-1", status: "Ready" }] } });
    expect(root.textContent).toMatch(/Lines/);
    expect(root.textContent).toMatch(/Trail Shoe/);
    expect(root.textContent).toMatch(/Ready/);

    root = await mount({ id: "base_message", type: "StatusMessage", componentVersion: "1.0",
        props: { text: "Saved", tone: "success" } });
    expect(root.getAttribute("role")).toBe("status");
    expect(root.className.includes("is_success")).toBe(true);

    root = await mount({ id: "base_button", type: "ActionButton", componentVersion: "1.0",
        props: { label: "Confirm", variant: "primary" } });
    root.click();
    expect(events.at(-1)).toEqual({ id: "base_button", name: "click", detail: {} });

    root = await mount({ id: "base_action_bar", type: "ActionBar", componentVersion: "1.0", props: {}, children: [{
        id: "bar_confirm", type: "ActionButton", componentVersion: "1.0", props: { label: "Bar Confirm" },
    }] });
    expect(root.querySelector("button").textContent).toMatch(/Bar Confirm/);
    root.querySelector("button").click();
    expect(events.at(-1).id).toBe("bar_confirm");

    root = await mount({ id: "base_container", type: "Container", componentVersion: "1.0",
        props: { layout: "horizontal" }, children: [{
            id: "container_text", type: "TextInput", componentVersion: "1.0", props: { label: "Child field" },
        }] });
    expect(root.className.includes("is_horizontal")).toBe(true);
    expect(root.querySelector('[data-pda-node="container_text"] input')).not.toBe(null);

    root = await mount({ id: "base_section", type: "Section", componentVersion: "1.0",
        props: { title: "Contents" }, children: [{
            id: "section_message", type: "StatusMessage", componentVersion: "1.0", props: { text: "Counted" },
        }] });
    expect(root.querySelector("h3").textContent).toBe("Contents");
    expect(root.querySelector('[data-pda-node="section_message"]').textContent).toBe("Counted");
});
