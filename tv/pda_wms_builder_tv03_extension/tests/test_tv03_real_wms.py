from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestTv03RealWorldDepotIntegration(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.integration = cls.env["pda.tv03.integration"].with_user(
            cls.env.ref("base.user_admin")
        )
        cls.order_a = cls.env["world.depot.inbound.order"].sudo().search(
            [("reference", "=", "TV03-REC-A-003")], limit=1
        )
        cls.order_b = cls.env["world.depot.inbound.order"].sudo().search(
            [("reference", "=", "TV03-REC-B-003")], limit=1
        )

    def _open(self, order):
        self.assertTrue(order, "Run the idempotent TV-03 fixture initializer first.")
        return self.integration.action_open_inbound(order.project.name, order.reference)

    def test_config_pages_and_actions_are_registered(self):
        pages = self.env["pda.tv02.page"].sudo().search(
            [("key", "in", ["tv03_inbound_separate", "tv03_inbound_composite"])]
        )
        self.assertEqual(set(pages.mapped("key")), {
            "tv03_inbound_separate", "tv03_inbound_composite"
        })
        self.assertTrue(all(page.published for page in pages))
        action_keys = set(self.env["pda.runtime.action"].sudo().search([
            ("key", "in", [
                "tv03.inbound.open", "tv03.inbound.scan", "tv03.inbound.save",
                "tv03.inbound.serial_batch", "tv03.inbound.pallet_bind",
                "tv03.inbound.validate",
            ])
        ]).mapped("key"))
        self.assertEqual(action_keys, {
            "tv03.inbound.open", "tv03.inbound.scan", "tv03.inbound.save",
            "tv03.inbound.serial_batch", "tv03.inbound.pallet_bind",
            "tv03.inbound.validate",
        })

    def test_quantity_fact_update_delete_and_actual_package_binding(self):
        snapshot = self._open(self.order_a)
        product = self.env["product.product"].sudo().search(
            [("default_code", "=", "TV-QTY01")], limit=1
        )
        scan = self.integration.action_process_inbound_scan(
            self.order_a.id, product.barcode
        )
        self.assertEqual(scan["kind"], "product")
        snapshot = self.integration.action_save_inbound_fact(
            self.order_a.id, product.id, quantity=1
        )
        fact = next(row for row in snapshot["fact_details"] if row["product"] == product.display_name)
        line = self.env["stock.move.line"].sudo().browse(fact["id"])
        self.assertEqual(line.picking_id.id, snapshot["picking_id"])
        self.assertEqual(line.quantity, 1)
        location = self.env["stock.location"].sudo().search([("barcode", "=", "PDAWINPUT")], limit=1)
        self.assertTrue(location)

        snapshot = self.integration.action_bind_inbound_product_to_package(
            self.order_a.id, product.id, "TV03-ACTUAL-PALLET-01", location.id
        )
        self.assertEqual(line.result_package_id.name, "TV03-ACTUAL-PALLET-01")
        self.assertEqual(line.location_dest_id.id, location.id)
        self.assertEqual(line.result_package_id.barcode, "TV03-ACTUAL-PALLET-01")
        self.assertEqual(snapshot["package_binding"]["fact_line_ids"], [line.id])

        snapshot = self.integration.action_update_inbound_fact(
            self.order_a.id, line.id, 2
        )
        self.assertEqual(line.quantity, 2)
        self.assertEqual(snapshot["totals"]["actual"], 2)
        snapshot = self.integration.action_delete_inbound_fact(self.order_a.id, line.id)
        self.assertEqual(line.quantity, 0)
        self.assertEqual(snapshot["totals"]["actual"], 0)
        with self.assertRaises(UserError):
            self.integration.action_validate_inbound(self.order_a.id)

    def test_composite_serial_batch_is_atomic_and_persists_real_move_lines(self):
        initial = self._open(self.order_b)
        product = self.env["product.product"].sudo().search(
            [("default_code", "=", "TV-SN01")], limit=1
        )
        serial_plan = next(row for row in initial["plan"] if row["product_id"] == product.id)
        self.assertEqual(set(serial_plan["serials"]), {"TV-SNA-09", "TV-SNA-10"})
        missing_serial_diffs = {
            row["serial"] for row in initial["differences"]
            if row.get("tracking_dimension") == "serial"
        }
        self.assertEqual(missing_serial_diffs, {"TV-SNA-09", "TV-SNA-10"})
        with self.assertRaises(UserError):
            self.integration.action_capture_serial_batch(
                self.order_b.id, product.barcode, ["TV-SNA-07"]
            )
        snapshot = self.integration.action_capture_serial_batch(
            self.order_b.id, product.barcode, ["TV-SNA-09", "TV-SNA-10"]
        )
        self.assertEqual(snapshot["totals"]["actual"], 2)
        serial_facts = [
            row for row in snapshot["fact_details"]
            if row["product"].startswith("[TV-SN01]")
        ]
        self.assertEqual({row["lot"] for row in serial_facts}, {"TV-SNA-09", "TV-SNA-10"})
        self.assertFalse([
            row for row in snapshot["differences"]
            if row.get("tracking_dimension") == "serial"
        ])
        self.assertTrue(all(row["quantity"] == 1 for row in serial_facts))

        with self.assertRaises(UserError):
            self.integration.action_capture_serial_batch(
                self.order_b.id, product.barcode, ["TV-SNA-09", "TV-SNA-11"]
            )
        after_reject = self.integration.action_get_inbound_snapshot(self.order_b.id)
        self.assertEqual(after_reject["totals"]["actual"], 2)
        self.assertEqual(
            {row["lot"] for row in after_reject["fact_details"] if row["lot"]},
            {"TV-SNA-09", "TV-SNA-10"},
        )

        before_duplicate = after_reject["totals"]["actual"]
        with self.assertRaises(UserError):
            self.integration.action_capture_serial_batch(
                self.order_b.id, product.barcode, ["TV-SNA-23", "TV-SNA-23"]
            )
        self.assertEqual(
            self.integration.action_get_inbound_snapshot(self.order_b.id)["totals"]["actual"],
            before_duplicate,
        )

    def test_scan_resolution_uses_installed_wms_scan_service(self):
        self._open(self.order_a)
        location = self.env["stock.location"].sudo().search(
            [("barcode", "=", "PDAWINPUT")], limit=1
        )
        self.assertTrue(location)
        result = self.integration.action_process_inbound_scan(
            self.order_a.id, location.barcode
        )
        self.assertEqual(result["kind"], "location")
        self.assertEqual(result["location_id"], location.id)
        self.assertEqual(result["scan_service"]["action"]["name"], "select_location")

    def test_completed_receipt_rebinding_updates_real_quant_packages(self):
        self._open(self.order_a)
        serial_product = self.env["product.product"].sudo().search(
            [("default_code", "=", "TV-SN01")], limit=1
        )
        lot_product = self.env["product.product"].sudo().search(
            [("default_code", "=", "TV-LOT01")], limit=1
        )
        quantity_product = self.env["product.product"].sudo().search(
            [("default_code", "=", "TV-QTY01")], limit=1
        )
        self.integration.action_capture_serial_batch(
            self.order_a.id, serial_product.barcode, ["TV-SNA-07", "TV-SNA-08"]
        )
        lot = self.env["stock.lot"].sudo().search(
            [("name", "=", "TV-LA-05"), ("product_id", "=", lot_product.id)], limit=1
        )
        self.integration.action_save_inbound_fact(
            self.order_a.id, lot_product.id, lot_id=lot.id, quantity=5
        )
        self.integration.action_save_inbound_fact(
            self.order_a.id, quantity_product.id, quantity=3
        )
        validated = self.integration.action_validate_inbound(self.order_a.id)
        picking = self.env["stock.picking"].sudo().browse(validated["picking_id"])
        self.assertEqual(picking.state, "done")

        self.integration.action_bind_inbound_product_to_package(
            self.order_a.id, serial_product.id, "TV03-POST-A-PALLET-01"
        )
        self.integration.action_bind_inbound_product_to_package(
            self.order_a.id, lot_product.id, "TV03-POST-A-PALLET-02"
        )
        self.integration.action_bind_inbound_product_to_package(
            self.order_a.id, quantity_product.id, "TV03-POST-A-PALLET-03"
        )
        package_one = self.env["stock.quant.package"].sudo().search(
            [("name", "=", "TV03-POST-A-PALLET-01")], limit=1
        )
        package_two = self.env["stock.quant.package"].sudo().search(
            [("name", "=", "TV03-POST-A-PALLET-02")], limit=1
        )
        package_three = self.env["stock.quant.package"].sudo().search(
            [("name", "=", "TV03-POST-A-PALLET-03")], limit=1
        )
        self.assertEqual(set(picking.move_line_ids.filtered(lambda line: line.product_id == serial_product).mapped("result_package_id").ids), {package_one.id})
        self.assertEqual(set(picking.move_line_ids.filtered(lambda line: line.product_id == lot_product).mapped("result_package_id").ids), {package_two.id})
        self.assertEqual(set(picking.move_line_ids.filtered(lambda line: line.product_id == quantity_product).mapped("result_package_id").ids), {package_three.id})
        quant_one = self.env["stock.quant"].sudo().search([("package_id", "=", package_one.id), ("quantity", ">", 0)])
        quant_two = self.env["stock.quant"].sudo().search([("package_id", "=", package_two.id), ("quantity", ">", 0)])
        quant_three = self.env["stock.quant"].sudo().search([("package_id", "=", package_three.id), ("quantity", ">", 0)])
        self.assertEqual(sum(quant_one.mapped("quantity")), 2)
        self.assertEqual(sum(quant_two.mapped("quantity")), 5)
        self.assertEqual(sum(quant_three.mapped("quantity")), 3)

