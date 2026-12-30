/** @odoo-module **/

import { registry } from "@web/core/registry";

const componentRegistry = registry.category("pda_runtime_components");

/** Register trusted component code; metadata itself comes from addon data. */
export function registerRuntimeComponent(registryKey, ComponentClass) {
    if (typeof registryKey !== "string" || !registryKey || typeof ComponentClass !== "function") {
        throw new TypeError("A component registry key and OWL component class are required.");
    }
    if (componentRegistry.contains(registryKey)) {
        throw new Error(`Runtime component '${registryKey}' is already registered.`);
    }
    componentRegistry.add(registryKey, ComponentClass);
}

/** Resolve JSON types only through a descriptor loaded from the trusted server catalog. */
export function resolveRuntimeComponent(node, descriptorIndex) {
    const descriptor = descriptorIndex.get(`${node.type}@${node.componentVersion}`);
    if (!descriptor) {
        throw new Error(`Component '${node.type}' version '${node.componentVersion}' is not available.`);
    }
    const component = componentRegistry.get(descriptor.registry_key, null);
    if (!component) {
        throw new Error(`Component implementation '${descriptor.registry_key}' is not loaded.`);
    }
    return component;
}

export function runtimeComponentRegistry() {
    return componentRegistry;
}
