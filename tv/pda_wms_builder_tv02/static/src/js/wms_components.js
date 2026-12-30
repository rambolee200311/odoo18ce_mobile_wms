/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";

class WmsWidget extends Component {
    static props = { node: Object, runtime: Object, revision: { type: Number, optional: true } };
    get config() { return this.props.node; }
    get runtime() { return this.props.runtime; }
    get values() { return this.runtime.resolveValue(this.config.props || {}); }
}

export class OperationSummary extends WmsWidget {
    static template = "pda_wms_builder_tv02.OperationSummary";
}

export class ProductTrackingInput extends WmsWidget {
    static template = "pda_wms_builder_tv02.ProductTrackingInput";

    get product() { return this.values.product || null; }
    get pending() { return this.values.pending || {}; }
    get tracking() { return this.product?.tracking || "none"; }
    get quantity() { return Number(this.pending.quantity || 0); }
    get isReady() {
        if (!this.product) return false;
        if (this.tracking === "serial") return false;
        if (!Number.isFinite(this.quantity) || this.quantity <= 0) return false;
        return this.tracking !== "lot" || Boolean(this.pending.lot_id);
    }

    onQuantityInput(event) {
        const raw = event.target.value;
        this.runtime.emit(this.config, "input", { field: "quantity", value: raw === "" ? null : Number(raw) });
    }

    confirm() {
        if (!this.isReady) return;
        const value = {
            product_id: this.product.id,
            lot_id: this.tracking === "lot" ? this.pending.lot_id : false,
            quantity: this.tracking === "serial" ? 1 : this.quantity,
        };
        this.runtime.emit(this.config, "confirm", { value });
    }
}

export class PlanFactBoard extends WmsWidget {
    static template = "pda_wms_builder_tv02.PlanFactBoard";

    get rows() {
        const byKey = new Map();
        for (const row of this.values.plan || []) byKey.set(row.scope_key, { key: row.scope_key, plan: row, fact: null });
        for (const row of this.values.facts || []) {
            const item = byKey.get(row.scope_key) || { key: row.scope_key, plan: null, fact: null };
            item.fact = row;
            byKey.set(row.scope_key, item);
        }
        return [...byKey.values()].map((item) => ({
            ...item,
            location: item.plan?.location || item.fact?.location || "",
            package: item.plan?.package || item.fact?.package || "",
            product: item.plan?.product || item.fact?.product || "",
            lot: item.plan?.lot || item.fact?.lot || "",
            planned: item.plan?.quantity || 0,
            actual: item.fact?.quantity || 0,
            fact_id: item.fact?.id || false,
            tracking: item.plan?.tracking || item.fact?.tracking || "none",
            different: Number(item.plan?.quantity || 0) !== Number(item.fact?.quantity || 0),
        }));
    }

    updateQuantity(event, row) {
        if (row.fact_id) this.runtime.emit(this.config, "update", { fact_id: row.fact_id, quantity: Number(event.target.value) });
    }

    remove(row) {
        if (row.fact_id) this.runtime.emit(this.config, "delete", { fact_id: row.fact_id });
    }
}

export const wmsComponents = { OperationSummary, ProductTrackingInput, PlanFactBoard };
const components = registry.category("pda_runtime_components");
for (const [key, component] of Object.entries(wmsComponents)) {
    if (!components.contains(key)) components.add(key, component);
}
