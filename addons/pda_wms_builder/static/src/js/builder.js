/** @odoo-module **/

import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useBus } from "@web/core/utils/hooks";
import { CodeEditor } from "@web/core/code_editor/code_editor";
import { useRecordObserver } from "@web/model/relational_model/utils";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { _t } from "@web/core/l10n/translation";
import { PdaBuilderRuntime } from "./runtime";

const APPLICATION_MODEL = "pda.wms.builder.application";
const BUILDER_TEMPLATES = [
    ["home", "Home"], ["list", "List"], ["operation", "Operation"], ["form", "Form"],
];

function cloneJson(value) {
    return JSON.parse(JSON.stringify(value));
}

function newNodeId() {
    return globalThis.crypto?.randomUUID?.() || `node_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

function keyFromTitle(value) {
    const slug = String(value || "page").normalize("NFKD").toLowerCase()
        .replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
    return slug || "page";
}

function titleMap(value) {
    return { en_US: String(value || "") };
}

/** Parse JSON Action-contract text before it reaches the model's Json field. */
export function parseJsonContractDraft(value) {
    return JSON.parse(value);
}

/** Map both supported Action argument contracts to the editable binding rows. */
export function actionArgumentDescriptors(action) {
    const schema = action?.args_schema;
    if (Array.isArray(schema)) return schema;
    if (!schema || typeof schema !== "object" || schema.type !== "array") return [];

    const required = new Set(schema.required || []);
    if (Array.isArray(schema.prefixItems)) {
        return schema.prefixItems.map((item, index) => ({
            name: item.name || item.title || `arg_${index + 1}`,
            type: item.type || "string",
            required: required.has(item.name || item.title || `arg_${index + 1}`),
            default: item.default,
        }));
    }

    // 固定长度的 JSON Schema 参数可由元数据生成绑定行；变长数组仍通过高级 JSON 编辑配置。
    const count = Number.isInteger(schema.maxItems) ? Math.min(Math.max(schema.maxItems, 0), 16) : 0;
    return Array.from({ length: count }, (_, index) => ({
        name: `arg_${index + 1}`,
        type: schema.items?.type || "string",
        required: index < (schema.minItems || 0),
        default: schema.items?.default,
    }));
}

/** Odoo 18's standard Json widget is display-only; this editor keeps the stored contract JSON. */
class JsonContractEditor extends Component {
    static template = "pda_wms_builder.JsonContractEditor";
    static components = { CodeEditor };
    static props = { ...standardFieldProps };

    setup() {
        this.state = useState({ value: "{}", error: "" });
        this.isDirty = false;
        useRecordObserver((record) => {
            if (!this.isDirty) {
                this.state.value = JSON.stringify(record.data[this.props.name] ?? {}, null, 2);
                this.state.error = "";
            }
        });
        const { model } = this.props.record;
        useBus(model.bus, "WILL_SAVE_URGENTLY", () => this.commitChanges());
        useBus(model.bus, "NEED_LOCAL_CHANGES", ({ detail }) =>
            detail.proms.push(this.commitChanges())
        );
    }

    get sessionId() {
        return `pda-json-${this.props.record.resId || "new"}-${this.props.name}`;
    }

    onChange(value) {
        this.state.value = value;
        this.state.error = "";
        this.isDirty = true;
        this.props.record.model.bus.trigger("FIELD_IS_DIRTY", true);
    }

    onBlur() {
        try {
            parseJsonContractDraft(this.state.value);
            this.state.error = "";
            return this.commitChanges();
        } catch (error) {
            this.state.error = _t("Enter valid JSON before saving this Action contract.");
            return undefined;
        }
    }

    async commitChanges() {
        if (this.props.readonly || !this.isDirty) return;
        let parsed;
        try {
            parsed = parseJsonContractDraft(this.state.value);
        } catch (error) {
            this.state.error = _t("Enter valid JSON before saving this Action contract.");
            throw new Error("Invalid JSON in ORM Action contract.");
        }
        await this.props.record.update({ [this.props.name]: parsed });
        this.state.value = JSON.stringify(parsed, null, 2);
        this.state.error = "";
        this.isDirty = false;
        this.props.record.model.bus.trigger("FIELD_IS_DIRTY", false);
    }
}

registry.category("fields").add("pda_json_editor", {
    component: JsonContractEditor,
    displayName: _t("JSON Contract Editor"),
    supportedTypes: ["json"],
});

export function makePageDefinition(key, title, template = "operation") {
    return {
        page: {
            key,
            title: titleMap(title),
            template,
            regions: { header: [], content: [], actionBar: [] },
        },
        variables: { initial: { state: {} } },
        events: {},
        navigation: { targets: [] },
        references: { components: [], plugins: [], actions: [], scripts: [] },
    };
}

export function makeComponentNode(descriptor, id = newNodeId()) {
    const metadata = descriptor?.descriptor || {};
    return {
        id,
        type: descriptor.key,
        componentVersion: descriptor.version,
        props: cloneJson(metadata.defaults || {}),
        bindings: {},
        events: {},
        ...(metadata.children ? { children: [] } : {}),
    };
}

/** Keep declared references derived from the real page nodes and event calls. */
export function rebuildPageReferences(pageDefinition) {
    const references = { components: new Set(), plugins: new Set(), actions: new Map(), scripts: new Set() };
    const addCondition = (condition) => {
        if (!condition || typeof condition !== "object") return;
        if (condition.plugin) references.plugins.add(typeof condition.plugin === "string" ? condition.plugin : condition.plugin.key);
        for (const value of Object.values(condition)) {
            if (Array.isArray(value)) value.forEach(addCondition);
            else if (value && typeof value === "object") addCondition(value);
        }
    };
    const addCalls = (calls = []) => {
        for (const call of calls) {
            if (!call || typeof call !== "object") continue;
            if (call.type === "orm") references.actions.set(call.key, call.version);
            else if (call.type === "script") references.scripts.add(call.key);
            else if (call.type === "local" && !["set", "message", "focus", "navigate"].includes(call.key)) {
                references.plugins.add(call.key);
            }
        }
    };
    const walk = (nodes = []) => {
        for (const node of nodes) {
            if (!node || typeof node !== "object") continue;
            references.components.add(node.type);
            for (const parser of node.props?.parsers || []) {
                references.plugins.add(typeof parser === "string" ? parser : parser.key);
            }
            addCondition(node.visibleWhen);
            for (const event of Object.values(node.events || {})) {
                addCondition(event?.guard);
                for (const validator of event?.validators || []) references.plugins.add(validator.key);
                addCalls(event?.calls);
                for (const route of event?.routes || []) {
                    addCondition(route.when);
                    addCalls(route.calls);
                }
            }
            walk(node.children || []);
        }
    };
    const regions = pageDefinition?.page?.regions || {};
    Object.values(regions).forEach(walk);
    for (const event of Object.values(pageDefinition?.events || {})) {
        addCondition(event?.guard);
        for (const validator of event?.validators || []) references.plugins.add(validator.key);
        addCalls(event?.calls);
        for (const route of event?.routes || []) {
            addCondition(route.when);
            addCalls(route.calls);
        }
    }
    pageDefinition.references = {
        components: [...references.components].filter(Boolean).sort(),
        plugins: [...references.plugins].filter(Boolean).sort(),
        actions: [...references.actions].map(([key, revision]) => ({ key, revision: String(revision || "") })),
        scripts: [...references.scripts].filter(Boolean).sort(),
    };
    return pageDefinition;
}

function makeBlankApplicationDefinition() {
    const page = makePageDefinition("home", "Home", "home");
    return {
        protocolVersion: "1.0",
        menus: [{ key: "home", title: titleMap("Home"), sequence: 10, parentKey: null, targetPageKey: "home" }],
        pages: [page],
    };
}

function makeTemplatePage(template, title) {
    const page = makePageDefinition(keyFromTitle(title), title, template);
    const header = {
        id: newNodeId(), type: "PageHeader", componentVersion: "1.0",
        props: { title: String(title || ""), subtitle: "" }, bindings: {}, events: {},
    };
    page.page.regions.header.push(header);
    if (template === "operation") {
        page.page.regions.content.push({
            id: newNodeId(), type: "ScanInput", componentVersion: "1.0",
            props: { label: "Scan a barcode", placeholder: "Scan and press Enter", parsers: [] },
            bindings: {}, events: {},
        });
        page.page.regions.content.push({
            id: newNodeId(), type: "StatusMessage", componentVersion: "1.0",
            props: { text: "Ready", tone: "info" }, bindings: {}, events: {},
        });
    } else if (template === "list") {
        page.page.regions.content.push({
            id: newNodeId(), type: "RecordCardList", componentVersion: "1.0",
            props: { title: "Records", items: [], emptyText: "No records yet" }, bindings: {}, events: {},
        });
    } else if (template === "form") {
        page.page.regions.content.push({
            id: newNodeId(), type: "TextInput", componentVersion: "1.0",
            props: { label: "Reference", placeholder: "Enter a reference", value: "" }, bindings: {}, events: {},
        });
        page.page.regions.content.push({
            id: newNodeId(), type: "NumberInput", componentVersion: "1.0",
            props: { label: "Quantity", value: 1, min: 0, step: 1 }, bindings: {}, events: {},
        });
    }
    if (template !== "list") {
        page.page.regions.actionBar.push({
            id: newNodeId(), type: "ActionBar", componentVersion: "1.0", props: {}, bindings: {}, events: {},
            children: [{
                id: newNodeId(), type: "ActionButton", componentVersion: "1.0",
                props: { label: "Continue", variant: "primary" }, bindings: {}, events: {},
            }],
        });
    }
    return rebuildPageReferences(page);
}

function safeError(error) {
    const message = error?.data?.message || error?.message || "The request could not be completed.";
    return String(message).replace(/^odoo\.exceptions\.[^:]+:\s*/, "").split("\n")[0].slice(0, 260);
}

/**
 * A read-only preview adapter over the shipped Runtime renderer. It uses the
 * same registered OWL components while deliberately bypassing every configured
 * event/plugin/action path. Preview is UI inspection, never a test executor.
 */
export class PdaBuilderUIPreview extends PdaBuilderRuntime {
    static template = "pda_wms_builder.BuilderPreview";

    async loadPage(pageKey) {
        const params = this.props.action?.params || {};
        const pageDefinition = params.preview_page;
        if (!pageDefinition?.page?.key) {
            this.ui.loading = false;
            this.showMessage("Preview page definition is unavailable.", "danger");
            return false;
        }
        this.generation++;
        this.eventQueue?.cancelStale(this.generation);
        this.ui.loading = true;
        try {
            const safePage = cloneJson(pageDefinition);
            const removeBehavior = (nodes = []) => {
                for (const node of nodes) {
                    delete node.visibleWhen;
                    node.events = {};
                    if (Array.isArray(node.children)) removeBehavior(node.children);
                }
            };
            Object.values(safePage.page.regions || {}).forEach(removeBehavior);
            const descriptors = await this.orm.call(
                "pda.wms.builder.runtime.service", "get_component_descriptors", [],
            );
            this.pageState.descriptorIndex = new Map(descriptors.map((item) => [
                `${item.key}@${item.version}`, item,
            ]));
            this.pageState.pluginIndex = new Map();
            this.pageState.definition = safePage;
            this.pageState.revision++;
            this.variables.app = params.application || { title: "UI Preview", version: "Draft" };
            this.variables.page = { key: safePage.page.key, title: safePage.page.title || {} };
            this.variables.context = {};
            this.variables.state = this.initialState(safePage.variables);
            this.variables.event = {};
            this.variables.result = null;
            this.ui.message = "";
            this.ui.loading = false;
            return true;
        } catch (error) {
            this.ui.loading = false;
            this.showMessage(this.formatError(error), "danger");
            return false;
        }
    }

    isVisible() {
        // 纯 UI 预览不运行配置条件、Condition 插件或任何依赖业务数据的逻辑。
        return true;
    }

    matches() {
        // 属性绑定即使携带条件，也不能让纯 UI 预览执行 Condition 插件。
        return false;
    }

    async processEvent(item) {
        if (!this.isCurrent(item.generation, item.pageKey)) return;
        if (item.eventName === "input") {
            this.applyInputBinding(item.node, item.detail?.value, item.generation, item.pageKey);
        }
        this.showMessage("UI Preview — configured actions are disabled.", "warning", item.generation);
    }

    goHome() {
        this.props.onExit?.();
    }
}

export class PdaBuilderWorkspace extends Component {
    static template = "pda_wms_builder.Builder";
    static components = { PdaBuilderUIPreview };

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({
            screen: "workspace", loading: true, busy: false, status: "", statusType: "info",
            applications: [], partners: [], companies: [], descriptors: [], plugins: [], actions: [], scripts: [],
            app: null, definition: null, draftRevision: 0, publishedVersion: null,
            selectedPageKey: null, selectedNodeId: null, selectedMenuKey: null,
            inspectorTab: "Properties", leftTab: "Components", selectedEvent: "click",
            selectedActionKey: "", selectedScriptKey: "", dirty: false, validation: null,
            versions: [], componentSearch: "", applicationSearch: "",
            showPageForm: false, pageName: "New page", pageTemplate: "operation",
            showCreateForm: false, newApplicationName: "New PDA Application", newApplicationTemplate: "blank",
            showJsonEditor: false, jsonDraft: "", jsonError: "", draggedComponent: null,
            history: [], redo: [], sortBy: "write_date desc, id desc", previewPage: null,
        });
        this.previewAction = null;
        this.previewProps = null;
        this._onKeyDown = (ev) => this.onKeyDown(ev);
        document.addEventListener("keydown", this._onKeyDown);
        onWillUnmount(() => document.removeEventListener("keydown", this._onKeyDown));
        onWillStart(async () => {
            await this.loadCatalogs();
            await this.loadWorkspace();
        });
    }

    get currentPage() {
        return this.state.definition?.pages?.find((item) => item.page?.key === this.state.selectedPageKey) || null;
    }

    get selectedNode() {
        return this.currentPage ? this.findNode(this.state.selectedNodeId)?.node || null : null;
    }

    get currentPageTitle() {
        const title = this.currentPage?.page?.title;
        return typeof title === "string" ? title : title?.en_US || Object.values(title || {})[0] || "Page";
    }

    get menuForSelectedPage() {
        return (this.state.definition?.menus || []).find((menu) => menu.targetPageKey === this.state.selectedPageKey);
    }

    get descriptorGroups() {
        const groups = new Map();
        for (const descriptor of this.state.descriptors) {
            const group = descriptor.descriptor?.group || "Components";
            if (!groups.has(group)) groups.set(group, []);
            groups.get(group).push(descriptor);
        }
        return [...groups.entries()].map(([name, items]) => ({ name, items }));
    }

    get selectedDescriptor() {
        const node = this.selectedNode;
        return node && this.state.descriptors.find((item) => item.key === node.type && item.version === node.componentVersion);
    }

    get selectedProperties() {
        const node = this.selectedNode;
        const schema = this.selectedDescriptor?.descriptor?.props;
        if (!node || !schema?.properties) return [];
        return Object.entries(schema.properties).map(([name, definition]) => ({
            name,
            definition,
            value: node.props?.[name] ?? schema.defaults?.[name] ?? definition.default ?? "",
            binding: node.bindings?.[name]?.$bind || "",
        }));
    }

    get bindingCandidates() {
        const candidates = [
            { path: "result", label: "result · latest Action result", type: "object" },
            { path: "context", label: "context · page context", type: "object" },
        ];
        const eventDefinition = (this.selectedDescriptor?.descriptor?.events || [])
            .find((item) => item.name === this.state.selectedEvent);
        for (const [name, type] of Object.entries(eventDefinition?.parameters || {})) {
            candidates.push({ path: `event.${name}`, label: `event.${name} · component event`, type });
        }
        const initial = this.currentPage?.variables?.initial?.state || {};
        for (const [key, value] of Object.entries(initial)) {
            candidates.push({ path: `state.${key}`, label: `state.${key} · page state`, type: Array.isArray(value) ? "array" : typeof value });
        }
        const known = new Set(candidates.map((item) => item.path));
        for (const node of this.allNodes()) {
            const descriptor = this.state.descriptors.find((item) => item.key === node.type && item.version === node.componentVersion);
            for (const output of descriptor?.descriptor?.outputs || []) {
                const parts = String(output).split(".");
                const path = parts.length > 1 ? `event.${parts.at(-1)}` : `state.${output}`;
                const event = (descriptor.descriptor.events || []).find((item) => item.name === parts[0]);
                const type = event?.parameters?.[parts.at(-1)];
                if (!known.has(path)) candidates.push({ path, label: `${path} · ${descriptor.descriptor.label || node.type} output`, type });
                known.add(path);
            }
        }
        for (const call of this.currentEventCalls) {
            const schema = this.actionForCall(call)?.result_schema;
            for (const [name, property] of Object.entries(schema?.properties || {})) {
                const path = `result.${name}`;
                if (!known.has(path)) candidates.push({ path, label: `${path} · Action result`, type: property.type });
                known.add(path);
            }
        }
        return candidates;
    }

    bindingCandidatesFor(type) {
        if (!type) return this.bindingCandidates;
        const wanted = Array.isArray(type) ? type : [type];
        return this.bindingCandidates.filter((candidate) => !candidate.type
            || wanted.includes(candidate.type)
            || (wanted.includes("number") && candidate.type === "integer"));
    }

    get selectedEventDefinition() {
        if (!this.selectedNode) return null;
        return this.selectedNode.events?.[this.state.selectedEvent] || null;
    }

    formatJson(value) {
        // OWL 模板没有 JSON 全局对象时，仍通过组件方法安全格式化元数据结构。
        try {
            return JSON.stringify(value ?? {}, null, 2);
        } catch {
            return "{}";
        }
    }

    get currentEventCalls() {
        return this.selectedEventDefinition?.calls || [];
    }

    get activeTemplateNames() {
        return BUILDER_TEMPLATES;
    }

    async loadCatalogs() {
        try {
            const [descriptors, plugins, actions, scripts, partners, companies] = await Promise.all([
                this.orm.call("pda.wms.builder.runtime.service", "get_component_descriptors", []),
                this.orm.call("pda.wms.builder.runtime.service", "get_plugin_descriptors", []),
                this.orm.call("pda.wms.builder.runtime.service", "get_action_catalog", []),
                this.orm.searchRead("pda.wms.builder.script.asset", [["script_type", "=", "library"]],
                    ["id", "name", "stable_key", "revision", "review_state"],
                    { order: "name, id", limit: 500 }),
                this.orm.searchRead("res.partner", [["active", "=", true]],
                    ["id", "name", "is_company"], { order: "name, id", limit: 500 }),
                this.orm.searchRead("res.company", [], ["id", "name"], { order: "name, id", limit: 100 }),
            ]);
            this.state.descriptors = descriptors;
            this.state.plugins = plugins;
            this.state.actions = actions;
            this.state.scripts = scripts;
            this.state.partners = partners;
            this.state.companies = companies;
        } catch (error) {
            this.setStatus(`Could not load Builder resources: ${safeError(error)}`, "danger");
        }
    }

    async loadWorkspace() {
        this.state.loading = true;
        try {
            this.state.applications = await this.orm.searchRead(APPLICATION_MODEL, [["active", "=", true]],
                ["id", "name", "stable_key", "owner_user_id", "owner_partner_id", "company_id",
                    "scope_model_id", "scope_res_id", "draft_revision", "published_version_id",
                    "draft_definition_json", "write_date", "allowed_user_ids"], {
                order: this.state.sortBy,
                limit: 200,
            });
        } catch (error) {
            this.setStatus(`Could not load Applications: ${safeError(error)}`, "danger");
        } finally {
            this.state.loading = false;
        }
    }

    setStatus(message, type = "info") {
        this.state.status = String(message || "");
        this.state.statusType = type;
        if (message && type !== "info") this.notification.add(message, { type });
    }

    async refreshCatalogs() {
        await this.loadCatalogs();
        this.setStatus("Public resource catalog refreshed.", "success");
    }

    async createApplication() {
        this.state.busy = true;
        try {
            const title = this.state.newApplicationName.trim() || "New PDA Application";
            const id = await this.orm.call(APPLICATION_MODEL, "create", [{ name: title }]);
            const definition = makeBlankApplicationDefinition();
            if (this.state.newApplicationTemplate !== "blank") {
                definition.pages[0] = makeTemplatePage(this.state.newApplicationTemplate, "Home");
                definition.pages[0].page.key = "home";
                definition.pages[0].page.template = this.state.newApplicationTemplate;
                rebuildPageReferences(definition.pages[0]);
            }
            await this.orm.call(APPLICATION_MODEL, "action_save_draft", [[id], definition, 0]);
            this.state.showCreateForm = false;
            await this.loadWorkspace();
            await this.openApplication(id);
            this.setStatus("Application created as a draft.", "success");
        } catch (error) {
            this.setStatus(`Application could not be created: ${safeError(error)}`, "danger");
        } finally {
            this.state.busy = false;
        }
    }

    async openApplication(id) {
        try {
            let app = this.state.applications.find((item) => item.id === Number(id));
            if (!app) {
                const rows = await this.orm.read(APPLICATION_MODEL, [Number(id)], [
                    "id", "name", "stable_key", "owner_user_id", "owner_partner_id", "company_id", "scope_model_id",
                    "scope_res_id", "draft_revision", "published_version_id", "draft_definition_json", "write_date", "allowed_user_ids",
                ]);
                app = rows[0];
            }
            if (!app) return;
            this.state.app = app;
            this.state.definition = cloneJson(app.draft_definition_json || makeBlankApplicationDefinition());
            this.state.draftRevision = app.draft_revision || 0;
            this.state.publishedVersion = app.published_version_id?.[1] || null;
            this.state.versions = await this.loadVersions();
            this.state.selectedPageKey = this.state.definition.pages?.[0]?.page?.key || null;
            this.state.selectedMenuKey = this.state.definition.menus?.[0]?.key || null;
            this.state.selectedNodeId = null;
            this.state.dirty = false;
            this.state.validation = null;
            this.state.history = [];
            this.state.redo = [];
            this.state.screen = "application";
        } catch (error) {
            this.setStatus(`Application could not be opened: ${safeError(error)}`, "danger");
        }
    }

    async copyApplication(id) {
        this.state.busy = true;
        try {
            const result = await this.orm.call(APPLICATION_MODEL, "action_copy_application", [[Number(id)]]);
            const copiedId = result?.res_id;
            await this.loadWorkspace();
            if (copiedId) await this.openApplication(copiedId);
            this.setStatus("Application copied to an independent draft.", "success");
        } catch (error) {
            this.setStatus(`Application could not be copied: ${safeError(error)}`, "danger");
        } finally {
            this.state.busy = false;
        }
    }

    async deactivateApplication(id) {
        const app = this.state.applications.find((item) => item.id === Number(id));
        if (!app || !window.confirm(`Deactivate “${app.name}”?`)) return;
        try {
            await this.orm.call(APPLICATION_MODEL, "write", [[app.id], { active: false }]);
            await this.loadWorkspace();
            this.setStatus("Application deactivated.", "success");
        } catch (error) {
            this.setStatus(`Application could not be deactivated: ${safeError(error)}`, "danger");
        }
    }

    setSortOrder(ev) {
        const choices = {
            recent: "write_date desc, id desc", name: "name, id", status: "active desc, write_date desc, id desc",
        };
        this.state.sortBy = choices[ev.target.value] || choices.recent;
        this.loadWorkspace();
    }

    openCreateApplication() {
        this.state.newApplicationName = "New PDA Application";
        this.state.newApplicationTemplate = "blank";
        this.state.showCreateForm = true;
    }

    async openResourceManager(kind, recordId = null) {
        const config = {
            applications: { model: APPLICATION_MODEL, label: "Application settings" },
            actions: { model: "pda.wms.builder.action.definition", label: "ORM Actions" },
            scripts: { model: "pda.wms.builder.script.asset", label: "JS Libraries" },
            components: { model: "pda.wms.builder.component.descriptor", label: "Components" },
            plugins: { model: "pda.wms.builder.plugin.descriptor", label: "Plugins" },
        }[kind];
        if (!config) return;
        const snapshot = {
            screen: this.state.screen,
            pageKey: this.state.selectedPageKey,
            nodeId: this.state.selectedNodeId,
            tab: this.state.inspectorTab,
            event: this.state.selectedEvent,
            definition: this.state.definition ? cloneJson(this.state.definition) : null,
            revision: this.state.draftRevision,
        };
        const action = {
            type: "ir.actions.act_window",
            name: config.label,
            res_model: config.model,
            view_mode: recordId ? "form" : "list,form",
            views: recordId ? [[false, "form"]] : [[false, "list"], [false, "form"]],
            target: "new",
            ...(recordId ? { res_id: recordId } : {}),
        };
        try {
            await this.action.doAction(action, {
                onClose: async () => {
                    await this.loadCatalogs();
                    this.state.screen = snapshot.screen;
                    this.state.selectedPageKey = snapshot.pageKey;
                    this.state.selectedNodeId = snapshot.nodeId;
                    this.state.inspectorTab = snapshot.tab;
                    this.state.selectedEvent = snapshot.event;
                    if (snapshot.definition) this.state.definition = snapshot.definition;
                    this.state.draftRevision = snapshot.revision;
                },
            });
        } catch (error) {
            this.setStatus(`${config.label} could not be opened: ${safeError(error)}`, "danger");
        }
    }

    openApplicationRecord() {
        if (!this.state.app) return;
        return this.openResourceManager("applications", this.state.app.id);
    }

    async saveApplicationMeta() {
        if (!this.state.app) return;
        const values = {
            name: this.state.app.name,
            owner_partner_id: this.state.app.owner_partner_id?.[0] || false,
            company_id: this.state.app.company_id?.[0] || this.state.app.company_id || false,
        };
        try {
            await this.orm.call(APPLICATION_MODEL, "write", [[this.state.app.id], values]);
            await this.loadWorkspace();
            this.setStatus("Application settings saved.", "success");
        } catch (error) {
            this.setStatus(`Application settings were not saved: ${safeError(error)}`, "danger");
        }
    }

    updateApplicationMeta(ev) {
        const field = ev.target.dataset.appField;
        if (!field || !this.state.app) return;
        if (field === "name") this.state.app.name = ev.target.value;
        else if (field === "owner_partner_id" || field === "company_id") {
            const id = Number(ev.target.value) || false;
            this.state.app[field] = id ? [id, ev.target.selectedOptions[0]?.textContent || ""] : false;
        }
    }

    get appTitle() {
        return this.state.app?.name || "Untitled Application";
    }

    get appPublishedLabel() {
        return this.state.publishedVersion || "Not published";
    }

    markDirty() {
        if (this.state.definition) this.state.dirty = true;
        this.state.validation = null;
    }

    pushHistory() {
        if (!this.state.definition) return;
        this.state.history.push(cloneJson(this.state.definition));
        if (this.state.history.length > 40) this.state.history.shift();
        this.state.redo = [];
    }

    async saveDraft() {
        if (!this.state.app || !this.state.definition) return;
        this.state.busy = true;
        try {
            this.rebuildReferences();
            const result = await this.orm.call(APPLICATION_MODEL, "action_save_draft", [
                [this.state.app.id], this.state.definition, this.state.draftRevision,
            ]);
            this.state.draftRevision = result.revision;
            this.state.app.draft_revision = result.revision;
            this.state.dirty = false;
            await this.loadWorkspace();
            this.setStatus(`Draft saved · revision ${result.revision}.`, "success");
        } catch (error) {
            this.setStatus(`Draft was not saved: ${safeError(error)}`, "danger");
        } finally {
            this.state.busy = false;
        }
    }

    async validateDefinition() {
        if (!this.state.definition) return;
        this.state.busy = true;
        try {
            this.rebuildReferences();
            this.state.validation = await this.orm.call(
                "pda.wms.builder.definition.validator", "validate_for_editor",
                [false, this.state.definition, this.state.selectedPageKey || false],
            );
            const errors = this.state.validation.issues || [];
            const firstIssue = errors[0];
            this.setStatus(errors.length
                ? `${firstIssue.path}: ${firstIssue.message} (${errors.length} issue(s))`
                : "Application Definition is valid.",
                errors.length ? "warning" : "success");
        } catch (error) {
            this.setStatus(`Validation could not run: ${safeError(error)}`, "danger");
        } finally {
            this.state.busy = false;
        }
    }

    async publishApplication() {
        if (!this.state.app) return;
        await this.validateDefinition();
        if (this.state.validation?.issues?.length) return;
        if (this.state.dirty) {
            await this.saveDraft();
            // Revision 冲突或保存错误时保留草稿，不能继续发布旧版本。
            if (this.state.dirty) return;
        }
        this.state.busy = true;
        try {
            const result = await this.orm.call(APPLICATION_MODEL, "action_publish", [[this.state.app.id]]);
            this.state.publishedVersion = `v${result.version_number}`;
            await this.openApplication(this.state.app.id);
            await this.loadWorkspace();
            this.setStatus(`Published configuration v${result.version_number}.`, "success");
        } catch (error) {
            this.setStatus(`Application was not published: ${safeError(error)}`, "danger");
        } finally {
            this.state.busy = false;
        }
    }

    async rollbackApplication(versionId) {
        if (!this.state.app || !window.confirm("Restore this Application configuration version?")) return;
        try {
            const result = await this.orm.call(APPLICATION_MODEL, "action_rollback", [[this.state.app.id], Number(versionId)]);
            await this.openApplication(this.state.app.id);
            this.setStatus(`Application now points to version ${result.version_number}.`, "success");
        } catch (error) {
            this.setStatus(`Configuration was not restored: ${safeError(error)}`, "danger");
        }
    }

    async loadVersions() {
        if (!this.state.app) return [];
        return this.orm.searchRead("pda.wms.builder.application.version", [["application_id", "=", this.state.app.id]],
            ["id", "version_number", "published_at", "checksum", "author_id"],
            { order: "version_number desc", limit: 30 });
    }

    async openPreview() {
        if (!this.currentPage) return;
        const page = cloneJson(this.currentPage);
        this.previewAction = {
            params: {
                page_key: page.page.key,
                preview_page: page,
                application: { title: this.state.app.name, version: "Draft Preview" },
            },
        };
        this.previewProps = { action: this.previewAction, onExit: () => this.exitPreview() };
        this.state.previewPage = page;
        this.state.screen = "preview";
    }

    exitPreview() {
        this.state.screen = "page";
        this.state.previewPage = null;
        this.previewAction = null;
        this.previewProps = null;
    }

    async createPage() {
        if (!this.state.definition) return;
        const name = this.state.pageName.trim() || "New page";
        let key = keyFromTitle(name);
        const pageKeys = new Set(this.state.definition.pages.map((item) => item.page.key));
        let suffix = 2;
        while (pageKeys.has(key)) key = `${keyFromTitle(name)}_${suffix++}`;
        this.pushHistory();
        const page = makeTemplatePage(this.state.pageTemplate, name);
        page.page.key = key;
        page.page.template = this.state.pageTemplate;
        rebuildPageReferences(page);
        this.state.definition.pages.push(page);
        this.state.definition.menus.push({
            key: `menu_${key}`, title: titleMap(name), sequence: this.state.definition.menus.length * 10 + 10,
            parentKey: null, targetPageKey: key,
        });
        this.state.selectedPageKey = key;
        this.state.selectedMenuKey = `menu_${key}`;
        this.state.selectedNodeId = page.page.regions.header[0]?.id || null;
        this.state.showPageForm = false;
        this.state.pageName = "New page";
        this.state.dirty = true;
        this.state.screen = "page";
    }

    addMenuForPage(pageKey, parentKey = null) {
        if (!this.state.definition) return;
        const page = this.state.definition.pages.find((item) => item.page.key === pageKey);
        if (!page) return;
        this.pushHistory();
        const menuKey = `menu_${keyFromTitle(page.page.key)}_${Date.now().toString(36)}`;
        this.state.definition.menus.push({
            key: menuKey, title: cloneJson(page.page.title),
            sequence: this.state.definition.menus.filter((item) => item.parentKey === parentKey).length * 10 + 10,
            parentKey,
            targetPageKey: pageKey,
        });
        this.state.selectedMenuKey = menuKey;
        this.markDirty();
    }

    get selectedMenu() {
        return (this.state.definition?.menus || []).find((item) => item.key === this.state.selectedMenuKey) || null;
    }

    get menuParentChoices() {
        const menus = this.state.definition?.menus || [];
        const blocked = new Set();
        const addDescendants = (key) => {
            for (const child of menus.filter((item) => item.parentKey === key)) {
                if (!blocked.has(child.key)) {
                    blocked.add(child.key);
                    addDescendants(child.key);
                }
            }
        };
        if (this.selectedMenu) {
            blocked.add(this.selectedMenu.key);
            addDescendants(this.selectedMenu.key);
        }
        return menus.filter((item) => !blocked.has(item.key));
    }

    selectMenu(key) {
        this.state.selectedMenuKey = key;
    }

    updateMenu(ev) {
        const menu = this.selectedMenu;
        const field = ev.target.dataset.menuField;
        if (!menu || !field) return;
        this.pushHistory();
        if (field === "title") menu.title = titleMap(ev.target.value);
        else if (field === "targetPageKey") menu.targetPageKey = ev.target.value;
        else if (field === "parentKey") menu.parentKey = ev.target.value || null;
        this.markDirty();
    }

    async deletePage(pageKey) {
        const used = (this.state.definition.menus || []).filter((menu) => menu.targetPageKey === pageKey).length;
        if (!window.confirm(`Remove this page and its ${used} menu reference(s)?`)) return;
        this.pushHistory();
        this.state.definition.pages = this.state.definition.pages.filter((page) => page.page.key !== pageKey);
        this.state.definition.menus = this.state.definition.menus.filter((menu) => menu.targetPageKey !== pageKey);
        this.state.selectedPageKey = this.state.definition.pages[0]?.page?.key || null;
        this.state.selectedMenuKey = this.state.definition.menus[0]?.key || null;
        this.state.selectedNodeId = null;
        this.markDirty();
    }

    copyPage(pageKey) {
        const source = this.state.definition.pages.find((page) => page.page.key === pageKey);
        if (!source) return;
        this.pushHistory();
        const title = `${this.pageTitle(source)} Copy`;
        const page = cloneJson(source);
        page.page.key = `${keyFromTitle(title)}_${Date.now().toString(36)}`;
        page.page.title = titleMap(title);
        for (const node of this.walkNodes(page)) node.id = newNodeId();
        rebuildPageReferences(page);
        this.state.definition.pages.push(page);
        this.state.definition.menus.push({
            key: `menu_${page.page.key}`, title: titleMap(title), sequence: this.state.definition.menus.length * 10 + 10,
            parentKey: null, targetPageKey: page.page.key,
        });
        this.state.selectedPageKey = page.page.key;
        this.state.selectedNodeId = null;
        this.state.screen = "page";
        this.markDirty();
    }

    pageTitle(page) {
        const title = page?.page?.title;
        return typeof title === "string" ? title : title?.en_US || "Page";
    }

    menuTitle(menu) {
        const title = menu?.title;
        return typeof title === "string" ? title : title?.en_US || "Menu";
    }

    updateMenuTitle(ev) {
        const key = ev.target.dataset.menuKey;
        const menu = this.state.definition.menus.find((item) => item.key === key);
        if (!menu) return;
        menu.title = titleMap(ev.target.value);
        this.markDirty();
    }

    updatePageTitle(ev) {
        if (!this.currentPage) return;
        this.currentPage.page.title = titleMap(ev.target.value);
        const menu = this.menuForSelectedPage;
        if (menu) menu.title = titleMap(ev.target.value);
        for (const node of this.currentPage.page.regions.header || []) {
            if (node.type === "PageHeader" && !node.bindings?.title) node.props.title = ev.target.value;
        }
        this.markDirty();
    }

    selectPageSettings() {
        this.state.selectedNodeId = null;
        this.state.inspectorTab = "Properties";
    }

    movePage(pageKey, delta) {
        const pages = this.state.definition?.pages || [];
        const index = pages.findIndex((item) => item.page.key === pageKey);
        const target = index + delta;
        if (index < 0 || target < 0 || target >= pages.length) return;
        this.pushHistory();
        [pages[index], pages[target]] = [pages[target], pages[index]];
        this.markDirty();
    }

    deleteMenu(key) {
        const menu = this.state.definition?.menus?.find((item) => item.key === key);
        if (!menu || !window.confirm(`Remove menu “${this.menuTitle(menu)}”?`)) return;
        this.pushHistory();
        for (const child of this.state.definition.menus.filter((item) => item.parentKey === key)) {
            child.parentKey = null;
        }
        this.state.definition.menus = this.state.definition.menus.filter((item) => item.key !== key);
        this.state.selectedMenuKey = this.state.definition.menus[0]?.key || null;
        this.markDirty();
    }

    moveMenu(key, delta) {
        const menus = this.state.definition.menus;
        const selected = menus.find((item) => item.key === key);
        if (!selected) return;
        this.pushHistory();
        const siblings = menus.filter((item) => item.parentKey === selected.parentKey).sort((a, b) => a.sequence - b.sequence);
        const index = siblings.findIndex((item) => item.key === key);
        const target = siblings[index + delta];
        if (!target) return;
        const seq = selected.sequence;
        selected.sequence = target.sequence;
        target.sequence = seq;
        this.markDirty();
    }

    selectPage(pageKey) {
        this.state.selectedPageKey = pageKey;
        this.state.selectedNodeId = this.currentPage?.page?.regions?.header?.[0]?.id || null;
        this.state.selectedMenuKey = this.menuForSelectedPage?.key || null;
        this.state.screen = "page";
    }

    openPageDesigner(pageKey) {
        this.state.selectedPageKey = pageKey;
        this.state.selectedNodeId = this.state.definition.pages.find((item) => item.page.key === pageKey)?.page?.regions?.header?.[0]?.id || null;
        this.state.selectedMenuKey = (this.state.definition.menus || []).find((item) => item.targetPageKey === pageKey)?.key || null;
        this.state.screen = "page";
    }

    allNodes(page = this.currentPage) {
        const result = [];
        if (!page) return result;
        const pending = Object.values(page.page.regions || {}).flat();
        while (pending.length) {
            const node = pending.shift();
            if (!node) continue;
            result.push(node);
            if (Array.isArray(node.children)) pending.unshift(...node.children);
        }
        return result;
    }

    walkNodes(page) {
        const result = [];
        if (!page) return result;
        const pending = Object.values(page.page.regions || {}).flat();
        while (pending.length) {
            const node = pending.shift();
            if (!node) continue;
            result.push(node);
            pending.unshift(...(node.children || []));
        }
        return result;
    }

    findNode(nodeId) {
        if (!nodeId || !this.currentPage) return null;
        const search = (nodes, parent = null, region = null) => {
            for (let index = 0; index < nodes.length; index++) {
                const node = nodes[index];
                if (node.id === nodeId) return { node, list: nodes, index, parent, region };
                const child = search(node.children || [], node, region);
                if (child) return child;
            }
            return null;
        };
        for (const [region, nodes] of Object.entries(this.currentPage.page.regions)) {
            const match = search(nodes, null, region);
            if (match) return match;
        }
        return null;
    }

    selectNode(id) {
        this.state.selectedNodeId = id;
        this.state.inspectorTab = "Properties";
        const node = this.selectedNode;
        const events = this.selectedDescriptor?.descriptor?.events || [];
        this.state.selectedEvent = node && Object.keys(node.events || {})[0] || events[0]?.name || "click";
    }

    addComponent(type, region = null) {
        const descriptor = this.state.descriptors.find((item) => item.key === type);
        if (!descriptor || !this.currentPage) return;
        const selected = this.selectedNode && this.findNode(this.selectedNode.id);
        let childList = null;
        if (!region && selected?.node && selected.node.children && descriptor.key !== "ActionBar") {
            const allowed = selected.node.type === "ActionBar"
                ? ["ActionButton", "TextInput", "NumberInput"]
                : this.state.descriptors.find((item) => item.key === selected.node.type)?.descriptor?.childTypes;
            if (!allowed || allowed.includes(type)) {
                childList = selected.node.children;
            } else {
                this.setStatus(`${selected.node.type} does not accept ${type}.`, "warning");
                return;
            }
        }
        this.pushHistory();
        const node = makeComponentNode(descriptor);
        if (childList) childList.push(node);
        else this.currentPage.page.regions[region || "content"].push(node);
        this.state.selectedNodeId = node.id;
        this.state.inspectorTab = "Properties";
        this.state.dirty = true;
        this.rebuildReferences();
    }

    moveSelectedNode(delta) {
        const match = this.findNode(this.state.selectedNodeId);
        if (!match) return;
        const target = match.index + delta;
        if (target < 0 || target >= match.list.length) return;
        this.pushHistory();
        const [node] = match.list.splice(match.index, 1);
        match.list.splice(target, 0, node);
        this.markDirty();
    }

    duplicateSelectedNode() {
        const match = this.findNode(this.state.selectedNodeId);
        if (!match) return;
        this.pushHistory();
        const copy = cloneJson(match.node);
        const pending = [copy];
        while (pending.length) {
            const node = pending.pop();
            node.id = newNodeId();
            pending.push(...(node.children || []));
        }
        match.list.splice(match.index + 1, 0, copy);
        this.state.selectedNodeId = copy.id;
        this.markDirty();
    }

    deleteSelectedNode() {
        const match = this.findNode(this.state.selectedNodeId);
        if (!match || !window.confirm(`Remove ${match.node.type}?`)) return;
        this.pushHistory();
        match.list.splice(match.index, 1);
        this.state.selectedNodeId = this.allNodes()[0]?.id || null;
        this.markDirty();
        this.rebuildReferences();
    }

    onDragStart(ev) {
        const item = ev.target.closest("[data-component-type]");
        if (!item) return;
        this.state.draggedComponent = item.dataset.componentType;
        ev.dataTransfer?.setData("text/plain", item.dataset.componentType);
        if (ev.dataTransfer) ev.dataTransfer.effectAllowed = "copy";
    }

    onDragOver(ev) {
        if (ev.target.closest("[data-drop-region]")) {
            ev.preventDefault();
            if (ev.dataTransfer) ev.dataTransfer.dropEffect = "copy";
        }
    }

    onDrop(ev) {
        const target = ev.target.closest("[data-drop-region]");
        if (!target) return;
        ev.preventDefault();
        const type = ev.dataTransfer?.getData("text/plain") || this.state.draggedComponent;
        if (type) this.addComponent(type, target.dataset.dropRegion);
        this.state.draggedComponent = null;
    }

    updateProperty(ev) {
        const node = this.selectedNode;
        const name = ev.target.dataset.propName;
        if (!node || !name) return;
        const meta = this.selectedProperties.find((item) => item.name === name)?.definition || {};
        let value = ev.target.type === "checkbox" ? ev.target.checked : ev.target.value;
        if (meta.type === "array" || meta.type === "object") {
            try {
                value = JSON.parse(value);
            } catch {
                this.setStatus(`Invalid JSON for component property “${name}”.`, "warning");
                return;
            }
        }
        if (meta.type === "number" || meta.type === "integer") value = value === "" ? null : Number(value);
        this.pushHistory();
        if (node.bindings?.[name]) delete node.bindings[name];
        node.props[name] = value;
        this.markDirty();
    }

    updatePropertyBinding(ev) {
        const node = this.selectedNode;
        const name = ev.target.dataset.bindingProp;
        if (!node || !name) return;
        this.pushHistory();
        const path = ev.target.value;
        if (path) {
            node.bindings[name] = { $bind: path };
            delete node.props[name];
        } else {
            delete node.bindings[name];
            const meta = this.selectedProperties.find((item) => item.name === name)?.definition;
            if (meta?.default !== undefined) node.props[name] = meta.default;
        }
        this.markDirty();
    }

    setInspectorTab(ev) {
        const target = ev.target.closest("[data-tab]");
        if (target) this.state.inspectorTab = target.dataset.tab;
    }

    setLeftTab(ev) {
        const target = ev.target.closest("[data-tab]");
        if (target) this.state.leftTab = target.dataset.tab;
    }

    setEvent(ev) {
        this.state.selectedEvent = ev.target.value;
        if (this.selectedNode && !this.selectedNode.events[this.state.selectedEvent]) {
            this.pushHistory();
            this.selectedNode.events[this.state.selectedEvent] = { calls: [] };
            this.markDirty();
        }
    }

    addSelectedOrmAction() {
        const action = this.state.actions.find((item) => item.key === this.state.selectedActionKey);
        const node = this.selectedNode;
        if (!action || !node) return;
        this.pushHistory();
        node.events ||= {};
        node.events[this.state.selectedEvent] ||= { calls: [] };
        const args = actionArgumentDescriptors(action)
            .map((parameter) => parameter.default ?? (parameter.required === false ? null : ""));
        const kwargs = {};
        const fields = action.kwargs_schema?.properties || {};
        for (const [name, schema] of Object.entries(fields)) kwargs[name] = schema.default ?? "";
        node.events[this.state.selectedEvent].calls.push({
            type: "orm", key: action.key, version: action.version,
            record_ids: [], args, kwargs,
            assign: { "state.actionResult": "result" },
        });
        this.state.dirty = true;
        this.rebuildReferences();
    }

    addSelectedScript() {
        const script = this.state.scripts.find((item) => item.stable_key === this.state.selectedScriptKey);
        const node = this.selectedNode;
        if (!script || !node) return;
        this.pushHistory();
        node.events ||= {};
        node.events[this.state.selectedEvent] ||= { calls: [] };
        node.events[this.state.selectedEvent].calls.push({
            type: "script", key: script.stable_key, params: {}, assign: { "state.scriptResult": "result" },
        });
        this.state.dirty = true;
        this.rebuildReferences();
    }

    removeEventCall(index) {
        const calls = this.selectedEventDefinition?.calls;
        if (!calls) return;
        this.pushHistory();
        calls.splice(index, 1);
        this.markDirty();
        this.rebuildReferences();
    }

    actionForCall(call) {
        return this.state.actions.find((item) => item.key === call.key);
    }

    actionArgumentsForCall(call) {
        return actionArgumentDescriptors(this.actionForCall(call));
    }

    setActionArgument(ev) {
        const callIndex = Number(ev.target.dataset.callIndex);
        const argIndex = Number(ev.target.dataset.argIndex);
        const call = this.currentEventCalls[callIndex];
        const action = call && this.actionForCall(call);
        const parameter = actionArgumentDescriptors(action)[argIndex];
        if (!call || !parameter) return;
        this.pushHistory();
        call.args[argIndex] = this.encodeBinding(ev.target.value, parameter.type);
        this.markDirty();
    }

    setActionKwarg(ev) {
        const call = this.currentEventCalls[Number(ev.target.dataset.callIndex)];
        const name = ev.target.dataset.kwargName;
        const action = call && this.actionForCall(call);
        const schema = action?.kwargs_schema?.properties?.[name];
        if (!call || !schema) return;
        this.pushHistory();
        call.kwargs[name] = this.encodeBinding(ev.target.value, schema.type);
        this.markDirty();
    }

    encodeBinding(value, type) {
        if (typeof value === "string" && value.startsWith("event.")) return { $event: value.slice(6) };
        if (typeof value === "string" && value.startsWith("result.")) return { $result: value.slice(7) };
        if (typeof value === "string" && value.startsWith("state.")) return { $bind: value };
        if (type === "number" || type === "integer") return value === "" ? null : Number(value);
        if (type === "boolean") return value === "true";
        return value;
    }

    bindingValue(value) {
        if (value && typeof value === "object") {
            if (value.$event) return `event.${value.$event}`;
            if (value.$result) return `result.${value.$result}`;
            if (value.$bind) return value.$bind;
        }
        return String(value ?? "");
    }

    async openJsonEditor() {
        this.state.jsonDraft = JSON.stringify(this.state.definition, null, 2);
        this.state.jsonError = "";
        this.state.showJsonEditor = true;
    }

    async applyJsonEditor() {
        try {
            const candidate = JSON.parse(this.state.jsonDraft);
            const result = await this.orm.call(
                "pda.wms.builder.definition.validator", "validate_for_editor",
                [false, candidate, this.state.selectedPageKey || false],
            );
            this.state.validation = result;
            if (result.issues?.length) {
                this.state.jsonError = result.issues.map((issue) => `${issue.path}: ${issue.message}`).join("\n");
                return;
            }
            this.pushHistory();
            this.state.definition = candidate;
            this.state.showJsonEditor = false;
            this.state.dirty = true;
            this.setStatus("JSON applied to the shared Application Definition.", "success");
        } catch (error) {
            this.state.jsonError = safeError(error);
        }
    }

    async importDefinition(ev) {
        const file = ev.target.files?.[0];
        if (!file) return;
        try {
            const envelope = JSON.parse(await file.text());
            const candidate = envelope.definition || envelope;
            const result = await this.orm.call(
                "pda.wms.builder.definition.validator", "validate_for_editor",
                [false, candidate, false],
            );
            this.state.validation = result;
            if (result.issues?.length) {
                this.setStatus(`Import rejected: ${result.issues[0].path} · ${result.issues[0].message}`, "danger");
                return;
            }
            this.pushHistory();
            this.state.definition = candidate;
            this.state.dirty = true;
            this.setStatus("Definition imported into the current draft. Save to persist it.", "success");
        } catch (error) {
            this.setStatus(`Definition could not be imported: ${safeError(error)}`, "danger");
        } finally {
            ev.target.value = "";
        }
    }

    async exportDefinition() {
        if (!this.state.app) return;
        try {
            const envelope = await this.orm.call(APPLICATION_MODEL, "action_export_definition", [[this.state.app.id]]);
            const blob = new Blob([JSON.stringify(envelope, null, 2)], { type: "application/json" });
            const url = URL.createObjectURL(blob);
            const link = document.createElement("a");
            link.href = url;
            link.download = `${keyFromTitle(this.state.app.name)}.json`;
            link.click();
            URL.revokeObjectURL(url);
        } catch (error) {
            this.setStatus(`Definition could not be exported: ${safeError(error)}`, "danger");
        }
    }

    rebuildReferences() {
        for (const page of this.state.definition?.pages || []) rebuildPageReferences(page);
    }

    undo() {
        if (!this.state.history.length || !this.state.definition) return;
        this.state.redo.push(cloneJson(this.state.definition));
        this.state.definition = this.state.history.pop();
        this.state.dirty = true;
        this.state.validation = null;
    }

    redo() {
        if (!this.state.redo.length || !this.state.definition) return;
        this.state.history.push(cloneJson(this.state.definition));
        this.state.definition = this.state.redo.pop();
        this.state.dirty = true;
        this.state.validation = null;
    }

    onKeyDown(ev) {
        if (ev.key === "Escape") {
            if (this.state.showCreateForm) this.state.showCreateForm = false;
            if (this.state.showPageForm) this.state.showPageForm = false;
            if (this.state.showJsonEditor) this.state.showJsonEditor = false;
        }
        if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "s" && this.state.app) {
            ev.preventDefault();
            this.saveDraft();
        }
        if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === "z" && this.state.screen === "page") {
            ev.preventDefault();
            ev.shiftKey ? this.redo() : this.undo();
        }
    }

    onRootClick(ev) {
        const target = ev.target.closest("[data-action]");
        if (!target) return;
        const action = target.dataset.action;
        const id = target.dataset.id;
        if (action === "create-application") this.openCreateApplication();
        else if (action === "cancel-create") this.state.showCreateForm = false;
        else if (action === "confirm-create") this.createApplication();
        else if (action === "open-application") this.openApplication(id);
        else if (action === "copy-application") this.copyApplication(id);
        else if (action === "deactivate-application") this.deactivateApplication(id);
        else if (action === "workspace") { this.state.screen = "workspace"; this.loadWorkspace(); }
        else if (action === "resource-actions") this.openResourceManager("actions");
        else if (action === "resource-scripts") this.openResourceManager("scripts");
        else if (action === "resource-components") this.openResourceManager("components");
        else if (action === "resource-plugins") this.openResourceManager("plugins");
        else if (action === "save-application-meta") this.saveApplicationMeta();
        else if (action === "manage-app-access") this.openApplicationRecord();
        else if (action === "save-draft") this.saveDraft();
        else if (action === "validate") this.validateDefinition();
        else if (action === "publish") this.publishApplication();
        else if (action === "open-page") this.openPageDesigner(target.dataset.pageKey);
        else if (action === "select-page-settings") this.selectPageSettings();
        else if (action === "application-back") this.state.screen = "application";
        else if (action === "select-menu") this.selectMenu(id);
        else if (action === "add-page") this.state.showPageForm = true;
        else if (action === "cancel-page") this.state.showPageForm = false;
        else if (action === "create-page") this.createPage();
        else if (action === "add-menu") this.addMenuForPage(target.dataset.pageKey || this.state.selectedPageKey, null);
        else if (action === "add-submenu") this.addMenuForPage(target.dataset.pageKey || this.state.selectedPageKey, this.state.selectedMenuKey);
        else if (action === "copy-page") this.copyPage(target.dataset.pageKey || this.state.selectedPageKey);
        else if (action === "delete-page") this.deletePage(target.dataset.pageKey || this.state.selectedPageKey);
        else if (action === "move-page-up") this.movePage(target.dataset.pageKey, -1);
        else if (action === "move-page-down") this.movePage(target.dataset.pageKey, 1);
        else if (action === "left-tab") this.setLeftTab(ev);
        else if (action === "inspector-tab") this.setInspectorTab(ev);
        else if (action === "select-node") this.selectNode(id);
        else if (action === "add-component") this.addComponent(target.dataset.componentType, target.dataset.region || null);
        else if (action === "move-node-up") this.moveSelectedNode(-1);
        else if (action === "move-node-down") this.moveSelectedNode(1);
        else if (action === "duplicate-node") this.duplicateSelectedNode();
        else if (action === "delete-node") this.deleteSelectedNode();
        else if (action === "save-page") this.saveDraft();
        else if (action === "undo") this.undo();
        else if (action === "redo") this.redo();
        else if (action === "open-json") this.openJsonEditor();
        else if (action === "close-json") this.state.showJsonEditor = false;
        else if (action === "apply-json") this.applyJsonEditor();
        else if (action === "export-definition") this.exportDefinition();
        else if (action === "preview") this.openPreview();
        else if (action === "exit-preview") this.exitPreview();
        else if (action === "add-orm-action") this.addSelectedOrmAction();
        else if (action === "manage-orm-actions") this.openResourceManager("actions");
        else if (action === "manage-script-libraries") this.openResourceManager("scripts");
        else if (action === "add-script") this.addSelectedScript();
        else if (action === "remove-event-call") this.removeEventCall(Number(target.dataset.callIndex));
        else if (action === "move-menu-up") this.moveMenu(id, -1);
        else if (action === "move-menu-down") this.moveMenu(id, 1);
        else if (action === "delete-menu") this.deleteMenu(id);
        else if (action === "rollback-version") this.rollbackApplication(target.dataset.versionId);
        else if (action === "dismiss-status") this.state.status = "";
    }

    onRootInput(ev) {
        const target = ev.target;
        if (target.dataset.appField) this.updateApplicationMeta(ev);
        else if (target.dataset.menuKey) this.updateMenuTitle(ev);
        else if (target.dataset.pageTitle) this.updatePageTitle(ev);
        else if (target.dataset.propName) this.updateProperty(ev);
        else if (target.dataset.callIndex !== undefined && target.dataset.argIndex !== undefined) this.setActionArgument(ev);
        else if (target.dataset.callIndex !== undefined && target.dataset.kwargName) this.setActionKwarg(ev);
        else if (target.dataset.assignTarget !== undefined) this.setActionResultTarget(ev);
        else if (target.dataset.jsonDraft) this.state.jsonDraft = target.value;
        else if (target.dataset.menuField === "title") this.updateMenu(ev);
    }

    onRootChange(ev) {
        const target = ev.target;
        if (target.dataset.sort) this.setSortOrder(ev);
        else if (target.dataset.pageTemplate) this.state.pageTemplate = target.value;
        else if (target.dataset.newApplicationTemplate) this.state.newApplicationTemplate = target.value;
        else if (target.dataset.bindingProp) this.updatePropertyBinding(ev);
        else if (target.dataset.eventSelector) this.setEvent(ev);
        else if (target.dataset.actionSelector) this.state.selectedActionKey = target.value;
        else if (target.dataset.scriptSelector) this.state.selectedScriptKey = target.value;
        else if (target.dataset.appField) this.updateApplicationMeta(ev);
        else if (target.dataset.menuField && target.dataset.menuField !== "title") this.updateMenu(ev);
    }

    onRootDrop(ev) { this.onDrop(ev); }

    setActionResultTarget(ev) {
        const call = this.currentEventCalls[Number(ev.target.dataset.assignTarget)];
        if (!call) return;
        this.pushHistory();
        const target = ev.target.value.trim();
        call.assign = target ? { [target]: "result" } : {};
        this.markDirty();
    }

    menuItemsForPage(pageKey) {
        return (this.state.definition?.menus || []).filter((menu) => menu.targetPageKey === pageKey)
            .sort((a, b) => a.sequence - b.sequence);
    }

    displayDate(value) {
        if (!value) return "Not modified yet";
        const date = new Date(value.replace(" ", "T") + (value.endsWith("Z") ? "" : "Z"));
        return Number.isNaN(date.getTime()) ? value : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
    }

    appOwnerLabel(app) {
        return app.owner_partner_id?.[1] || app.company_id?.[1] || "No owner selected";
    }

    isPublished(app) {
        return Boolean(app.published_version_id?.[0]);
    }

    previewExit() {
        return () => this.exitPreview();
    }
}

registry.category("actions").add("pda_wms_builder.builder", PdaBuilderWorkspace);
