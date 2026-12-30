import { expect, test } from "@odoo/hoot";
import { runDatabaseScript } from "../src/js/custom_script_sandbox";

test("database scripts receive isolated JSON args and can be reused by different pages", async () => {
    const plugin = { key: "test-transform", timeout_ms: 1000, code: "return { total: value + params.offset, event: context.event };" };
    const first = await runDatabaseScript(plugin, 4, { offset: 3 }, { operation: { code: "A" }, runtime: { variables: { event: { type: "count" } } } });
    const second = await runDatabaseScript(plugin, 8, { offset: 5 }, { operation: { code: "B" }, runtime: { variables: { event: { type: "lookup" } } } });
    expect(first).toEqual({ total: 7, event: "count" });
    expect(second).toEqual({ total: 13, event: "lookup" });
});

test("script exceptions are surfaced and do not poison later calls", async () => {
    await expect(runDatabaseScript({ key: "throws", timeout_ms: 1000, code: "throw new Error('test exception');" }, null)).rejects.toThrow("test exception");
    const recovered = await runDatabaseScript({ key: "recovered", timeout_ms: 1000, code: "return value + 1;" }, 5);
    expect(recovered).toBe(6);
});

test("an infinite loop times out without blocking the host document", async () => {
    await expect(runDatabaseScript({ key: "loop", timeout_ms: 75, code: "while (true) {}" }, null)).rejects.toThrow("timed out");
    expect(document.body).toBeInstanceOf(HTMLElement);
});

test("plugin worker cannot access host DOM, ORM context, or send a network request", async () => {
    const code = `
        let networkBlocked = false;
        try { await fetch('http://127.0.0.1:8071/web/login'); }
        catch (error) { networkBlocked = true; }
        return {
          document: typeof document,
          parent: typeof parent,
          odoo: typeof odoo,
          runtime: typeof context.runtime,
          operation: context.operation?.code,
          networkBlocked
        };
    `;
    const result = await runDatabaseScript({ key: "probe", timeout_ms: 1000, code }, 1,
        {}, { operation: { code: "SAFE-CONTEXT-ONLY" }, runtime: { resolvePath: () => ({ code: "MUST-NOT-CROSS" }), variables: { event: { type: "private" } } } });
    expect(result).toEqual({ document: "undefined", parent: "undefined", odoo: "undefined", runtime: "undefined", operation: "SAFE-CONTEXT-ONLY", networkBlocked: true });
});
