from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPdaTv02Operation(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.operator_group = cls.env.ref("pda_wms_builder_tv02.group_tv02_operator")
        cls.supervisor_group = cls.env.ref("pda_wms_builder_tv02.group_tv02_supervisor")
        cls.operator = cls.env["res.users"].search([("login", "=", "tv.operator.a")], limit=1)
        if not cls.operator:
            cls.operator = cls.env["res.users"].create({
                "name": "TV-02 automated operator",
                "login": "tv02-automated-operator",
                "company_id": cls.company.id,
                "company_ids": [(6, 0, [cls.company.id])],
                "groups_id": [(6, 0, [cls.env.ref("base.group_user").id, cls.operator_group.id])],
            })
        cls.location_pallet = cls.env["stock.location"].search([("barcode", "=", "TV-LOC-A01")], limit=1)
        cls.location_nonpallet = cls.env["stock.location"].search([("barcode", "=", "TV-LOC-B01")], limit=1)
        cls.package = cls.env["stock.quant.package"].search([("name", "=", "TV-P001")], limit=1)
        cls.serial_product = cls.env["product.product"].search([("default_code", "=", "TV-SN01")], limit=1)
        cls.lot_product = cls.env["product.product"].search([("default_code", "=", "TV-LOT01")], limit=1)
        cls.quantity_product = cls.env["product.product"].search([("default_code", "=", "TV-QTY01")], limit=1)
        cls.serial_a = cls.env["stock.lot"].search([("name", "=", "TV-SNA-01"), ("product_id", "=", cls.serial_product.id)], limit=1)
        cls.serial_b = cls.env["stock.lot"].search([("name", "=", "TV-SNA-02"), ("product_id", "=", cls.serial_product.id)], limit=1)
        cls.serial_c = cls.env["stock.lot"].search([("name", "=", "TV-SNA-03"), ("product_id", "=", cls.serial_product.id)], limit=1)
        cls.lot_a = cls.env["stock.lot"].search([("name", "=", "TV-LA-01"), ("product_id", "=", cls.lot_product.id)], limit=1)

    def setUp(self):
        super().setUp()
        self.operation = self.env["pda.tv02.operation"].create({
            "name": "TV-02 automated test",
            "code": "TV-TEST-%s" % self.id(),
            "company_id": self.company.id,
        })
        self.operation.sudo().write({"plan_line_ids": [(0, 0, {
            "location_id": self.location_pallet.id,
            "package_id": self.package.id,
            "product_id": self.serial_product.id,
            "lot_id": self.serial_a.id,
            "quantity": 1,
        }), (0, 0, {
            "location_id": self.location_pallet.id,
            "package_id": self.package.id,
            "product_id": self.serial_product.id,
            "lot_id": self.serial_b.id,
            "quantity": 1,
        }), (0, 0, {
            "location_id": self.location_pallet.id,
            "package_id": self.package.id,
            "product_id": self.lot_product.id,
            "lot_id": self.lot_a.id,
            "quantity": 4,
        }), (0, 0, {
            "location_id": self.location_pallet.id,
            "package_id": self.package.id,
            "product_id": self.quantity_product.id,
            "quantity": 6,
        })]})
        self.operation_code = self.operation.code
        self.api = self.env["pda.tv02.operation"].with_user(self.operator)
        entered = self.api.action_enter(self.operation_code)
        self.operation_id = entered["operation"]["id"]
        self.token = entered["lock"]["session_token"]

    def capture(self, product, lot, quantity, key):
        return self.api.action_capture_fact(
            self.operation_id, self.location_pallet.id, self.package.id,
            product.id, lot.id if lot else False, quantity, self.token, key,
        )

    def test_tracking_facts_accumulate_and_update_delete(self):
        self.capture(self.lot_product, self.lot_a, 2, "lot-1")
        result = self.capture(self.lot_product, self.lot_a, 2, "lot-2")
        fact = next(row for row in result["facts"] if row["lot_id"] == self.lot_a.id)
        self.assertEqual(fact["quantity"], 4)

        self.capture(self.quantity_product, False, 3, "qty-1")
        result = self.capture(self.quantity_product, False, 3, "qty-2")
        quantity_fact = next(row for row in result["facts"] if row["product_id"] == self.quantity_product.id)
        self.assertEqual(quantity_fact["quantity"], 6)

        updated = self.api.action_update_fact(self.operation_id, quantity_fact["id"], 5, self.token, "qty-update")
        self.assertEqual(next(row for row in updated["facts"] if row["id"] == quantity_fact["id"])["quantity"], 5)
        deleted = self.api.action_delete_fact(self.operation_id, quantity_fact["id"], self.token, "qty-delete")
        self.assertFalse(any(row["id"] == quantity_fact["id"] for row in deleted["facts"]))

    def test_serial_duplicate_and_invalid_quantities_are_rejected(self):
        self.capture(self.serial_product, self.serial_a, 1, "serial-1")
        with self.assertRaises(UserError):
            self.capture(self.serial_product, self.serial_a, 1, "serial-duplicate")
        with self.assertRaises(ValidationError):
            self.capture(self.serial_product, self.serial_c, 2, "serial-quantity")
        with self.assertRaises(ValidationError):
            self.capture(self.quantity_product, False, 0, "zero-quantity")

    def test_serial_batch_is_atomic_on_any_duplicate(self):
        self.api.action_capture_batch_serials(
            self.operation_id, self.location_pallet.id, self.package.id,
            self.serial_product.id, [self.serial_a.name], self.token, "batch-first",
        )
        before = self.operation.fact_line_ids.sudo().search_count([])
        with self.assertRaises(UserError):
            self.api.action_capture_batch_serials(
                self.operation_id, self.location_pallet.id, self.package.id,
                self.serial_product.id, [self.serial_b.name, self.serial_a.name], self.token, "batch-duplicate",
            )
        self.assertEqual(self.operation.fact_line_ids.sudo().search_count([]), before)
        with self.assertRaises(ValidationError):
            self.api.action_capture_batch_serials(
                self.operation_id, self.location_pallet.id, self.package.id,
                self.serial_product.id, [self.serial_b.name, self.serial_b.name], self.token, "batch-internal-duplicate",
            )

    def test_lock_resume_and_force_unlock_permissions(self):
        other = self.env["res.users"].create({
            "name": "TV-02 second operator",
            "login": "tv02-test-%s" % self.id(),
            "company_id": self.company.id,
            "company_ids": [(6, 0, [self.company.id])],
            "groups_id": [(6, 0, [self.env.ref("base.group_user").id, self.operator_group.id])],
        })
        with self.assertRaises(UserError):
            self.env["pda.tv02.operation"].with_user(other).action_enter(self.operation_code)
        exited = self.api.action_exit(self.operation_id, self.token)
        self.assertFalse(exited["lock"]["active"])
        resumed = self.env["pda.tv02.operation"].with_user(other).action_enter(self.operation_code)
        self.assertTrue(resumed["lock"]["session_token"])

        with self.assertRaises(AccessError):
            self.api.action_force_unlock(self.operation_id, "should fail")
        supervisor = self.env["res.users"].create({
            "name": "TV-02 test supervisor",
            "login": "tv02-supervisor-%s" % self.id(),
            "company_id": self.company.id,
            "company_ids": [(6, 0, [self.company.id])],
            "groups_id": [(6, 0, [self.env.ref("base.group_user").id, self.supervisor_group.id])],
        })
        unlocked = self.env["pda.tv02.operation"].with_user(supervisor).action_force_unlock(self.operation_id, "test")
        self.assertFalse(unlocked["lock"]["active"])

    def test_idempotency_and_plan_fact_validation(self):
        first = self.capture(self.lot_product, self.lot_a, 2, "same-key")
        repeated = self.capture(self.lot_product, self.lot_a, 2, "same-key")
        self.assertEqual(len(first["facts"]), len(repeated["facts"]))
        with self.assertRaises(ValidationError):
            self.capture(self.lot_product, self.lot_a, 3, "same-key")
        self.assertTrue(repeated["totals"]["difference_count"] > 0)
        with self.assertRaises(UserError):
            self.api.action_validate(self.operation_id, self.token)

    def test_barcode_resolution_and_gs1_mapping(self):
        resolved = self.api.action_resolve_barcode(
            self.operation_id, "TV-BC-SN01", False, self.token,
        )
        self.assertEqual(resolved["candidates"][0]["type"], "product")
        gs1 = self.api.action_resolve_gs1(
            self.operation_id, "09506000134352", "TV-LA-01",
            self.location_pallet.id, self.package.id, self.token,
        )
        self.assertEqual(gs1["product"]["id"], self.lot_product.id)
        self.assertEqual(gs1["lot"]["id"], self.lot_a.id)

    def test_facts_do_not_change_stock_quants(self):
        product_ids = [self.serial_product.id, self.lot_product.id, self.quantity_product.id]
        before = self.env["stock.quant"].sudo().search_count([("product_id", "in", product_ids)])
        self.capture(self.quantity_product, False, 1, "no-stock-write")
        after = self.env["stock.quant"].sudo().search_count([("product_id", "in", product_ids)])
        self.assertEqual(before, after)

    def test_validate_complete_operation_and_cancel_another(self):
        self.capture(self.serial_product, self.serial_a, 1, "complete-sn-a")
        self.capture(self.serial_product, self.serial_b, 1, "complete-sn-b")
        self.capture(self.lot_product, self.lot_a, 4, "complete-lot")
        self.capture(self.quantity_product, False, 6, "complete-qty")
        validated = self.api.action_validate(self.operation_id, self.token)
        self.assertEqual(validated["operation"]["state"], "done")
        self.assertEqual(validated["totals"]["difference_count"], 0)
        self.assertFalse(validated["lock"]["active"])

        another = self.env["pda.tv02.operation"].create({
            "name": "TV-02 cancelled test",
            "code": "TV-CANCEL-%s" % self.id(),
            "company_id": self.company.id,
        })
        entered = self.api.action_enter(another.code)
        cancelled = self.api.action_cancel(entered["operation"]["id"], entered["lock"]["session_token"])
        self.assertEqual(cancelled["operation"]["state"], "cancelled")
        self.assertFalse(cancelled["lock"]["active"])
