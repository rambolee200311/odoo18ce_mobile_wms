/** @odoo-module **/

import { onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { BarcodeRuntimeBase } from "./barcode_runtime_base";
import { RuntimeEventQueue } from "./event_queue";
import { resolveRuntimeComponent } from "./component_registry";
import { resolveRuntimePlugin } from "./plugin_registry";

const StaleEvent = Symbol("stale-runtime-event");

export class PdaBuilderRuntime extends BarcodeRuntimeBase {
    static template = "pda_wms_builder.Runtime";

    setup() {
        super.setup();
        this.pageState = useState({ definition: null, revision: 0, descriptorIndex: new Map(), pluginIndex: new Map() });
        this.variables = useState({
            app: {}, page: {}, context: {}, state: {}, event: {}, result: null,
        });
        this.generation = 0;
        this.eventQueue = new RuntimeEventQueue({
            limit: 20,
            isCurrent: (generation, pageKey) => this.isCurrent(generation, pageKey),
            process: (item) => this.processEvent(item),
            onError: (error, item) => {
                if (this.isCurrent(item.generation, item.pageKey)) {
                    this.showMessage(this.formatError(error), "danger", item.generation);
                    this.ui.loading = false;
                }
            },
        });
        onWillUnmount(() => {
            this.generation++;
            this.eventQueue.close();
        });
        onWillStart(async () => {
            const params = this.props.action?.params || {};
            const initialPage = params.page_key || "";
            await this.loadPage(initialPage);
        });
    }

    get page() { return this.pageState.definition; }
    get regions() { return this.page?.page?.regions || {}; }
    get regionHeader() { return this.regions.header || []; }
    get regionContent() { return this.regions.content || []; }
    get regionActionBar() { return this.regions.actionBar || []; }

    titleText(value) {
        if (typeof value === "string") return value;
        if (!value || typeof value !== "object") return "";
        const lang = this.env.services.user?.context?.lang || "en_US";
        return value[lang] || value.en_US || Object.values(value)[0] || "";
    }

    isVisible(node) {
        return !node.visibleWhen || this.matches(node.visibleWhen);
    }

    isCurrent(generation, pageKey) {
        return !this.isDestroyed && generation === this.generation
            && (!pageKey || pageKey === this.variables.page.key);
    }

    async loadPage(pageKey, expectedGeneration = null) {
        if (this.isDestroyed || (expectedGeneration !== null && !this.isCurrent(expectedGeneration, this.variables.page.key))) {
            return false;
        }
        const generation = ++this.generation;
        this.eventQueue?.cancelStale(generation);
        this.ui.loading = true;
        this.ui.message = "";
        this.pageState.definition = null;
        try {
            const result = await this.orm.call(
                "pda.wms.builder.runtime.service", "get_published_page",
                [this.variables.app.key || this.props.action?.params?.application_key, pageKey || null]
            );
            if (!this.isCurrent(generation, "")) return false;
            const pageKeyResolved = result.page.page.key;
            const descriptors = new Map(result.component_descriptors.map((item) => [
                `${item.key}@${item.version}`, item,
            ]));
            const plugins = new Map((result.plugin_descriptors || []).map((item) => [
                `${item.kind}:${item.key}@${item.version}`, item,
            ]));
            this.pageState.descriptorIndex = descriptors;
            this.pageState.pluginIndex = plugins;
            this.pageState.definition = result.page;
            this.pageState.revision++;
            this.variables.app = {
                ...result.application,
                start_page_key: result.start_page_key,
            };
            this.variables.page = {
                key: pageKeyResolved,
                title: result.page.page.title || {},
            };
            this.variables.context = result.context || {};
            this.variables.state = this.initialState(result.page.variables);
            this.variables.event = {};
            this.variables.result = null;
            this.ui.loading = false;
            for (const node of this.allNodes()) {
                if (node.events?.load) this.dispatch(node, "load", {});
            }
            return true;
        } catch (error) {
            if (this.isCurrent(generation, "")) {
                this.ui.loading = false;
                this.showMessage(this.formatError(error), "danger", generation);
            }
            return false;
        }
    }

    initialState(variables) {
        const initial = variables?.initial?.state;
        return initial && typeof initial === "object" && !Array.isArray(initial) ? { ...initial } : {};
    }

    allNodes() {
        const result = [];
        const pending = [...this.regionHeader, ...this.regionContent, ...this.regionActionBar];
        while (pending.length) {
            const node = pending.shift();
            if (!node || typeof node !== "object") continue;
            result.push(node);
            if (Array.isArray(node.children)) pending.unshift(...node.children);
        }
        return result;
    }

    getComponent(node) {
        return resolveRuntimeComponent(node, this.pageState.descriptorIndex);
    }

    componentValues(node) {
        const descriptor = this.pageState.descriptorIndex.get(`${node.type}@${node.componentVersion}`);
        const values = { ...(descriptor?.descriptor?.defaults || {}), ...this.resolveValue(node.props || {}) };
        for (const [property, binding] of Object.entries(node.bindings || {})) {
            values[property] = this.resolveValue(binding);
        }
        return values;
    }

    resolvePath(path) {
        if (typeof path !== "string" || !path) return undefined;
        return path.split(".").reduce((value, part) => value == null ? undefined : value[part], this.variables);
    }

    resolveValue(value) {
        if (Array.isArray(value)) return value.map((item) => this.resolveValue(item));
        if (value && typeof value === "object") {
            if (Object.keys(value).length === 1 && typeof value.$bind === "string") return this.resolvePath(value.$bind);
            if (Object.keys(value).length === 1 && typeof value.$event === "string") return this.resolvePath(`event.${value.$event}`);
            if (Object.keys(value).length === 1 && typeof value.$result === "string") return this.resolvePath(`result.${value.$result}`);
            if (Object.keys(value).length === 1 && value.$condition) return this.matches(value.$condition);
            return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, this.resolveValue(item)]));
        }
        return value;
    }

    writeState(path, value) {
        const parts = path.startsWith("state.") ? path.slice(6).split(".") : path.split(".");
        if (!parts.length || parts.some((part) => !part) || ["__proto__", "constructor", "prototype"].some((part) => parts.includes(part))) {
            throw new Error("The configured state path is invalid.");
        }
        let target = this.variables.state;
        for (const part of parts.slice(0, -1)) {
            if (!target[part] || typeof target[part] !== "object") target[part] = {};
            target = target[part];
        }
        target[parts.at(-1)] = value;
        // Child widgets receive the Runtime as a prop. Bump the shared render
        // revision so nested bindings and conditional widgets refresh after
        // state writes, including when their nested reactive read is not tracked.
        this.pageState.revision++;
    }

    matches(condition) {
        if (condition === null || condition === undefined) return false;
        if (typeof condition === "boolean") return condition;
        if (condition.all) return condition.all.every((item) => this.matches(item));
        if (condition.any) return condition.any.some((item) => this.matches(item));
        if (condition.not) return !this.matches(condition.not);
        if (condition.plugin) {
            const { implementation } = this.resolvePlugin("condition", condition);
            return Boolean(implementation.evaluate({
                params: this.resolveValue(condition.params || {}), runtime: this,
            }));
        }
        const actual = this.resolvePath(condition.path);
        const expected = this.resolveValue(condition.value);
        switch (condition.op || "truthy") {
            case "truthy": return Boolean(actual);
            case "not_truthy": return !actual;
            case "eq": return actual === expected;
            case "ne": return actual !== expected;
            case "gt": return actual > expected;
            case "gte": return actual >= expected;
            case "lt": return actual < expected;
            case "lte": return actual <= expected;
            case "in": return Array.isArray(expected) && expected.includes(actual);
            default: return false;
        }
    }

    dispatch(node, eventName, detail) {
        if (!this.page || this.isDestroyed) return Promise.resolve({ accepted: false, reason: "inactive" });
        const event = {
            node,
            eventName,
            detail,
            pageKey: this.variables.page.key,
            generation: this.generation,
            requestKey: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`,
        };
        const result = this.eventQueue.enqueue(event);
        result.then((status) => {
            if (!status.accepted && status.reason === "overflow" && this.isCurrent(event.generation, event.pageKey)) {
                this.showMessage("Input queue is full; wait for the current operation.", "warning", event.generation);
            }
        });
        return result;
    }

    async processEvent(item) {
        const { node, eventName, detail, generation, pageKey } = item;
        if (!this.isCurrent(generation, pageKey)) return;
        const eventDefinition = node.events?.[eventName];
        this.variables.event = Object.freeze({
            type: eventName, node_id: node.id, page_key: pageKey,
            request_key: item.requestKey, ...detail,
        });
        this.variables.result = null;
        this.ui.loading = true;
        try {
            let payload = detail;
            if (eventName === "scan") payload = await this.parseScan(node, detail, generation, pageKey);
            if (!this.isCurrent(generation, pageKey)) return;
            if (eventName === "scan") {
                // 把标准化后的 Parser 输出放入当前事件作用域，供校验、路由和动作统一绑定。
                this.variables.event = Object.freeze({ ...this.variables.event, ...payload });
            }
            if (eventName === "input") this.applyInputBinding(node, payload.value, generation, pageKey);
            if (!eventDefinition) return;
            if (eventDefinition.guard && !this.matches(eventDefinition.guard)) {
                throw new Error(eventDefinition.guardMessage || "Complete the current input before continuing.");
            }
            if (!await this.runValidators(eventDefinition.validators || [], node, eventName, payload, generation, pageKey)) return;
            if (!this.isCurrent(generation, pageKey)) return;
            await this.executeCalls(eventDefinition.calls || [], generation, pageKey, item.requestKey);
            if (!this.isCurrent(generation, pageKey)) return;
            for (const route of eventDefinition.routes || []) {
                if (this.matches(route.when)) {
                    await this.executeCalls(route.calls || [], generation, pageKey, item.requestKey);
                    if (!this.isCurrent(generation, pageKey) || route.stop !== false) break;
                }
            }
            if (!this.isCurrent(generation, pageKey)) return;
            for (const [target, source] of Object.entries(eventDefinition.assign || {})) {
                if (!this.isCurrent(generation, pageKey)) return;
                this.writeState(target, this.resolvePath(source));
            }
            if (eventDefinition.navigate) {
                await this.loadPage(eventDefinition.navigate, generation);
                return;
            }
            if (eventDefinition.message && (!eventDefinition.message.when || this.matches(eventDefinition.message.when))) {
                this.showMessage(this.resolveValue(eventDefinition.message.text), eventDefinition.message.type || "info", generation);
            } else if (eventDefinition.messageElse) {
                this.showMessage(this.resolveValue(eventDefinition.messageElse.text), eventDefinition.messageElse.type || "warning", generation);
            }
            if (eventDefinition.focus) this.focusNode(eventDefinition.focus, generation);
        } catch (error) {
            if (error !== StaleEvent && this.isCurrent(generation, pageKey)) this.showMessage(this.formatError(error), "danger", generation);
        } finally {
            if (this.isCurrent(generation, pageKey)) this.ui.loading = false;
        }
    }

    async parseScan(node, detail, generation, pageKey) {
        let parsed = { format: "text", value: detail.value };
        const registryCategory = registry.category("pda_runtime_parsers");
        for (const parserRef of node.props?.parsers || []) {
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            const { implementation: parser } = this.pageState?.pluginIndex
                ? this.resolvePlugin("parser", parserRef)
                : { implementation: registryCategory.get(typeof parserRef === "string" ? parserRef : parserRef.key, null) };
            if (!parser) throw new Error(`Barcode parser '${typeof parserRef === "string" ? parserRef : parserRef.key}' is not registered.`);
            const result = await parser.parse(detail.value, this);
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            if (result) { parsed = result; break; }
        }
        return { ...detail, parsed };
    }

    async runValidators(rules, node, eventName, detail, generation, pageKey) {
        const category = registry.category("pda_runtime_validators");
        for (const rule of rules) {
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            if (rule.when && !this.matches(rule.when)) continue;
            const { implementation: validator } = this.pageState?.pluginIndex
                ? this.resolvePlugin("validator", rule)
                : { implementation: category.get(rule.key, null) };
            if (!validator) throw new Error(`Validator '${rule.key}' is not registered.`);
            const result = await validator.validate(this.resolveValue(rule.value), rule.params || {}, {
                runtime: this, node, eventName, detail,
            });
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            if (result?.valid === false) {
                this.showMessage(result.message || "Input validation failed.", "warning", generation);
                return false;
            }
        }
        return true;
    }

    async executeCalls(calls, generation, pageKey, requestKey) {
        for (const call of calls) {
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            const actionType = call.type || "local";
            let result;
            if (actionType === "local") {
                result = await this.executeLocal(call, generation, pageKey);
            } else {
                const handler = registry.category("pda_builder_runtime_actions").get(actionType, null);
                if (!handler) throw new Error(`Action executor '${actionType}' is not registered.`);
                // Action 插件返回数据；页面状态和 UI 副作用由 Runtime 在生命周期复核后提交。
                result = await handler.execute(this, call, { generation, pageKey, requestKey });
            }
            if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
            this.variables.result = result;
            for (const [target, source] of Object.entries(call.assign || {})) {
                if (!this.isCurrent(generation, pageKey)) throw StaleEvent;
                this.writeState(target, this.resolvePath(source));
            }
        }
    }

    async executeLocal(call, generation, pageKey) {
        const params = this.resolveValue(call.params || {});
        switch (call.key) {
            case "set": this.writeState(params.path, params.value); return params.value;
            case "message":
                if (this.isCurrent(generation, pageKey)) this.showMessage(params.text || "", params.tone || "info", generation);
                return { shown: true };
            case "focus": this.focusNode(params.node || "scan", generation); return { focused: params.node || "scan" };
            case "navigate":
                await this.loadPage(params.page, generation);
                return { page: params.page };
            default: {
                const category = registry.category("pda_runtime_local_actions");
                const action = this.pageState?.pluginIndex
                    ? this.resolvePlugin("local_action", call).implementation
                    : category.get(call.key, null);
                if (!action) throw new Error(`Local action '${call.key}' is not supported.`);
                return action.execute({ params, runtime: this, generation, pageKey });
            }
        }
    }

    resolvePlugin(kind, reference) {
        const key = typeof reference === "string" ? reference : reference?.key || reference?.plugin;
        const pluginIndex = this.pageState?.pluginIndex;
        const version = typeof reference === "object" && reference?.version
            ? reference.version
            : [...(pluginIndex?.keys() || [])]
                .find((candidate) => candidate.startsWith(`${kind}:${key}@`))?.split("@").at(-1);
        if (!key || !version) throw new Error(`Runtime ${kind} reference is incomplete.`);
        return resolveRuntimePlugin(kind, key, version, pluginIndex);
    }

    applyInputBinding(node, value, generation, pageKey) {
        if (!this.isCurrent(generation, pageKey)) return;
        const binding = node.bindings?.value;
        if (binding && typeof binding.$bind === "string" && binding.$bind.startsWith("state.")) {
            this.writeState(binding.$bind, value);
        }
    }

    showMessage(message, type = "info", generation = this.generation) {
        if (!this.isCurrent(generation, this.variables.page.key)) return;
        this.ui.message = String(message || "");
        this.ui.messageType = type;
    }

    formatError(error) {
        const message = error?.data?.message || error?.message;
        if (typeof message !== "string" || !message) return "The operation could not be completed.";
        return message.replace(/^odoo\.exceptions\.[^:]+:\s*/, "").split("\n")[0].slice(0, 240);
    }

    focusNode(nodeId, generation = this.generation) {
        if (!this.isCurrent(generation, this.variables.page.key) || !this.rootRef.el) return;
        const node = this.rootRef.el.querySelector(`[data-pda-node="${CSS.escape(nodeId)}"] input`);
        node?.focus();
    }

    goHome() {
        const pageKey = this.variables.app.start_page_key;
        if (pageKey && pageKey !== this.variables.page.key) this.loadPage(pageKey, this.generation);
    }

}

registry.category("actions").add("pda_wms_builder.runtime", PdaBuilderRuntime);
