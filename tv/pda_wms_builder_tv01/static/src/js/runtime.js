/** @odoo-module **/

import { onMounted, onWillStart, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { BarcodeRuntimeBase } from "./barcode_runtime_base";

export class PdaRuntime extends BarcodeRuntimeBase {
    static template = "pda_wms_builder_tv01.Runtime";

    setup() {
        super.setup();
        this.rootRef = useRef("runtimeRoot");
        this.pageState = useState({ definition: null, bindingRevision: 0 });
        this.busy = false;
        this.pendingScans = [];
        this.variables = useState({
            app: { title: "PDA Runtime" },
            page: {},
            context: this.props.action?.context || {},
            state: { message: "", message_type: "info" },
            event: {},
            result: null,
        });
        onWillStart(async () => {
            await this.loadPage(this.props.action?.params?.page_key);
        });
        onMounted(async () => {
            for (const node of this.page?.components || []) {
                if (node.events?.load) await this.emit(node, "load", {});
            }
            this.focusNode("scan");
        });
    }

    getComponent(type) {
        return registry.category("pda_runtime_components").get(type, null);
    }

    get page() { return this.pageState.definition; }

    componentProps(node) { return { node, runtime: this }; }

    goBack() { window.history.back(); }

    async loadPage(pageKey) {
        const definition = await this.orm.call("pda.runtime.service", "get_page_definition", [pageKey]);
        if (!definition || !Array.isArray(definition.components)) throw new Error("Invalid PDA page definition.");
        this.pageState.definition = definition;
        this.variables.page = { key: definition.key, title: definition.title };
        const state = this.variables.state;
        for (const key of Object.keys(state)) delete state[key];
        Object.assign(state, { message: "", message_type: "info", ...(definition.initialState || {}) });
        this.pageState.bindingRevision++;
    }

    resolvePath(path) {
        if (typeof path !== "string" || !path) return undefined;
        return path.split(".").reduce((value, segment) => {
            if (value === null || value === undefined) return undefined;
            return value[segment];
        }, this.variables);
    }

    resolveValue(value) {
        if (Array.isArray(value)) return value.map((item) => this.resolveValue(item));
        if (value && typeof value === "object") {
            if (Object.keys(value).length === 1 && typeof value.$ref === "string") return this.resolvePath(value.$ref);
            return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, this.resolveValue(item)]));
        }
        return value;
    }

    writePath(path, value) {
        const parts = path.split(".");
        if (parts.length < 2 || !["app", "page", "context", "state", "event", "result"].includes(parts[0])) {
            throw new Error("Binding target must use a supported runtime variable.");
        }
        let target = this.variables;
        for (const part of parts.slice(0, -1)) target = target[part] ||= {};
        target[parts.at(-1)] = value;
    }

    matches(condition) {
        if (condition === undefined || condition === null) return false;
        if (typeof condition === "boolean") return condition;
        if (condition.all) return condition.all.every((item) => this.matches(item));
        if (condition.any) return condition.any.some((item) => this.matches(item));
        if (condition.not) return !this.matches(condition.not);
        if (condition.type) {
            const evaluator = registry.category("pda_runtime_conditions").get(condition.type, null);
            if (!evaluator) throw new Error(`Condition plugin '${condition.type}' is not registered`);
            return Boolean(evaluator.evaluate(this, condition));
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

    emit(node, eventName, detail) {
        return this.executeEvent(node, eventName, detail);
    }

    async handleScan(value) {
        if (this.busy) {
            if (this.pendingScans.length < 20) this.pendingScans.push(value);
            else this.showMessage("Scan queue is full; wait for the current lookup", "warning");
            return;
        }
        const scanNode = (this.page?.components || []).find((node) => node.type === "ScanInput");
        if (scanNode) {
            try {
                const parsers = scanNode.props?.parsers || [];
                let parsed = { format: "text", value };
                for (const key of parsers) {
                    const parser = registry.category("pda_runtime_parsers").get(key, null);
                    if (!parser) throw new Error(`Barcode parser '${key}' is not registered`);
                    const result = await parser.parse(value, this);
                    if (result) { parsed = result; break; }
                }
                await this.emit(scanNode, "scan", { value, parsed });
            } catch (error) {
                this.showMessage(this.formatError(error), "danger");
            }
        }
    }

    async onBarcodeScanned(value) {
        if (!this.busy && value) await this.handleScan(value);
    }

    async executeEvent(node, eventName, detail) {
        const definition = node.events?.[eventName];
        if (!definition || this.busy) return;
        this.variables.event = {
            type: eventName, node_id: node.id,
            request_key: globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`,
            ...detail,
        };
        this.busy = true;
        this.state.loading = true;
        try {
            if (definition.guard && !this.matches(definition.guard)) {
                throw new Error(definition.guardMessage || "Complete the current input before switching objects.");
            }
            const validationErrors = await this.runValidators(definition.validators || [], { node, eventName, detail });
            if (validationErrors.length) {
                this.showMessage(validationErrors[0].message || "Input validation failed", "warning");
                return;
            }
            if (definition.type === "focus") this.focusNode(definition.target || "scan");
            await this.executeCalls(definition.calls || []);
            for (const route of definition.routes || []) {
                if (this.matches(route.when)) {
                    await this.executeCalls(route.calls || []);
                    if (route.stop !== false) break;
                }
            }
            if (definition.assign) {
                for (const [target, source] of Object.entries(definition.assign)) {
                    this.writePath(target.startsWith("state.") ? target : `state.${target}`, this.resolvePath(source));
                }
            }
            if (definition.message && (!definition.message.when || this.matches(definition.message.when))) {
                this.showMessage(this.resolveValue(definition.message.text), definition.message.type || "info");
            } else if (definition.messageElse) {
                this.showMessage(this.resolveValue(definition.messageElse.text), definition.messageElse.type || "warning");
            }
            if (definition.navigate) await this.loadPage(definition.navigate);
            if (definition.focus) this.focusNode(definition.focus);
        } catch (error) {
            this.showMessage(this.formatError(error), "danger");
        } finally {
            this.state.loading = false;
            this.busy = false;
            this.pageState.bindingRevision++;
            if (eventName === "scan") {
                this._safeSetTimeout(() => this.focusNode(node.id), 0);
                if (this.pendingScans.length) {
                    const nextScan = this.pendingScans.shift();
                    this._safeSetTimeout(() => this.handleScan(nextScan), 0);
                }
            }
        }
    }

    async executeCalls(calls) {
        for (const call of calls) {
            const actionType = call.type || "orm";
            const handler = registry.category("pda_runtime_actions").get(actionType, null);
            if (!handler) throw new Error(`Action plugin '${actionType}' is not registered`);
            const result = await handler.execute(this, call);
            this.variables.result = result;
            for (const [target, source] of Object.entries(call.assign || {})) {
                this.writePath(target.startsWith("state.") ? target : `state.${target}`, this.resolvePath(source));
            }
        }
    }

    async runValidators(validations, context = {}) {
        const errors = [];
        for (const rule of validations) {
            if (rule.when && !this.matches(rule.when)) continue;
            const validator = registry.category("pda_runtime_validators").get(rule.key, null);
            if (!validator) throw new Error(`Validator '${rule.key}' is not registered`);
            const value = this.resolveValue(rule.value);
            const result = await validator.validate(value, rule.params || {}, { runtime: this, ...context });
            if (result && result.valid === false) errors.push({ key: rule.key, message: result.message || "Invalid value" });
        }
        return errors;
    }

    showMessage(text, type = "info") {
        super.showMessage(text, type);
        if (this.variables?.state) {
            this.variables.state.message = text;
            this.variables.state.message_type = type;
        }
    }

    focusNode(nodeId) {
        const node = this.rootRef.el?.querySelector(`[data-pda-node="${CSS.escape(nodeId)}"] input`);
        node?.focus();
    }
}
