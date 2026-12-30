/** @odoo-module **/

import { registry } from "@web/core/registry";

const parsers = registry.category("pda_runtime_parsers");
if (!parsers.contains("tv03_product_sns")) {
    parsers.add("tv03_product_sns", {
        metadata: {
            label: "Customer B product plus serial label",
            parameters: {
                delimiter: { type: "string", default: "|" },
                serial_separator: { type: "string", default: "," },
            },
        },
        parse(value) {
            if (typeof value !== "string") return null;
            const split = value.trim().split("|");
            if (split.length !== 2) return null;
            const product = split[0].trim();
            const serials = split[1].split(",").map((serial) => serial.trim());
            if (!product || !serials.length || serials.length > 100 || serials.some((serial) => !serial)) return null;
            return { format: "tv03_product_sns", value: { product, serials } };
        },
    });
}

