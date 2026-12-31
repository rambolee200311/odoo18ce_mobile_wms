/** @odoo-module **/

import { Component, onMounted, useRef } from "@odoo/owl";
import { registerRuntimeComponent } from "./component_registry";

class RuntimeWidget extends Component {
    static props = { node: Object, runtime: Object, revision: { type: Number, optional: true } };
    get config() { return this.props.node; }
    get runtime() { return this.props.runtime; }
    get values() { return this.runtime.componentValues(this.config); }
    get children() { return this.config.children || []; }
    getComponent(node) { return this.runtime.getComponent(node); }
    titleText(value) { return this.runtime.titleText(value); }
    onInput(ev) {
        const value = ev.target.value;
        this.runtime.dispatch(this.config, "input", { value });
    }
    onEnter(ev) {
        if (ev.key !== "Enter") return;
        ev.preventDefault();
        const value = ev.target.value.trim();
        ev.target.value = "";
        if (value) this.runtime.dispatch(this.config, "scan", { value });
    }
    onClick() { this.runtime.dispatch(this.config, "click", {}); }
}

class PageHeader extends RuntimeWidget { static template = "pda_wms_builder.PageHeader"; }
class ScanInput extends RuntimeWidget {
    static template = "pda_wms_builder.ScanInput";
    setup() {
        this.inputRef = useRef("scanInput");
        onMounted(() => this.runtime.focusNode(this.config.id, this.runtime.generation));
    }
}
class StatusMessage extends RuntimeWidget { static template = "pda_wms_builder.StatusMessage"; }
class TextInput extends RuntimeWidget { static template = "pda_wms_builder.TextInput"; }
class NumberInput extends RuntimeWidget { static template = "pda_wms_builder.NumberInput"; }
class SelectionInput extends RuntimeWidget { static template = "pda_wms_builder.SelectionInput"; }
class RecordCardList extends RuntimeWidget { static template = "pda_wms_builder.RecordCardList"; }
class ActionButton extends RuntimeWidget { static template = "pda_wms_builder.ActionButton"; }
class ActionBar extends RuntimeWidget { static template = "pda_wms_builder.ActionBar"; }
class Container extends RuntimeWidget { static template = "pda_wms_builder.Container"; }
class Section extends RuntimeWidget { static template = "pda_wms_builder.Section"; }

const namespace = "beesmart_pda_builder.";
for (const [name, component] of Object.entries({
    PageHeader, ScanInput, StatusMessage, TextInput, NumberInput, SelectionInput,
    RecordCardList, ActionButton, ActionBar, Container, Section,
})) {
    // 命名空间避免正式 addon 与已安装 TV 原型在同一 Odoo Registry 中冲突。
    registerRuntimeComponent(namespace + name, component);
}
