/** @odoo-module **/

import { Component, onMounted, useRef } from "@odoo/owl";
import { registry } from "@web/core/registry";

class RuntimeWidget extends Component {
    static props = { node: Object, runtime: Object, revision: { type: Number, optional: true } };
    get config() { return this.props.node; }
    get runtime() { return this.props.runtime; }
    get values() { return this.runtime.resolveValue(this.config.props || {}); }
    get children() { return this.config.children || []; }
    getComponent(type) { return this.runtime.getComponent(type); }
    display(value) {
        if (Array.isArray(value)) return value.length > 1 ? value[1] : value[0];
        if (value && typeof value === "object") return value.display_name || value.name || JSON.stringify(value);
        return value ?? "";
    }
    onInput(ev) {
        const value = this.config.type === "NumberInput" && ev.target.value !== ""
            ? Number(ev.target.value) : ev.target.value;
        this.runtime.emit(this.config, "input", { value, checked: ev.target.checked });
    }
    click() { this.runtime.emit(this.config, "click", {}); }
    scan(ev) {
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        const value = ev.target.value.trim();
        ev.target.value = "";
        if (value) this.runtime.handleScan(value);
    }
    isDisabled() {
        return this.values.disabled === true || (this.config.props || {}).disabledWhen
            && this.runtime.matches((this.config.props || {}).disabledWhen);
    }
}

class PageHeader extends RuntimeWidget { static template = "pda_wms_builder_tv01.PageHeader"; }
class ScanInput extends RuntimeWidget {
    static template = "pda_wms_builder_tv01.ScanInput";
    setup() {
        this.inputRef = useRef("scanInput");
        onMounted(() => this.inputRef.el?.focus());
    }
}
class TextInput extends RuntimeWidget { static template = "pda_wms_builder_tv01.TextInput"; }
class NumberInput extends RuntimeWidget { static template = "pda_wms_builder_tv01.NumberInput"; }
class RecordCardList extends RuntimeWidget { static template = "pda_wms_builder_tv01.RecordCardList"; }
class StatusMessage extends RuntimeWidget { static template = "pda_wms_builder_tv01.StatusMessage"; }
class ActionButton extends RuntimeWidget { static template = "pda_wms_builder_tv01.ActionButton"; }
class ActionBar extends RuntimeWidget { static template = "pda_wms_builder_tv01.ActionBar"; }

export const runtimeComponents = {
    PageHeader, ScanInput, TextInput, NumberInput, RecordCardList, StatusMessage, ActionButton, ActionBar,
};

const components = registry.category("pda_runtime_components");
for (const [name, component] of Object.entries(runtimeComponents)) {
    components.add(name, component);
}
