/** @odoo-module **/

import { Component, onMounted, onPatched, onWillUpdateProps, useState } from "@odoo/owl";
import { registerRuntimeComponent } from "@pda_wms_builder/js/component_registry";
import { resolveRuntimePlugin, registerRuntimePlugin } from "@pda_wms_builder/js/plugin_registry";

class WmsWidget extends Component {
    static props = { node: Object, runtime: Object, revision: { type: Number, optional: true } };
    get config() { return this.props.node; }
    get runtime() { return this.props.runtime; }
    get values() { return this.runtime.componentValues(this.config); }
    get rows() { return Array.isArray(this.values.items) ? this.values.items : []; }
    title(value) { return this.runtime.titleText(value); }
    emit(name, detail) { return this.runtime.dispatch(this.config, name, detail); }
}

class ProductCaptureWidget extends WmsWidget {
    get productLabel() { return this.values.product?.display_name || this.values.product?.name || ""; }
}

class ProductTrackingInput extends ProductCaptureWidget {
    static template = "pda_wms_builder_wms.ProductTrackingInput";
    setup() {
        const values = this.values;
        this.draft = useState({
            productId: values.product?.id || values.product?.key || null,
            lot: "", serial: "", quantity: values.tracking === "serial" ? 1 : Number(values.quantity || 0),
        });
        this.refocusAfterProps = false;
        onMounted(() => this.focusInput());
        onPatched(() => {
            if (this.refocusAfterProps) {
                this.refocusAfterProps = false;
                this.focusInput();
            }
        });
        onWillUpdateProps((nextProps) => {
            const next = nextProps.runtime.componentValues(nextProps.node);
            const nextId = next.product?.id || next.product?.key || null;
            const nextTracking = next.tracking || next.product?.tracking || "none";
            if (nextId !== this.draft.productId || nextTracking !== this.tracking) {
                this.draft.productId = nextId;
                this.draft.lot = "";
                this.draft.serial = "";
                this.draft.quantity = nextTracking === "serial" ? 1 : Number(next.quantity || 0);
                this.refocusAfterProps = true;
            }
        });
    }
    get tracking() { return this.values.tracking || this.values.product?.tracking || "none"; }
    focusInput() {
        const selector = this.tracking === "serial" ? "input[data-field='serial']"
            : this.tracking === "lot" ? "input[data-field='lot']" : "input[data-field='quantity']";
        document.querySelector(`[data-pda-node="${CSS.escape(this.config.id)}"] ${selector}`)?.focus();
    }
    onValueInput(ev) {
        const field = ev.target.dataset.field;
        this.draft[field] = field === "quantity" ? Number(ev.target.value) : ev.target.value;
    }
    onConfirm() {
        const quantity = this.tracking === "serial" ? 1 : Number(this.draft.quantity);
        if (!Number.isFinite(quantity) || quantity <= 0) return;
        return this.emit("confirm", {
            product: this.values.product || null,
            tracking: this.tracking,
            lot: this.tracking === "lot" ? this.draft.lot.trim() : "",
            serial: this.tracking === "serial" ? this.draft.serial.trim() : "",
            quantity,
        });
    }
}

class ProductQuantityInput extends ProductCaptureWidget {
    static template = "pda_wms_builder_wms.ProductQuantityInput";
    setup() {
        const values = this.values;
        this.draft = useState({
            productId: values.product?.id || values.product?.key || null,
            productCode: values.productCode || "",
            quantity: Number(values.quantity ?? values.defaultQuantity ?? 1),
        });
        this.externalQuantity = values.quantity ?? values.defaultQuantity ?? 1;
        this.focusField = values.focusField || "productCode";
        this.refocusAfterProps = false;
        onMounted(() => this.focusInput());
        onPatched(() => {
            if (this.refocusAfterProps) {
                this.refocusAfterProps = false;
                this.focusInput();
            }
        });
        onWillUpdateProps((nextProps) => {
            const next = nextProps.runtime.componentValues(nextProps.node);
            const nextId = next.product?.id || next.product?.key || null;
            const nextQuantity = next.quantity ?? next.defaultQuantity ?? 1;
            const productChanged = nextId !== this.draft.productId;
            if (productChanged) {
                this.draft.productId = nextId;
                this.draft.productCode = "";
                this.focusField = next.product ? "quantity" : (next.focusField || "productCode");
                this.refocusAfterProps = true;
            }
            if (productChanged || nextQuantity !== this.externalQuantity) {
                this.draft.quantity = Number(nextQuantity);
                this.externalQuantity = nextQuantity;
            }
        });
    }
    focusInput() {
        document.querySelector(`[data-pda-node="${CSS.escape(this.config.id)}"] input[data-field='${this.focusField}']`)?.focus();
    }
    onProductKeydown(ev) {
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        const code = this.draft.productCode.trim();
        if (code) this.emit("identify", { code });
        this.draft.productCode = "";
    }
    onValueInput(ev) {
        this.draft[ev.target.dataset.field] = Number(ev.target.value);
    }
    onConfirm() {
        const quantity = Number(this.draft.quantity);
        if (!Number.isFinite(quantity) || quantity <= 0) return;
        return this.emit("confirm", {
            product: this.values.product || null,
            productCode: this.draft.productCode.trim(),
            quantity,
        });
    }
}

