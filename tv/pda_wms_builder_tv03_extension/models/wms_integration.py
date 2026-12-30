from math import isfinite

from odoo import _, api, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools.float_utils import float_compare, float_is_zero


class Tv03WmsIntegration(models.AbstractModel):
    _name = "pda.tv03.integration"
    _description = "TV-03 thin adapter over installed WorldDepot and stock methods"

    @api.model
    def _check_operator(self):
        user = self.env.user
        if not (
            user.has_group("pda_wms_builder_tv02.group_tv02_operator")
            or user.has_group("base.group_system")
        ):
            raise AccessError(_("You are not allowed to run the TV-03 inbound flow."))

    def _get_order(self, order_id, write=False):
        self._check_operator()
        order = self.env["world.depot.inbound.order"].browse(int(order_id)).exists()
        if not order:
            raise UserError(_("The inbound order does not exist."))
        order.check_access("write" if write else "read")
        project = order.project
        if not self.env.user.has_group("base.group_system") and self.env.user not in project.allowed_user_ids:
            raise AccessError(_("You are not assigned to this inbound project's PDA work."))
        return order

    @api.model
    def _get_project_order(self, project_name, reference, write=False):
        if not isinstance(project_name, str) or not isinstance(reference, str):
            raise ValidationError(_("Project and inbound reference are required."))
        projects = self.env["project.project"].search([("name", "=", project_name)], limit=2)
        if len(projects) != 1:
            raise UserError(_("The configured TV-03 project was not found uniquely."))
        order_model = self.env["world.depot.inbound.order"]
        orders = order_model.search(
            [("project", "=", projects.id), ("reference", "=", reference)], limit=2
        )
        if len(orders) != 1:
            raise UserError(_("The configured inbound order was not found uniquely."))
        return self._get_order(orders.id, write=write)

    def _get_picking(self, order, require_open=False):
        picking = order.stock_picking_id
        if not picking:
            picking = self.env["stock.picking"].search(
                [("inbound_order_id", "=", order.id), ("state", "!=", "cancel")], order="id", limit=1
            )
        if not picking:
            raise UserError(_("The WorldDepot inbound order has no stock receipt yet."))
        picking.check_access("read")
        if require_open and picking.state in ("done", "cancel"):
            raise UserError(_("This receipt is already closed."))
        return picking

    @api.model
    def action_open_inbound(self, project_name, reference):
        """Call installed WorldDepot methods and open the real picking's current fact."""
        order = self._get_project_order(project_name, reference, write=True)
        order_model = self.env["world.depot.inbound.order"]
        order_model.check_access_rights("write")
        created_picking = False
        if order.state == "new":
            order.action_confirm()
        if order.state != "confirm":
            raise UserError(_("Only a confirmed WorldDepot inbound order can be received."))
        if not order.stock_picking_id:
            order.action_create_stock_picking()
            picking = self._get_picking(order)
            picking.check_access_rights("write")
            picking.action_confirm()
            # WorldDepot's generator writes planned quantities and expected LOTs
            # to stock.move.line. Preserve its LOT associations and clear only
            # quantities so scans become the actual receipt facts. Odoo rejects
            # clearing LOTs across a mixed-product move-line recordset.
            picking.move_line_ids.write({"quantity": 0.0})
            created_picking = True
        else:
            picking = self._get_picking(order)
        result = self._snapshot(order, picking)
        result["created_picking"] = created_picking
        return result

    @api.model
    def action_get_inbound_snapshot(self, order_id):
        order = self._get_order(order_id)
        return self._snapshot(order, self._get_picking(order))

    @staticmethod
    def _product_values(product):
        return {
            "id": product.id,
            "name": product.display_name,
            "barcode": product.barcode or "",
            "default_code": product.default_code or "",
            "tracking": product.tracking,
        }

    def _planned_quantities(self, order):
        planned = {}
        for pallet in order.inbound_order_product_ids:
            for line in pallet.inbound_order_product_pallet_ids:
                product = line.product_id
                if not product:
                    continue
                planned[product.id] = planned.get(product.id, 0.0) + line.quantity * pallet.pallets
        return planned

    def _planned_serials(self, order, product):
        """Return serials explicitly recorded on the WorldDepot plan, if any."""
        return sorted({
            serial.serial_number.strip()
            for order_line in order.inbound_order_product_ids.filtered(
                lambda row: row.product_id.id == product.id
            )
            for serial in order_line.product_serial_number_ids
            if serial.serial_number and serial.serial_number.strip()
        })

    def _snapshot(self, order, picking):
        planned = self._planned_quantities(order)
        products = self.env["product.product"].browse(list(planned))
        plan_rows = []
        fact_rows = []
        detail_rows = []
        difference_rows = []
        planned_total = 0.0
        fact_total = 0.0
        for product in products:
            plan_qty = planned[product.id]
            lines = picking.move_line_ids.filtered(lambda line: line.product_id.id == product.id and line.state != "cancel")
            fact_qty = sum(lines.mapped("quantity"))
            rounding = product.uom_id.rounding
            changed = float_compare(plan_qty, fact_qty, precision_rounding=rounding) != 0
            scope_key = "product:%s" % product.id
            info = self._product_values(product)
            expected_serials = self._planned_serials(order, product) if product.tracking == "serial" else []
            plan_rows.append({"scope_key": scope_key, "product": product.display_name, "product_id": product.id, "tracking": product.tracking, "quantity": plan_qty, "serials": expected_serials})
            used_lines = lines.filtered(lambda line: not float_is_zero(line.quantity, precision_rounding=rounding))
            if product.tracking == "serial" and expected_serials:
                actual_serials = {
                    line.lot_id.name or line.lot_name
                    for line in used_lines
                    if line.lot_id.name or line.lot_name
                }
                missing_serials = sorted(set(expected_serials) - actual_serials)
                extra_serials = sorted(actual_serials - set(expected_serials))
                for serial in missing_serials:
                    difference_rows.append({"product": product.display_name, "tracking_dimension": "serial", "serial": serial, "plan": 1, "fact": 0, "difference": -1})
                for serial in extra_serials:
                    difference_rows.append({"product": product.display_name, "tracking_dimension": "serial", "serial": serial, "plan": 0, "fact": 1, "difference": 1})
            if used_lines:
                lot_names = ", ".join(sorted({name for name in used_lines.mapped("lot_id.name") + used_lines.mapped("lot_name") if name}))
                locations = ", ".join(sorted({name for name in used_lines.mapped("location_dest_id.display_name") if name}))
                packages = ", ".join(sorted({name for name in used_lines.mapped("result_package_id.name") if name}))
                fact_rows.append({
                    "scope_key": scope_key,
                    "id": used_lines[0].id if len(used_lines) == 1 and product.tracking != "serial" else False,
                    "product": product.display_name,
                    "product_id": product.id,
                    "tracking": product.tracking,
                    "lot": lot_names,
                    "location": locations,
                    "package": packages,
                    "quantity": fact_qty,
                })
                for line in used_lines:
                    detail_rows.append({
                        "id": line.id,
                        "product": product.display_name,
                        "lot": line.lot_id.name or line.lot_name or "",
                        "location": line.location_dest_id.display_name,
                        "package": line.result_package_id.name or "",
                        "quantity": line.quantity,
                    })
            if changed:
                difference_rows.append({"product": product.display_name, "plan": plan_qty, "fact": fact_qty, "difference": fact_qty - plan_qty})
            planned_total += plan_qty
            fact_total += fact_qty
        return {
            "operation": {"id": order.id, "code": order.reference, "name": order.project.display_name, "state": picking.state},
            "order_id": order.id,
            "picking_id": picking.id,
            "plan": plan_rows,
            "facts": fact_rows,
            "fact_details": detail_rows,
            "differences": difference_rows,
            "totals": {"planned": planned_total, "actual": fact_total, "difference_count": len(difference_rows)},
        }

    @api.model
    def action_process_inbound_scan(
        self, order_id, barcode, current_product_id=False,
        current_location_id=False, current_package_id=False,
    ):
        order = self._get_order(order_id)
        picking = self._get_picking(order)
        if not isinstance(barcode, str) or not barcode.strip() or len(barcode) > 512:
            raise ValidationError(_("Scan a non-empty barcode."))
        code = barcode.strip()
        if picking.state == "cancel":
            raise UserError(_("This receipt was cancelled."))
        if picking.state == "done":
            planned = self._planned_quantities(order)
            products = self.env["product.product"].search([("barcode", "=", code)], limit=2)
            if not products:
                products = self.env["product.product"].search([("default_code", "=", code)], limit=2)
            if len(products) == 1 and products.id in planned:
                return {"kind": "product", "product": self._product_values(products), "read_only": True}
            raise UserError(_("This receipt is closed; scan a planned product only to select its facts for pallet assignment."))
        if "|" in code:
            return {"kind": "composite_candidate"}

        # Validate identifiable serial labels against the WorldDepot plan
        # before the installed scan service has a chance to write a move line.
        serial_candidates = self.env["stock.lot"].search([("name", "=", code)], limit=2)
        if len(serial_candidates) == 1 and serial_candidates.product_id.tracking == "serial":
            if not current_product_id:
                raise UserError(_("Scan the planned serial-tracked product before scanning its serial number."))
            current_product = self.env["product.product"].browse(int(current_product_id)).exists()
            if current_product.id != serial_candidates.product_id.id:
                raise UserError(_("The scanned serial belongs to another product."))
            if current_product.id not in self._planned_quantities(order):
                raise UserError(_("The serial-tracked product is not part of this inbound order."))
            expected_serials = self._planned_serials(order, current_product)
            if expected_serials and code not in expected_serials:
                raise UserError(_("Serial number %s is not part of the inbound plan.") % code)

        # Delegate warehouse barcode interpretation and supported location,
        # package, and serial-context work to the already installed WMS scan
        # service. Product/LOT receiving remains a narrowly scoped adapter
        # because this service does not expose a general receipt-line API.
        scan_service = self.env["stock.barcode.lite.scan.service"]
        scan_result = scan_service.process_incoming_scan_barcode(
            code,
            picking_id=picking.id,
            current_location_id=int(current_location_id or 0) or False,
            current_package_id=int(current_package_id or 0) or False,
            current_product_id=int(current_product_id or 0) or False,
        )
        scan_kind = scan_result.get("type")
        if scan_kind == "location" and scan_result.get("success"):
            location_id = scan_result.get("current", {}).get("location_id")
            location = self.env["stock.location"].browse(int(location_id or 0)).exists()
            return {
                "kind": "location",
                "location_id": location.id if location else False,
                "location": location.display_name if location else "",
                "scan_service": scan_result,
            }
        if scan_kind in {"package", "serial"}:
            return {
                "kind": "package" if scan_kind == "package" else "serial_saved",
                "current": scan_result.get("current", {}),
                "scan_service": scan_result,
                "snapshot": self._snapshot(order, picking),
            }

        planned = self._planned_quantities(order)
        product_model = self.env["product.product"]
        products = product_model.search([("barcode", "=", code)], limit=2)
        if not products:
            products = product_model.search([("default_code", "=", code)], limit=2)
        if products:
            if len(products) != 1 or products.id not in planned:
                raise UserError(_("The scanned product is ambiguous or is not planned on this inbound order."))
            return {"kind": "product", "product": self._product_values(products)}
        if not current_product_id:
            raise UserError(_("Scan a planned product before scanning a LOT or serial number."))
        product = product_model.browse(int(current_product_id)).exists()
        if not product or product.id not in planned:
            raise UserError(_("The current product is not part of this inbound order."))
        if product.tracking == "none":
            raise UserError(_("This product is quantity-tracked; an unknown barcode cannot be used as a LOT or serial number."))
        lot = self.env["stock.lot"].search([("name", "=", code), ("product_id", "=", product.id)], limit=2)
        if len(lot) != 1:
            raise UserError(_("The LOT or serial number does not belong to the selected product."))
        if product.tracking == "lot":
            return {"kind": "lot", "lot": {"id": lot.id, "name": lot.name, "product_id": product.id}}
        if product.tracking != "serial":
            raise UserError(_("The scanned product tracking mode is not supported."))
        expected_serials = self._planned_serials(order, product)
        if expected_serials and lot.name not in expected_serials:
            raise UserError(_("Serial number %s is not part of the inbound plan.") % lot.name)
        move_lines = picking.move_line_ids.filtered(lambda line: line.product_id.id == product.id)
        duplicate = self.env["stock.move.line"].search_count([
            ("lot_id", "=", lot.id), ("quantity", ">", 0), ("state", "!=", "cancel"),
        ])
        if duplicate:
            raise UserError(_("Serial number %s has already been received." ) % lot.name)
        empty_line = move_lines.filtered(lambda line: not line.lot_id and not line.lot_name and float_is_zero(line.quantity, precision_rounding=product.uom_id.rounding))[:1]
        if not empty_line:
            raise UserError(_("The planned serial quantity is already fully scanned."))
        empty_line.write({"lot_id": lot.id, "lot_name": lot.name, "quantity": 1.0})
        return {"kind": "serial_saved", "product": self._product_values(product), "snapshot": self._snapshot(order, picking)}

    @api.model
    def action_save_inbound_fact(self, order_id, product_id, lot_id=False, quantity=0):
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order, require_open=True)
        try:
            quantity = float(quantity)
        except (TypeError, ValueError) as error:
            raise ValidationError(_("Enter a valid quantity.")) from error
        if not isfinite(quantity) or quantity <= 0:
            raise ValidationError(_("Quantity must be greater than zero."))
        product = self.env["product.product"].browse(int(product_id)).exists()
        planned = self._planned_quantities(order)
        if not product or product.id not in planned:
            raise UserError(_("The selected product is not planned on this inbound order."))
        if product.tracking == "serial":
            raise UserError(_("Serial-tracked products are saved one serial at a time by scanning the serial barcode."))
        if product.tracking == "lot":
            lot = self.env["stock.lot"].browse(int(lot_id or 0)).exists()
            if not lot or lot.product_id.id != product.id:
                raise UserError(_("A valid LOT for the selected product is required."))
        else:
            lot = self.env["stock.lot"]
            if lot_id:
                raise UserError(_("Quantity-tracked products cannot be assigned a LOT or serial."))
        rounding = product.uom_id.rounding
        current_lines = picking.move_line_ids.filtered(lambda line: line.product_id.id == product.id and line.state != "cancel")
        current_qty = sum(current_lines.mapped("quantity"))
        new_total = current_qty + quantity
        if float_compare(new_total, planned[product.id], precision_rounding=rounding) > 0:
            raise UserError(_("The accepted quantity cannot exceed the inbound plan."))
        if product.tracking == "lot":
            line = current_lines.filtered(lambda row: row.lot_id.id == lot.id and row.quantity > 0)[:1]
            if line:
                line.write({"quantity": line.quantity + quantity})
            else:
                line = current_lines.filtered(lambda row: float_is_zero(row.quantity, precision_rounding=rounding))[:1]
                if not line:
                    raise UserError(_("No unscanned planned line remains for this LOT."))
                line.write({"lot_id": lot.id, "lot_name": lot.name, "quantity": quantity})
        else:
            line = current_lines.filtered(lambda row: float_is_zero(row.quantity, precision_rounding=rounding))[:1]
            if not line:
                raise UserError(_("No unscanned planned line remains for this product."))
            line.write({"quantity": quantity})
        return self._snapshot(order, picking)

    @api.model
    def action_capture_serial_batch(self, order_id, product_barcode, serials):
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order, require_open=True)
        if not isinstance(serials, list) or not serials or len(serials) > 100 or any(not isinstance(item, str) or not item.strip() for item in serials):
            raise ValidationError(_("The serial batch is empty or invalid."))
        serials = [item.strip() for item in serials]
        if len(serials) != len(set(serials)):
            raise ValidationError(_("The serial batch contains duplicates; no serial was saved."))
        products = self.env["product.product"].search([("barcode", "=", product_barcode)], limit=2)
        if not products:
            products = self.env["product.product"].search([("default_code", "=", product_barcode)], limit=2)
        product = products if len(products) == 1 else self.env["product.product"]
        if not product or product.tracking != "serial" or product.id not in self._planned_quantities(order):
            raise UserError(_("The composite label product is not a planned serial-tracked product."))
        expected_serials = self._planned_serials(order, product)
        if expected_serials and not set(serials).issubset(set(expected_serials)):
            raise UserError(_("One or more serials are not part of the inbound plan; the whole batch was rejected."))
        lots = self.env["stock.lot"].search([("product_id", "=", product.id), ("name", "in", serials)])
        lot_by_name = {lot.name: lot for lot in lots}
        if set(lot_by_name) != set(serials):
            raise UserError(_("One or more serial numbers are not registered for this product; the whole batch was rejected."))
        duplicate_count = self.env["stock.move.line"].search_count([
            ("lot_id", "in", lots.ids), ("quantity", ">", 0), ("state", "!=", "cancel"),
        ])
        if duplicate_count:
            raise UserError(_("At least one serial has already been received; the whole batch was rejected."))
        lines = picking.move_line_ids.filtered(
            lambda line: line.product_id.id == product.id and not line.lot_id and not line.lot_name
            and float_is_zero(line.quantity, precision_rounding=product.uom_id.rounding)
        )
        if len(lines) < len(serials):
            raise UserError(_("The serial batch exceeds the remaining planned quantity; nothing was saved."))
        for line, serial in zip(lines, serials):
            line.write({"lot_id": lot_by_name[serial].id, "lot_name": serial, "quantity": 1.0})
        return self._snapshot(order, picking)

    @api.model
    def action_update_inbound_fact(self, order_id, fact_id, quantity):
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order, require_open=True)
        line = self.env["stock.move.line"].browse(int(fact_id)).exists()
        if not line or line.picking_id.id != picking.id or line.product_id.tracking == "serial":
            raise UserError(_("This receipt fact cannot be edited."))
        try:
            quantity = float(quantity)
        except (TypeError, ValueError) as error:
            raise ValidationError(_("Enter a valid quantity.")) from error
        if not isfinite(quantity) or quantity <= 0:
            raise ValidationError(_("Quantity must be greater than zero."))
        product_lines = picking.move_line_ids.filtered(lambda row: row.product_id.id == line.product_id.id)
        other_qty = sum(product_lines.filtered(lambda row: row.id != line.id).mapped("quantity"))
        plan_qty = self._planned_quantities(order).get(line.product_id.id, 0.0)
        if float_compare(other_qty + quantity, plan_qty, precision_rounding=line.product_uom_id.rounding) > 0:
            raise UserError(_("The edited fact would exceed the inbound plan."))
        line.write({"quantity": quantity})
        return self._snapshot(order, picking)

    @api.model
    def action_delete_inbound_fact(self, order_id, fact_id):
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order, require_open=True)
        line = self.env["stock.move.line"].browse(int(fact_id)).exists()
        if not line or line.picking_id.id != picking.id or line.product_id.tracking == "serial":
            raise UserError(_("This receipt fact cannot be deleted."))
        line.write({"quantity": 0.0, "lot_id": False, "lot_name": False})
        return self._snapshot(order, picking)

    @api.model
    def action_bind_inbound_product_to_package(self, order_id, product_id, package_code, location_id=False):
        """Bind the selected product's real receipt facts to a real Odoo package.

        WorldDepot creates a plan package per planned pallet, but its installed
        ORM API has no PDA method for actual package reassignment. This narrow
        adapter writes the real move lines through Odoo ORM. For open receipts,
        stock validation posts the inventory; for completed receipts, Odoo's
        stock.move.line write synchronizes the affected quants.
        """
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order)
        if picking.state == "cancel":
            raise UserError(_("This receipt was cancelled."))
        if not isinstance(package_code, str):
            raise ValidationError(_("Scan or enter a pallet code."))
        package_code = package_code.strip()
        if not package_code or len(package_code) > 128:
            raise ValidationError(_("Pallet code must contain 1 to 128 characters."))
        planned = self._planned_quantities(order)
        product = self.env["product.product"].browse(int(product_id)).exists()
        if not product or product.id not in planned:
            raise UserError(_("The selected product is not planned on this inbound order."))
        location = self.env["stock.location"].browse(int(location_id or 0)).exists()
        if picking.state != "done":
            if not location or location.usage != "internal":
                raise UserError(_("Scan a valid internal destination location before binding the pallet."))
            warehouse_root = order.project.warehouse.view_location_id
            ancestor_ids = set((location.parent_path or "").rstrip("/").split("/"))
            if warehouse_root and str(warehouse_root.id) not in ancestor_ids:
                raise UserError(_("The scanned location is outside the inbound project's warehouse."))
            if location.company_id and location.company_id != picking.company_id:
                raise UserError(_("The scanned location belongs to a different company."))
        lines = picking.move_line_ids.filtered(
            lambda line: line.product_id.id == product.id
            and line.state != "cancel"
            and not float_is_zero(line.quantity, precision_rounding=product.uom_id.rounding)
        )
        if not lines:
            raise UserError(_("Save at least one receipt fact for this product before package binding."))
        if product.tracking == "serial" and any(
            not line.lot_id and not line.lot_name for line in lines
        ):
            raise UserError(_("Every serial fact must have a serial number before package binding."))
        if product.tracking == "lot" and any(not line.lot_id and not line.lot_name for line in lines):
            raise UserError(_("Every LOT fact must have a LOT before package binding."))

        package_model = self.env["stock.quant.package"]
        package = package_model.search([("name", "=", package_code)], limit=2)
        if "barcode" in package_model._fields:
            by_barcode = package_model.search([("barcode", "=", package_code)], limit=2)
            if package and by_barcode and package != by_barcode:
                raise UserError(_("The pallet code matches multiple stock packages."))
            package = by_barcode or package
        if len(package) > 1:
            raise UserError(_("The pallet code is ambiguous."))
        if package:
            foreign_lines = self.env["stock.move.line"].search([
                ("result_package_id", "=", package.id),
                ("picking_id", "!=", picking.id),
                ("state", "!=", "cancel"),
            ])
            package_quant_count = self.env["stock.quant"].search_count([
                ("package_id", "=", package.id), ("quantity", "!=", 0),
            ])
            package_lines_in_picking = self.env["stock.move.line"].search([
                ("picking_id", "=", picking.id),
                ("result_package_id", "=", package.id),
                ("quantity", ">", 0),
                ("state", "!=", "cancel"),
            ]) if picking.state == "done" else self.env["stock.move.line"]
            if foreign_lines or (package_quant_count and not package_lines_in_picking):
                raise UserError(_("This pallet already belongs to another receipt or contains stock."))
            if "barcode" in package_model._fields:
                if package.barcode and package.barcode != package_code:
                    raise UserError(_("This stock package already has a different barcode."))
                if not package.barcode:
                    package.write({"barcode": package_code})
        else:
            package_values = {"name": package_code}
            if "barcode" in package_model._fields:
                package_values["barcode"] = package_code
            if "package_use" in package_model._fields:
                package_values["package_use"] = "disposable"
            package = package_model.create(package_values)
        if not all(line.result_package_id.id == package.id for line in lines):
            lines.write({"result_package_id": package.id})
        if picking.state != "done":
            self.env["stock.barcode.lite.scan.service"].apply_location_to_package(lines, location)
        snapshot = self._snapshot(order, picking)
        snapshot["package_binding"] = {
            "package_id": package.id,
            "package_code": package.barcode or package.name if "barcode" in package._fields else package.name,
            "product_id": product.id,
            "fact_line_ids": lines.ids,
        }
        return snapshot

    @api.model
    def action_validate_inbound(self, order_id):
        order = self._get_order(order_id, write=True)
        picking = self._get_picking(order, require_open=True)
        snapshot = self._snapshot(order, picking)
        if snapshot["differences"]:
            raise UserError(_("The receipt has Plan / Fact differences; it cannot be validated."))
        picking.check_access_rights("write")
        picking.check_access_rule("write")
        result = picking.button_validate()
        return {**self._snapshot(order, picking), "validate_result": result}

