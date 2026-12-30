import hashlib
import json
import uuid

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class PdaTv02Operation(models.Model):
    _name = "pda.tv02.operation"
    _description = "TV-02 Simulated WMS Operation"
    _order = "code, id"

    name = fields.Char(required=True)
    code = fields.Char(required=True, index=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    state = fields.Selection(
        [("draft", "Draft"), ("in_progress", "In Progress"), ("done", "Done"), ("cancelled", "Cancelled")],
        required=True, default="draft", index=True,
    )
    plan_line_ids = fields.One2many("pda.tv02.plan.line", "operation_id")
    fact_line_ids = fields.One2many("pda.tv02.fact.line", "operation_id")
    lock_ids = fields.One2many("pda.tv02.lock", "operation_id")
    validate_date = fields.Datetime(readonly=True)
    cancel_date = fields.Datetime(readonly=True)

    _sql_constraints = [("tv02_operation_code_unique", "unique(code)", "TV-02 operation codes must be unique.")]

    @api.model
    def _assert_operator(self):
        user = self.env.user
        if not (user.has_group("pda_wms_builder_tv02.group_tv02_operator") or user.has_group("base.group_system")):
            raise AccessError(_("You are not allowed to use the TV-02 PDA operation."))

    @api.model
    def _get_operation(self, operation_id):
        self._assert_operator()
        operation = self.browse(int(operation_id)).exists()
        if not operation:
            raise UserError(_("The TV-02 operation no longer exists."))
        operation.check_access("read")
        return operation

    @api.model
    def _lock_row(self, operation):
        self.env.cr.execute("SELECT id FROM pda_tv02_operation WHERE id = %s FOR UPDATE", [operation.id])
        if not self.env.cr.fetchone():
            raise UserError(_("The TV-02 operation no longer exists."))
        operation.invalidate_recordset()

    @api.model
    def _get_lock(self, operation):
        # The model's `active` field triggers Odoo's implicit active_test filter.
        # Inactive rows must remain visible so an exited operation can be resumed.
        return self.env["pda.tv02.lock"].with_context(active_test=False).sudo().search(
            [("operation_id", "=", operation.id)], limit=1
        )

    @api.model
    def _check_session(self, operation, token):
        lock = self._get_lock(operation)
        if not lock or not lock.active or lock.user_id != self.env.user or not token or lock.token != token:
            raise AccessError(_("The PDA operation session is no longer active. Re-enter the operation."))
        return lock

    @api.model
    def _acquire(self, operation, previous_token=None):
        self._lock_row(operation)
        if operation.state in ("done", "cancelled"):
            raise UserError(_("This operation is already closed."))
        lock = self._get_lock(operation)
        if lock and lock.active and lock.user_id != self.env.user:
            raise UserError(_("This operation is locked by %s.") % lock.user_id.display_name)
        token = previous_token if lock and lock.active and lock.token == previous_token else uuid.uuid4().hex
        values = {
            "user_id": self.env.user.id,
            "token": token,
            "generation": (lock.generation + 1) if lock else 1,
            "active": True,
            "acquired_at": fields.Datetime.now(),
        }
        if lock:
            lock.sudo().write(values)
        else:
            lock = self.env["pda.tv02.lock"].sudo().create({"operation_id": operation.id, **values})
        if operation.state == "draft":
            operation.write({"state": "in_progress"})
        return lock

    @api.model
    def action_enter(self, operation_code, previous_token=None):
        self._assert_operator()
        operation = self.search([("code", "=", operation_code)], limit=1)
        if not operation:
            raise UserError(_("TV-02 operation %s was not found.") % operation_code)
        self._acquire(operation, previous_token)
        return self._snapshot(operation, include_token=True)

    @api.model
    def action_snapshot(self, operation_id, session_token=None):
        operation = self._get_operation(operation_id)
        if session_token:
            self._check_session(operation, session_token)
        return self._snapshot(operation, include_token=bool(session_token))

    @api.model
    def action_resolve_barcode(self, operation_id, barcode, current_product_id=None, session_token=None):
        operation = self._get_operation(operation_id)
        self._check_session(operation, session_token)
        barcode = (barcode or "").strip()
        if not barcode or len(barcode) > 512:
            raise ValidationError(_("Enter a barcode of 1 to 512 characters."))
        candidates = []
        location = self.env["stock.location"].search([("barcode", "=", barcode), ("usage", "=", "internal")], limit=2)
        for record in location:
            candidates.append({"type": "location", "id": record.id, "name": record.display_name, "barcode": record.barcode})
        packages = self.env["stock.quant.package"].search([("name", "=", barcode)], limit=2)
        for record in packages:
            candidates.append({"type": "package", "id": record.id, "name": record.name, "barcode": record.name})
        products = self.env["product.product"].search(["|", ("barcode", "=", barcode), ("default_code", "=", barcode)], limit=3)
        for record in products:
            candidates.append({
                "type": "product", "id": record.id, "product_id": record.id,
                "name": record.display_name, "barcode": record.barcode or record.default_code,
                "default_code": record.default_code, "tracking": record.tracking,
            })
        lots = self.env["stock.lot"].search([("name", "=", barcode)], limit=3)
        for record in lots:
            candidates.append({
                "type": "lot", "id": record.id, "lot_id": record.id, "product_id": record.product_id.id,
                "name": record.name, "tracking": record.product_id.tracking,
            })
        if not candidates and current_product_id:
            product = self.env["product.product"].browse(int(current_product_id)).exists()
            if product and product.tracking in ("serial", "lot"):
                candidates.append({
                    "type": "tracking_candidate", "id": False, "name": barcode,
                    "value": barcode, "product_id": product.id, "tracking": product.tracking,
                })
        return {"operation_id": operation.id, "raw": barcode, "candidates": candidates}

    @api.model
    def action_open_scope(self, operation_id, location_id, package_id=None, session_token=None):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        self._check_session(operation, session_token)
        location = self.env["stock.location"].browse(int(location_id)).exists()
        package = self.env["stock.quant.package"].browse(int(package_id)).exists() if package_id else self.env["stock.quant.package"]
        if not location or location.usage != "internal" or location.company_id != operation.company_id:
            raise UserError(_("Choose a valid internal location for this operation."))
        if package_id and not package:
            raise UserError(_("The scanned package no longer exists."))
        plan_domain = [("operation_id", "=", operation.id), ("location_id", "=", location.id)]
        if package:
            plan_domain.append(("package_id", "=", package.id))
        elif self._operation_uses_packages(operation):
            # Location scans remain useful before the operator chooses one of its packages.
            pass
        if not self.env["pda.tv02.plan.line"].search_count(plan_domain):
            raise UserError(_("This location/package combination is not in the operation plan."))
        return {"scope": {"location_id": location.id, "location": location.display_name, "package_id": package.id or False, "package": package.name or False}}

    @api.model
    def _operation_uses_packages(self, operation):
        return bool(operation.plan_line_ids.filtered("package_id"))

    @api.model
    def action_select_product(self, operation_id, location_id, package_id, product_id, session_token=None):
        operation = self._get_operation(operation_id)
        self._check_session(operation, session_token)
        product = self.env["product.product"].browse(int(product_id)).exists()
        if not product or not product.is_storable:
            raise UserError(_("The scanned code is not a storable product."))
        if self._operation_uses_packages(operation) and not package_id:
            raise UserError(_("Scan a planned package before selecting a product."))
        domain = [("operation_id", "=", operation.id), ("location_id", "=", int(location_id)), ("product_id", "=", product.id)]
        if package_id:
            domain.append(("package_id", "=", int(package_id)))
        if not self.env["pda.tv02.plan.line"].search_count(domain):
            raise UserError(_("This product is not planned in the current operation scope."))
        return {
            "id": product.id, "product_id": product.id, "name": product.display_name,
            "barcode": product.barcode, "default_code": product.default_code,
            "tracking": product.tracking, "uom": product.uom_id.display_name,
        }

    @api.model
    def _make_scope_key(self, location_id, package_id, product_id, lot_id):
        return "%s|%s|%s|%s" % (int(location_id), int(package_id or 0), int(product_id), int(lot_id or 0))

    @api.model
    def _validate_capture(self, operation, location_id, package_id, product_id, lot_id, quantity, session_token):
        self._check_session(operation, session_token)
        product = self.env["product.product"].browse(int(product_id)).exists()
        location = self.env["stock.location"].browse(int(location_id)).exists()
        package = self.env["stock.quant.package"].browse(int(package_id)).exists() if package_id else self.env["stock.quant.package"]
        lot = self.env["stock.lot"].browse(int(lot_id)).exists() if lot_id else self.env["stock.lot"]
        if not product or not location or (package_id and not package):
            raise UserError(_("One or more scanned objects no longer exist."))
        if self._operation_uses_packages(operation) and not package:
            raise UserError(_("Scan a planned package before capturing a product."))
        if location.usage != "internal" or location.company_id != operation.company_id:
            raise UserError(_("The selected location does not belong to this operation company."))
        if type(quantity) not in (int, float) or quantity <= 0 or quantity > 100000:
            raise ValidationError(_("Quantity must be greater than zero and no more than 100000."))
        if product.tracking == "none" and lot_id:
            raise ValidationError(_("A quantity-managed product cannot receive a lot or serial."))
        if product.tracking in ("lot", "serial"):
            if not lot or lot.product_id != product:
                raise ValidationError(_("The Lot/SN does not belong to the selected product."))
        if product.tracking == "serial" and float(quantity) != 1.0:
            raise ValidationError(_("Serial tracked quantities must equal one."))
        plan_domain = [
            ("operation_id", "=", operation.id), ("location_id", "=", location.id),
            ("product_id", "=", product.id),
        ]
        if package:
            plan_domain.append(("package_id", "=", package.id))
        if lot:
            plan_domain.append(("lot_id", "=", lot.id))
        elif product.tracking != "none":
            raise ValidationError(_("Select a valid Lot/SN for this tracked product."))
        if not self.env["pda.tv02.plan.line"].search_count(plan_domain):
            raise UserError(_("This product/Lot/SN is not planned in the current operation scope."))
        return product, location, package, lot

    @api.model
    def _request_payload_hash(self, payload):
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    @api.model
    def _get_request(self, operation, request_key, payload):
        if not request_key or len(request_key) > 128:
            raise ValidationError(_("A valid idempotency request key is required."))
        digest = self._request_payload_hash(payload)
        request = self.env["pda.tv02.request"].search([
            ("operation_id", "=", operation.id), ("request_key", "=", request_key),
        ], limit=1)
        if request and request.payload_hash != digest:
            raise ValidationError(_("This request key was already used for a different capture."))
        return request, digest

    @api.model
    def _capture_one(self, operation, location, package, product, lot, quantity, request_key=None):
        key = self._make_scope_key(location.id, package.id if package else None, product.id, lot.id if lot else None)
        fact = self.env["pda.tv02.fact.line"].search([
            ("operation_id", "=", operation.id), ("scope_key", "=", key),
        ], limit=1)
        if product.tracking == "serial":
            duplicate = self.env["pda.tv02.fact.line"].search([
                ("operation_id", "=", operation.id), ("lot_id", "=", lot.id),
            ], limit=1)
            if duplicate:
                raise UserError(_("Serial number %s has already been captured.") % lot.name)
        if fact:
            fact.sudo().write({"quantity": fact.quantity + quantity})
        else:
            fact = self.env["pda.tv02.fact.line"].sudo().create({
                "operation_id": operation.id, "location_id": location.id,
                "package_id": package.id if package else False, "product_id": product.id,
                "lot_id": lot.id if lot else False, "quantity": quantity,
            })
        return fact

    @api.model
    def action_capture_fact(self, operation_id, location_id, package_id, product_id, lot_id, quantity, session_token, request_key):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        product, location, package, lot = self._validate_capture(
            operation, location_id, package_id, product_id, lot_id, quantity, session_token
        )
        payload = {"location": location.id, "package": package.id if package else False,
                   "product": product.id, "lot": lot.id if lot else False, "quantity": quantity}
        request, digest = self._get_request(operation, request_key, payload)
        if request:
            return self._snapshot(operation, include_token=True)
        self._capture_one(operation, location, package, product, lot, quantity)
        result = self._snapshot(operation, include_token=True)
        self.env["pda.tv02.request"].sudo().create({
            "operation_id": operation.id, "request_key": request_key,
            "payload_hash": digest, "result": result,
        })
        return result

    @api.model
    def action_capture_batch_serials(self, operation_id, location_id, package_id, product_id, serial_ids, session_token, request_key):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        self._check_session(operation, session_token)
        if not isinstance(serial_ids, list) or not serial_ids or len(serial_ids) > 100:
            raise ValidationError(_("A serial batch must contain 1 to 100 serial numbers."))
        if any(not isinstance(serial, str) or not serial.strip() or len(serial) > 128 for serial in serial_ids):
            raise ValidationError(_("Every serial in a batch must be a non-empty string of at most 128 characters."))
        if len(set(serial_ids)) != len(serial_ids):
            raise ValidationError(_("The QR payload contains a duplicate serial; the entire batch was rejected."))
        product = self.env["product.product"].browse(int(product_id)).exists()
        location = self.env["stock.location"].browse(int(location_id)).exists()
        package = self.env["stock.quant.package"].browse(int(package_id)).exists() if package_id else self.env["stock.quant.package"]
        if not product or product.tracking != "serial":
            raise ValidationError(_("Batch capture only accepts a serial tracked product."))
        if self._operation_uses_packages(operation) and not package:
            raise UserError(_("Scan a planned package before capturing serials."))
        payload = {"location": location_id, "package": package_id or False, "product": product_id, "serials": serial_ids}
        request, digest = self._get_request(operation, request_key, payload)
        if request:
            return self._snapshot(operation, include_token=True)
        serials = self.env["stock.lot"].search([("name", "in", serial_ids), ("product_id", "=", product.id)])
        serial_by_name = {lot.name: lot for lot in serials}
        missing = sorted(set(serial_ids) - set(serial_by_name))
        if missing:
            raise ValidationError(_("Unknown or wrong-product serials: %s") % ", ".join(missing))
        for name in serial_ids:
            self._validate_capture(operation, location.id, package.id if package else False,
                                   product.id, serial_by_name[name].id, 1, session_token)
            existing = self.env["pda.tv02.fact.line"].search([
                ("operation_id", "=", operation.id), ("lot_id", "=", serial_by_name[name].id),
            ], limit=1)
            if existing:
                raise UserError(_("Serial number %s is already in the operation. The batch was rejected without saving.") % name)
        for name in serial_ids:
            self._capture_one(operation, location, package, product, serial_by_name[name], 1)
        result = self._snapshot(operation, include_token=True)
        self.env["pda.tv02.request"].sudo().create({
            "operation_id": operation.id, "request_key": request_key,
            "payload_hash": digest, "result": result,
        })
        return result

    @api.model
    def action_update_fact(self, operation_id, fact_id, quantity, session_token, request_key):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        self._check_session(operation, session_token)
        fact = self.env["pda.tv02.fact.line"].search([("id", "=", int(fact_id)), ("operation_id", "=", operation.id)], limit=1)
        if not fact:
            raise UserError(_("The operation fact no longer exists."))
        if fact.product_id.tracking == "serial":
            raise ValidationError(_("A serial fact can only be removed or remain at quantity one."))
        if type(quantity) not in (int, float) or quantity <= 0 or quantity > 100000:
            raise ValidationError(_("Quantity must be greater than zero and no more than 100000."))
        payload = {"fact_id": fact.id, "quantity": quantity}
        request, digest = self._get_request(operation, request_key, payload)
        if request:
            return self._snapshot(operation, include_token=True)
        fact.sudo().write({"quantity": quantity})
        result = self._snapshot(operation, include_token=True)
        self.env["pda.tv02.request"].sudo().create({"operation_id": operation.id, "request_key": request_key, "payload_hash": digest, "result": result})
        return result

    @api.model
    def action_delete_fact(self, operation_id, fact_id, session_token, request_key):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        self._check_session(operation, session_token)
        fact = self.env["pda.tv02.fact.line"].search([("id", "=", int(fact_id)), ("operation_id", "=", operation.id)], limit=1)
        if not fact:
            raise UserError(_("The operation fact no longer exists."))
        payload = {"fact_id": fact.id, "delete": True}
        request, digest = self._get_request(operation, request_key, payload)
        if request:
            return self._snapshot(operation, include_token=True)
        fact.sudo().unlink()
        result = self._snapshot(operation, include_token=True)
        self.env["pda.tv02.request"].sudo().create({"operation_id": operation.id, "request_key": request_key, "payload_hash": digest, "result": result})
        return result

    @api.model
    def action_exit(self, operation_id, session_token):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        lock = self._check_session(operation, session_token)
        lock.sudo().write({"active": False, "token": False, "user_id": False, "released_at": fields.Datetime.now(), "generation": lock.generation + 1})
        return self._snapshot(operation)

    @api.model
    def action_force_unlock(self, operation_id, reason=""):
        user = self.env.user
        if not (user.has_group("pda_wms_builder_tv02.group_tv02_supervisor") or user.has_group("base.group_system")):
            raise AccessError(_("Only a TV-02 supervisor can release an abandoned operation lock."))
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        lock = self._get_lock(operation)
        if lock:
            lock.sudo().write({
                "active": False, "token": False, "user_id": False,
                "released_at": fields.Datetime.now(), "generation": lock.generation + 1,
                "release_reason": (reason or "Supervisor unlock")[:256],
            })
        return self._snapshot(operation)

    @api.model
    def action_validate(self, operation_id, session_token):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        lock = self._check_session(operation, session_token)
        differences = self._differences(operation)
        if differences:
            raise UserError(_("Plan and Fact differ. Resolve all lines before validating: %s") % ", ".join(
                "%s (%s/%s)" % (line["product"], line["planned"], line["actual"]) for line in differences[:10]
            ))
        operation.write({"state": "done", "validate_date": fields.Datetime.now()})
        lock.sudo().write({"active": False, "token": False, "user_id": False, "released_at": fields.Datetime.now(), "generation": lock.generation + 1})
        return self._snapshot(operation)

    @api.model
    def action_cancel(self, operation_id, session_token):
        operation = self._get_operation(operation_id)
        self._lock_row(operation)
        lock = self._check_session(operation, session_token)
        operation.write({"state": "cancelled", "cancel_date": fields.Datetime.now()})
        lock.sudo().write({"active": False, "token": False, "user_id": False, "released_at": fields.Datetime.now(), "generation": lock.generation + 1})
        return self._snapshot(operation)

    def action_admin_unlock(self):
        self.ensure_one()
        if not (self.env.user.has_group("pda_wms_builder_tv02.group_tv02_supervisor")
                or self.env.user.has_group("base.group_system")):
            raise AccessError(_("Only a TV-02 supervisor can release an abandoned operation lock."))
        return self.action_force_unlock(self.id, _("Unlocked by supervisor from the operation record"))

    @api.model
    def _differences(self, operation):
        plan_by_key = {row.scope_key: row for row in operation.plan_line_ids}
        fact_by_key = {row.scope_key: row for row in operation.fact_line_ids}
        result = []
        for key in sorted(set(plan_by_key) | set(fact_by_key)):
            plan = plan_by_key.get(key)
            fact = fact_by_key.get(key)
            planned = plan.quantity if plan else 0.0
            actual = fact.quantity if fact else 0.0
            if abs(planned - actual) > 1e-6:
                product = (plan or fact).product_id
                result.append({
                    "scope_key": key, "location": (plan or fact).location_id.display_name,
                    "package": (plan or fact).package_id.name or "", "product": product.display_name,
                    "tracking": product.tracking, "lot": ((plan or fact).lot_id.name or ""),
                    "planned": planned, "actual": actual, "delta": actual - planned,
                    "is_difference": True,
                })
        return result

    @api.model
    def _snapshot(self, operation, include_token=False):
        plan = []
        for line in operation.plan_line_ids:
            plan.append({
                "id": line.id, "scope_key": line.scope_key, "location_id": line.location_id.id,
                "location": line.location_id.display_name, "package_id": line.package_id.id or False,
                "package": line.package_id.name or "", "product_id": line.product_id.id,
                "product": line.product_id.display_name, "tracking": line.product_id.tracking,
                "lot_id": line.lot_id.id or False, "lot": line.lot_id.name or "",
                "quantity": line.quantity,
            })
        facts = []
        for line in operation.fact_line_ids:
            facts.append({
                "id": line.id, "scope_key": line.scope_key, "location_id": line.location_id.id,
                "location": line.location_id.display_name, "package_id": line.package_id.id or False,
                "package": line.package_id.name or "", "product_id": line.product_id.id,
                "product": line.product_id.display_name, "tracking": line.product_id.tracking,
                "lot_id": line.lot_id.id or False, "lot": line.lot_id.name or "",
                "quantity": line.quantity,
            })
        diffs = self._differences(operation)
        lock = self._get_lock(operation)
        result = {
            "operation": {"id": operation.id, "code": operation.code, "name": operation.name, "state": operation.state},
            "plan": plan, "facts": facts, "differences": diffs,
            "totals": {
                "planned": sum(row["quantity"] for row in plan),
                "actual": sum(row["quantity"] for row in facts),
                "difference_count": len(diffs),
            },
            "lock": {
                "active": bool(lock and lock.active),
                "owner": lock.user_id.display_name if lock and lock.active else "",
                "user_id": lock.user_id.id if lock and lock.active else False,
                "generation": lock.generation if lock else 0,
                "session_token": lock.token if include_token and lock and lock.active and lock.user_id == self.env.user else False,
            },
        }
        return result

    @api.model
    def action_resolve_gs1(self, operation_id, gtin, lot_name, location_id, package_id=None, session_token=None):
        operation = self._get_operation(operation_id)
        self._check_session(operation, session_token)
        mapping = self.env["pda.tv02.barcode.map"].search([("gtin", "=", str(gtin)), ("active", "=", True)], limit=1)
        if not mapping:
            raise UserError(_("GS1 GTIN %s is not mapped in this TV-02 fixture.") % gtin)
        product = mapping.product_id
        lot = self.env["stock.lot"].search([("name", "=", lot_name), ("product_id", "=", product.id)], limit=1)
        if product.tracking != "lot" or not lot:
            raise UserError(_("The GS1 product or lot is not valid for this operation."))
        plan_domain = [
            ("operation_id", "=", operation.id), ("location_id", "=", int(location_id)),
            ("product_id", "=", product.id), ("lot_id", "=", lot.id),
        ]
        if package_id:
            plan_domain.append(("package_id", "=", int(package_id)))
        if self._operation_uses_packages(operation) and not package_id:
            raise UserError(_("Scan a planned package before scanning a GS1 lot."))
        if not self.env["pda.tv02.plan.line"].search_count(plan_domain):
            raise UserError(_("The GS1 product and lot are not in the current plan scope."))
        return {
            "product": {"id": product.id, "product_id": product.id, "name": product.display_name,
                        "barcode": product.barcode, "default_code": product.default_code,
                        "tracking": product.tracking, "uom": product.uom_id.display_name},
            "lot": {"id": lot.id, "lot_id": lot.id, "name": lot.name, "product_id": product.id},
        }


class PdaTv02PlanLine(models.Model):
    _name = "pda.tv02.plan.line"
    _description = "TV-02 Simulated Plan Line"
    _order = "location_id, package_id, product_id, lot_id"

    operation_id = fields.Many2one("pda.tv02.operation", required=True, ondelete="cascade", index=True)
    location_id = fields.Many2one("stock.location", required=True, ondelete="restrict")
    package_id = fields.Many2one("stock.quant.package", ondelete="restrict")
    product_id = fields.Many2one("product.product", required=True, ondelete="restrict")
    lot_id = fields.Many2one("stock.lot", ondelete="restrict")
    quantity = fields.Float(required=True, digits="Product Unit of Measure")
    scope_key = fields.Char(compute="_compute_scope_key", store=True, index=True)

    _sql_constraints = [
        ("tv02_plan_key_unique", "unique(operation_id, scope_key)", "The TV-02 plan cannot repeat a scope key."),
        ("tv02_plan_quantity_positive", "check(quantity > 0)", "Plan quantities must be positive."),
    ]

    @api.depends("location_id", "package_id", "product_id", "lot_id")
    def _compute_scope_key(self):
        for line in self:
            line.scope_key = "%s|%s|%s|%s" % (line.location_id.id or 0, line.package_id.id or 0, line.product_id.id or 0, line.lot_id.id or 0)


class PdaTv02FactLine(models.Model):
    _name = "pda.tv02.fact.line"
    _description = "TV-02 Simulated Fact Line"
    _order = "location_id, package_id, product_id, lot_id"

    operation_id = fields.Many2one("pda.tv02.operation", required=True, ondelete="cascade", index=True)
    location_id = fields.Many2one("stock.location", required=True, ondelete="restrict")
    package_id = fields.Many2one("stock.quant.package", ondelete="restrict")
    product_id = fields.Many2one("product.product", required=True, ondelete="restrict")
    lot_id = fields.Many2one("stock.lot", ondelete="restrict")
    quantity = fields.Float(required=True, digits="Product Unit of Measure")
    scope_key = fields.Char(compute="_compute_scope_key", store=True, index=True)

    _sql_constraints = [
        ("tv02_fact_key_unique", "unique(operation_id, scope_key)", "A TV-02 fact key can only have one current line."),
        ("tv02_fact_quantity_positive", "check(quantity > 0)", "Fact quantities must be positive."),
    ]

    @api.depends("location_id", "package_id", "product_id", "lot_id")
    def _compute_scope_key(self):
        for line in self:
            line.scope_key = "%s|%s|%s|%s" % (line.location_id.id or 0, line.package_id.id or 0, line.product_id.id or 0, line.lot_id.id or 0)


class PdaTv02Lock(models.Model):
    _name = "pda.tv02.lock"
    _description = "TV-02 Exclusive Operation Lock"

    operation_id = fields.Many2one("pda.tv02.operation", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", ondelete="set null")
    token = fields.Char(copy=False)
    generation = fields.Integer(default=0, required=True)
    active = fields.Boolean(default=False, index=True)
    acquired_at = fields.Datetime()
    released_at = fields.Datetime()
    release_reason = fields.Char()

    _sql_constraints = [("tv02_lock_operation_unique", "unique(operation_id)", "An operation has at most one lock row.")]


class PdaTv02Request(models.Model):
    _name = "pda.tv02.request"
    _description = "TV-02 Idempotent Request Record"

    operation_id = fields.Many2one("pda.tv02.operation", required=True, ondelete="cascade", index=True)
    request_key = fields.Char(required=True, index=True)
    payload_hash = fields.Char(required=True)
    result = fields.Json(required=True)

    _sql_constraints = [("tv02_request_key_unique", "unique(operation_id, request_key)", "A TV-02 operation request key must be unique.")]


class PdaTv02BarcodeMap(models.Model):
    _name = "pda.tv02.barcode.map"
    _description = "TV-02 Additional Barcode Mapping"

    name = fields.Char(required=True)
    gtin = fields.Char(required=True, index=True)
    product_id = fields.Many2one("product.product", required=True, ondelete="cascade")
    active = fields.Boolean(default=True)

    _sql_constraints = [("tv02_gtin_unique", "unique(gtin)", "TV-02 GTIN mappings must be unique.")]