class OperationSummary extends WmsWidget { static template = "pda_wms_builder_wms.OperationSummary"; }
class RecordEditor extends WmsWidget {
    static template = "pda_wms_builder_wms.RecordEditor";
    setup() {
        this.draft = useState({ record: { ...(this.values.record || {}) } });
        onWillUpdateProps((nextProps) => {
            this.draft.record = { ...(nextProps.runtime.componentValues(nextProps.node).record || {}) };
        });
    }
    fieldValue(field) { return this.draft.record[field.key] ?? ""; }
    onFieldInput(ev) {
        const field = (this.values.fields || []).find((item) => item.key === ev.target.dataset.field);
        if (!field) return;
        const value = ev.target.value;
        this.draft.record[field.key] = field.type === "number" && value !== "" ? Number(value) : value;
    }
    onSave() { return this.emit("save", { record: { ...this.draft.record } }); }
    onDelete() { return this.emit("delete", { id: this.draft.record.id || this.draft.record.key }); }
}
class PlanFactBoard extends WmsWidget {
    static template = "pda_wms_builder_wms.PlanFactBoard";
    get rows() {
        const plan = this.values.plan || [];
        const fact = this.values.fact || [];
        const mergeRef = this.values.mergeStrategy;
        const compareRef = this.values.compareStrategy;
        const strategies = this.runtime.pageState.pluginIndex;
        let actual = fact;
        if (mergeRef && strategies) {
            const mergeKey = typeof mergeRef === "string" ? mergeRef : mergeRef.key || mergeRef.plugin;
            const { implementation } = resolveRuntimePlugin("merge_strategy", mergeKey, mergeRef.version, strategies);
            actual = implementation.merge(fact, mergeRef.params || {});
        }
        if (compareRef && strategies) {
            const compareKey = typeof compareRef === "string" ? compareRef : compareRef.key || compareRef.plugin;
            const { implementation } = resolveRuntimePlugin("compare_strategy", compareKey, compareRef.version, strategies);
            return implementation.compare(plan, actual, compareRef.params || {});
        }
        return [...plan, ...actual].map((row) => ({ ...row, difference: 0 }));
    }
    rowFromEvent(ev) {
        const key = ev.currentTarget.closest("article")?.dataset.rowKey;
        return this.rows.find((row) => String(row.id || row.key) === key);
    }
    onEdit(ev) {
        const row = this.rowFromEvent(ev);
        if (row) return this.emit("edit", { record: row });
    }
    onDelete(ev) {
        const row = this.rowFromEvent(ev);
        if (row) return this.emit("delete", { id: row.id || row.key });
    }
}
class SourceTargetContext extends WmsWidget { static template = "pda_wms_builder_wms.SourceTargetContext"; }
class PalletContent extends WmsWidget { static template = "pda_wms_builder_wms.PalletContent"; }

const componentNamespace = "beesmart_pda_builder_wms.";
for (const [name, component] of Object.entries({
    ProductTrackingInput, OperationSummary, RecordEditor, PlanFactBoard, SourceTargetContext, PalletContent,
    ProductQuantityInput,
})) registerRuntimeComponent(componentNamespace + name, component);

