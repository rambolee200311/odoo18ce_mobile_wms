/** @odoo-module **/

import { registry } from "@web/core/registry";
import { describe, expect, test } from "@odoo/hoot";
import "../src/js/tv03_plugins";

describe("TV-03 customer label parser", () => {
    test("parses one product and multiple serials from the configured composite label", () => {
        const parser = registry.category("pda_runtime_parsers").get("tv03_product_sns");
        expect(parser.parse("TV-BC-SN01|TV-SNA-21,TV-SNA-22")).toEqual({
            format: "tv03_product_sns",
            value: { product: "TV-BC-SN01", serials: ["TV-SNA-21", "TV-SNA-22"] },
        });
    });

    test("does not parse malformed, empty or oversized label values", () => {
        const parser = registry.category("pda_runtime_parsers").get("tv03_product_sns");
        expect(parser.parse("TV-BC-SN01")).toBe(null);
        expect(parser.parse("TV-BC-SN01|SN1,,SN2")).toBe(null);
        expect(parser.parse("TV-BC-SN01|" + Array.from({ length: 101 }, (_, i) => `SN${i}`).join(","))).toBe(null);
    });
});

