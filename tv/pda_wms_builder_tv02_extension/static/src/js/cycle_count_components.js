/** @odoo-module **/

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import "./cycle_count_plugins";

class ExtensionWidget extends Component {
    static props = { node: Object, runtime: Object, revision: { type: Number, optional: true } };
    get config() { return this.props.node; }
    get runtime() { return this.props.runtime; }
    get values() { return this.runtime.resolveValue(this.config.props || {}); }
}

export class CountTicketPicker extends ExtensionWidget {
    static template = "pda_wms_builder_tv02_extension.CountTicketPicker";
    select(ticket) { this.runtime.emit(this.config, "select", { ticket_code: ticket.code }); }
}

export class CycleCountCapture extends ExtensionWidget {
    static template = "pda_wms_builder_tv02_extension.CycleCountCapture";
    get product() { return this.values.product || null; }
    get pending() { return this.values.pending || {}; }
    get tracking() { return this.product?.tracking || "none"; }
    get ready() {
        if (!this.product || this.tracking === "serial") return false;
        const quantity = Number(this.pending.quantity);
        return Number.isFinite(quantity) && quantity > 0 && (this.tracking !== "lot" || Boolean(this.pending.lot_id));
    }
    get projectedTotal() {
        const merge = registry.category("pda_runtime_merges").get("tv02_count_accumulate");
        const existing = (this.values.facts || []).find((row) =>
            row.product_id === this.product?.id && row.location_id === this.values.scope?.location_id
            && (row.package_id || false) === (this.values.scope?.package_id || false)
            && (row.lot_id || false) === (this.pending.lot_id || false));
        return merge.apply(existing?.quantity || 0, Number(this.pending.quantity || 0), { maximum: 100000 });
    }
    inputQuantity(event) {
        const raw = event.target.value;
        this.runtime.emit(this.config, "input", { field: "quantity", value: raw === "" ? null : Number(raw) });
    }
    confirm() {
        if (!this.ready) return;
        this.runtime.emit(this.config, "confirm", {
            product_id: this.product.id,
            lot_id: this.tracking === "lot" ? this.pending.lot_id : false,
            quantity: this.tracking === "serial" ? 1 : Number(this.pending.quantity),
        });
    }
}

export const extensionComponents = { CountTicketPicker, CycleCountCapture };
const components = registry.category("pda_runtime_components");
for (const [key, component] of Object.entries(extensionComponents)) {
    if (!components.contains(key)) components.add(key, component);
}