const plugin = (apiVersion, value) => Object.assign({ apiVersion }, value);
const registerWmsPlugin = (kind, key, implementation, implementationName) =>
    registerRuntimePlugin(kind, key, implementation, componentNamespace + implementationName);
registerWmsPlugin("validator", "beesmart_wms.required", plugin("1", {
    validate(value, params = {}) { return value === null || value === undefined || value === ""
        ? { valid: false, message: params.message || "A value is required." } : { valid: true }; },
}), "required");
registerWmsPlugin("validator", "beesmart_wms.number_range", plugin("1", {
    validate(value, params = {}) {
        const allowed = new Set(["min", "max", "minInclusive", "maxInclusive", "message"]);
        if (!params || typeof params !== "object" || Array.isArray(params)) {
            throw new TypeError("Number range parameters must be an object.");
        }
        for (const key of Object.keys(params)) {
            if (!allowed.has(key)) throw new TypeError(`Unknown number range parameter '${key}'.`);
        }
        const hasMin = Number.isFinite(params.min);
        const hasMax = Number.isFinite(params.max);
        if (!hasMin && !hasMax) throw new TypeError("At least one numeric range bound is required.");
        if (hasMin && hasMax && params.min > params.max) throw new TypeError("Number range minimum cannot exceed maximum.");
        for (const key of ["minInclusive", "maxInclusive"]) {
            if (key in params && typeof params[key] !== "boolean") throw new TypeError(`${key} must be boolean.`);
        }
        const numeric = typeof value === "number" ? value : (typeof value === "string" && value.trim() ? Number(value) : NaN);
        let valid = Number.isFinite(numeric);
        if (valid && hasMin) valid = params.minInclusive === false ? numeric > params.min : numeric >= params.min;
        if (valid && hasMax) valid = params.maxInclusive === false ? numeric < params.max : numeric <= params.max;
        return valid ? { valid: true } : { valid: false, message: params.message || "Number is outside the allowed range." };
    },
}), "number_range");
registerWmsPlugin("condition", "beesmart_wms.has_value", plugin("1", {
    evaluate({ params, runtime }) { return Boolean(runtime.resolvePath(params.path)); },
}), "has_value");
registerWmsPlugin("local_action", "beesmart_wms.normalize_record", plugin("1", {
    execute({ params }) {
        if (!params.value || typeof params.value !== "object" || Array.isArray(params.value)) {
            throw new TypeError("The record value must be an object.");
        }
        return Object.fromEntries(Object.entries(params.value).map(([key, value]) => [key,
            typeof value === "string" ? value.trim() : value]));
    },
}), "normalize_record");
registerWmsPlugin("parser", "beesmart_wms.trim_code", plugin("1", {
    parse(value) {
        const normalized = String(value || "").trim();
        return normalized ? { format: "text", value: normalized } : null;
    },
}), "trim_code");
registerWmsPlugin("merge_strategy", "beesmart_wms.sum_by_key", plugin("1", {
    merge(rows, params = {}) {
        const keyField = params.keyField || "key";
        const valueField = params.valueField || "quantity";
        const merged = new Map();
        for (const row of rows || []) {
            const key = row[keyField];
            const current = merged.get(key) || { ...row, [valueField]: 0 };
            current[valueField] += Number(row[valueField] || 0);
            merged.set(key, current);
        }
        return [...merged.values()];
    },
}), "sum_by_key");
registerWmsPlugin("compare_strategy", "beesmart_wms.compare_quantity", plugin("1", {
    compare(plan, fact, params = {}) {
        const keyField = params.keyField || "key";
        const quantityField = params.quantityField || "quantity";
        const rows = new Map();
        for (const row of plan || []) rows.set(row[keyField], { ...row, plan: Number(row[quantityField] || 0), fact: 0 });
        for (const row of fact || []) {
            const existing = rows.get(row[keyField]) || { ...row, plan: 0, fact: 0 };
            existing.fact += Number(row[quantityField] || 0);
            rows.set(row[keyField], existing);
        }
        return [...rows.values()].map((row) => ({ ...row, difference: row.fact - row.plan }));
    },
}), "compare_quantity");
registerWmsPlugin("orm_action", "beesmart_wms.orm_action_contract", plugin("1", {
    describe() { return { metadataOnly: true }; },
}), "orm_action_contract");
