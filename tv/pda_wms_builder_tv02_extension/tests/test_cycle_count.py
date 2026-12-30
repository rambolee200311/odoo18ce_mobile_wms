from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestPdaTv02CycleCount(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.operator_group = cls.env.ref("pda_wms_builder_tv02.group_tv02_operator")
        cls.supervisor_group = cls.env.ref("pda_wms_builder_tv02.group_tv02_supervisor")
        cls.source = cls.env["pda.tv02.operation"].search([("code", "=", "TV-OP-P01")], limit=1)
        cls.location = cls.env["stock.location"].search([("barcode", "=", "TV-LOC-A01")], limit=1)
        cls.package = cls.env["stock.quant.package"].search([("name", "=", "TV-P001")], limit=1)
        cls.lot_product = cls.env["product.product"].search([("default_code", "=", "TV-LOT01")], limit=1)
        cls.quantity_product = cls.env["product.product"].search([("default_code", "=", "TV-QTY01")], limit=1)
        cls.serial_product = cls.env["product.product"].search([("default_code", "=", "TV-SN01")], limit=1)
        cls.lot = cls.env["stock.lot"].search([("name", "=", "TV-LA-01"), ("product_id", "=", cls.lot_product.id)], limit=1)
        cls.serial = cls.env["stock.lot"].search([("name", "=", "TV-SNA-01"), ("product_id", "=", cls.serial_product.id)], limit=1)
        cls.operator = cls.env["res.users"].search([("login", "=", "tv.operator.a")], limit=1)

    def setUp(self):
        super().setUp()
        self.ticket = self.env["pda.tv02.count.ticket"].create({
            "name": "Automated count ticket", "code": "TV-CC-TEST-%s" % self.id(),
            "company_id": self.company.id, "source_operation_id": self.source.id,
        })
        self.env["pda.tv02.count.plan.line"].sudo().create([
            {"ticket_id": self.ticket.id, "location_id": self.location.id, "package_id": self.package.id,
             "product_id": self.lot_product.id, "lot_id": self.lot.id, "quantity": 15},
            {"ticket_id": self.ticket.id, "location_id": self.location.id, "package_id": self.package.id,
             "product_id": self.quantity_product.id, "quantity": 10},
            {"ticket_id": self.ticket.id, "location_id": self.location.id, "package_id": self.package.id,
             "product_id": self.serial_product.id, "lot_id": self.serial.id, "quantity": 1},
        ])
        self.api = self.env["pda.tv02.count.ticket"].with_user(self.operator)
        entered = self.api.action_enter(self.ticket.code)
        self.ticket_id = entered["ticket"]["id"]
        self.token = entered["lock"]["session_token"]

    def capture(self, product, lot, quantity, key):
        return self.api.action_capture(self.ticket_id, self.location.id, self.package.id,
                                       product.id, lot.id if lot else False, quantity, self.token, key)

    def test_count_lot_accumulates_and_quantity_can_be_deleted(self):
        self.capture(self.lot_product, self.lot, 5, "count-lot-a")
        result = self.capture(self.lot_product, self.lot, 10, "count-lot-b")
        self.assertEqual(result["totals"]["actual"], 15)
        self.capture(self.quantity_product, False, 4, "count-qty")
        quantity_line = next(line for line in self.api.action_snapshot(self.ticket_id, self.token)["facts"]
                             if line["product_id"] == self.quantity_product.id)
        edited = self.api.action_update_fact(self.ticket_id, quantity_line["id"], 3, self.token, "count-edit")
        self.assertEqual(next(row for row in edited["facts"] if row["id"] == quantity_line["id"])["quantity"], 3)
        deleted = self.api.action_delete_fact(self.ticket_id, quantity_line["id"], self.token, "count-delete")
        self.assertFalse(any(row["id"] == quantity_line["id"] for row in deleted["facts"]))

    def test_count_serial_dedup_and_count_can_confirm_variance(self):
        self.capture(self.serial_product, self.serial, 1, "count-sn")
        with self.assertRaises(UserError):
            self.capture(self.serial_product, self.serial, 1, "count-sn-repeat")
        result = self.api.action_validate(self.ticket_id, self.token)
        self.assertEqual(result["ticket"]["state"], "done")
        self.assertGreater(result["totals"]["difference_count"], 0)
        lock = self.api._get_lock(self.ticket)
        self.assertFalse(lock.active)
        self.assertFalse(lock.user_id)
        self.assertFalse(lock.token)

    def test_lock_competition_force_unlock_and_stale_session(self):
        operator_b = self.env["res.users"].search([("login", "=", "tv.operator.b")], limit=1)
        supervisor = self.env["res.users"].search([("login", "=", "tv.supervisor")], limit=1)
        api_b = self.env["pda.tv02.count.ticket"].with_user(operator_b)
        with self.assertRaises(UserError):
            api_b.action_enter(self.ticket.code)
        self.api.action_exit(self.ticket_id, self.token)
        released = self.api._get_lock(self.ticket)
        self.assertFalse(released.active)
        self.assertFalse(released.user_id)
        self.assertFalse(released.token)
        entered_b = api_b.action_enter(self.ticket.code)
        token_b = entered_b["lock"]["session_token"]
        self.env["pda.tv02.count.ticket"].with_user(supervisor).action_force_unlock(self.ticket_id, "browser test")
        released = self.api._get_lock(self.ticket)
        self.assertFalse(released.active)
        self.assertFalse(released.user_id)
        self.assertFalse(released.token)
        with self.assertRaises(AccessError):
            api_b.action_capture(self.ticket_id, self.location.id, self.package.id,
                                 self.lot_product.id, self.lot.id, 2, token_b, "stale-write")
        entered_a = self.api.action_enter(self.ticket.code)
        self.assertEqual(entered_a["facts"], [])
        self.assertEqual(entered_a["lock"]["user_id"], self.operator.id)
        self.assertNotEqual(entered_a["lock"]["session_token"], token_b)

    def test_fact_writes_never_touch_quant_and_cancel_is_whole_ticket(self):
        product_ids = [self.lot_product.id, self.quantity_product.id, self.serial_product.id]
        before = self.env["stock.quant"].sudo().search_count([("product_id", "in", product_ids)])
        self.capture(self.lot_product, self.lot, 1, "count-no-quant")
        cancelled = self.api.action_cancel(self.ticket_id, self.token)
        after = self.env["stock.quant"].sudo().search_count([("product_id", "in", product_ids)])
        self.assertEqual(cancelled["ticket"]["state"], "cancelled")
        self.assertEqual(before, after)
        lock = self.api._get_lock(self.ticket)
        self.assertFalse(lock.active)
        self.assertFalse(lock.user_id)
        self.assertFalse(lock.token)

    def test_only_supervisor_can_force_unlock(self):
        with self.assertRaises(AccessError):
            self.api.action_force_unlock(self.ticket_id, "operator attempt")

