/** @odoo-module **/

import { registry } from "@web/core/registry";

const categories = {
    validator: "pda_runtime_validators",
    condition: "pda_runtime_conditions",
    local_action: "pda_runtime_local_actions",
    parser: "pda_runtime_parsers",
    merge_strategy: "pda_runtime_merge_strategies",
    compare_strategy: "pda_runtime_compare_strategies",
    orm_action: "pda_runtime_orm_action_descriptors",
};

export function registerRuntimePlugin(kind, key, implementation, registryKey = key) {
    const categoryName = categories[kind];
    if (!categoryName || typeof key !== "string" || !key || !implementation) {
        throw new TypeError("A supported plugin kind, key and implementation are required.");
    }
    const category = registry.category(categoryName);
    if (typeof registryKey !== "string" || !registryKey) throw new TypeError("A plugin implementation key is required.");
    if (category.contains(registryKey)) throw new Error(`Runtime plugin implementation '${registryKey}' is already registered.`);
    category.add(registryKey, implementation);
}

/** Resolve code only when the active server catalog authorizes this exact version. */
export function resolveRuntimePlugin(kind, key, version, descriptorIndex) {
    const descriptor = descriptorIndex?.get(`${kind}:${key}@${version}`);
    if (!descriptor) throw new Error(`Runtime plugin '${kind}:${key}@${version}' is not available.`);
    const categoryName = categories[kind];
    if (!categoryName || descriptor.descriptor?.registry !== categoryName) {
        throw new Error(`Runtime plugin '${kind}:${key}' has an incompatible registry contract.`);
    }
    const implementation = registry.category(categoryName).get(descriptor.registry_key, null);
    if (!implementation) throw new Error(`Runtime plugin implementation '${descriptor.registry_key}' is not loaded.`);
    const implementationApi = implementation.apiVersion;
    if (implementationApi !== descriptor.descriptor.apiVersion) {
        throw new Error(`Runtime plugin '${kind}:${key}' API version is incompatible.`);
    }
    return { descriptor, implementation };
}

/** Build the editor-facing projection from the same trusted runtime metadata. */
export function projectExtensionMetadata(descriptor) {
    if (!descriptor || !descriptor.key || !descriptor.version || !descriptor.descriptor) {
        throw new TypeError("A trusted extension descriptor is required.");
    }
    const metadata = descriptor.descriptor;
    return {
        kind: descriptor.kind || "component",
        key: descriptor.key,
        version: descriptor.version,
        label: metadata.label || descriptor.key,
        group: metadata.group || "General",
        inputs: metadata.inputs || [],
        outputs: metadata.outputs || [],
        events: metadata.events || [],
        properties: Object.entries(metadata.props?.properties || metadata.parameters || {}).map(([name, schema]) => ({
            name,
            type: schema.type || "string",
            required: (metadata.props?.required || []).includes(name) || schema.required === true,
            default: Object.hasOwn(metadata.defaults || {}, name) ? metadata.defaults[name] : schema.default,
            options: schema.enum || schema.options || [],
            binding: schema.binding !== false,
            editor: schema.editor || null,
        })),
        customEditor: metadata.customEditor || null,
    };
}

export function runtimePluginRegistry(kind) {
    const categoryName = categories[kind];
    if (!categoryName) throw new TypeError(`Unsupported plugin kind '${kind}'.`);
    return registry.category(categoryName);
}
