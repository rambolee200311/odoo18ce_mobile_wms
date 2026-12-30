import hashlib
import json
import uuid
from pathlib import Path

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class PdaTv02CountTicket(models.Model):
    _name = "pda.tv02.count.ticket"
    _description = "TV-02 Simulated Cycle Count Ticket"
    _order = "code, id"

    name = fields.Char(required=True)
    code = fields.Char(required=True, index=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    source_operation_id = fields.Many2one("pda.tv02.operation", required=True, ondelete="restrict")
    state = fields.Selection(
        [("draft", "Draft"), ("in_progress", "In Progress"), ("done", "Counted"), ("cancelled", "Cancelled")],
        default="draft", required=True, index=True,
    )
    plan_line_ids = fields.One2many("pda.tv02.count.plan.line", "ticket_id")
    fact_line_ids = fields.One2many("pda.tv02.count.fact.line", "ticket_id")
    lock_ids = fields.One2many("pda.tv02.count.lock", "ticket_id")
    validate_date = fields.Datetime(readonly=True)
    cancel_date = fields.Datetime(readonly=True)

    _sql_constraints = [("tv02_count_ticket_code_unique", "unique(code)", "Count sheet codes must be unique.")]

    @api.model
    def _assert_operator(self):
        if not (self.env.user.has_group("pda_wms_builder_tv02.group_tv02_operator")
                or self.env.user.has_group("base.group_system")):
            raise AccessError(_("You are not allowed to use cycle count."))

    @api.model
    def initialize_demo(self):
        """Idempotently publish the third page and a count plan copied from TV-OP-P01."""
        source = self.env["pda.tv02.operation"].sudo().search([("code", "=", "TV-OP-P01")], limit=1)
        if not source:
            raise UserError(_("Initialize TV-02 master data before the extension."))
        ticket = self.search([("code", "=", "TV-CC-01")], limit=1)
        if not ticket:
            ticket = self.create({
                "name": "TV-02 Cycle Count Sheet 01", "code": "TV-CC-01",
                "company_id": source.company_id.id, "source_operation_id": source.id,
            })
        if ticket.source_operation_id != source:
            raise ValidationError(_("TV-CC-01 is bound to a different source plan."))
        if not ticket.plan_line_ids:
            self.env["pda.tv02.count.plan.line"].create([{
                "ticket_id": ticket.id,
                "location_id": line.location_id.id,
                "package_id": line.package_id.id or False,
                "product_id": line.product_id.id,
                "lot_id": line.lot_id.id or False,
                "quantity": line.quantity,
            } for line in source.plan_line_ids])
        page_path = Path(__file__).resolve().parents[1] / "data" / "pages" / "cycle_count.json"
        definition = json.loads(page_path.read_text(encoding="utf-8"))
        page = self.env["pda.tv02.page"].sudo().search([("key", "=", "tv02_cycle_count")], limit=1)
        values = {"name": definition["title"], "definition": definition, "published": True}
        if page:
            if page.definition != definition or page.name != values["name"] or not page.published:
                page.write({**values, "revision": page.revision + 1})
        else:
            self.env["pda.tv02.page"].sudo().create({"key": "tv02_cycle_count", **values})
        return {"ticket_id": ticket.id, "plan_count": len(ticket.plan_line_ids)}

    @api.model
    def action_list_tickets(self):
        self._assert_operator()
        return [{"id": row.id, "code": row.code, "name": row.name, "state": row.state}
                for row in self.search([("state", "in", ["draft", "in_progress"])])]

    @api.model
    def _ticket(self, ticket_id):
        self._assert_operator()
        ticket = self.browse(int(ticket_id)).exists()
        if not ticket:
            raise UserError(_("The count sheet no longer exists."))
        ticket.check_access("read")
        return ticket

    @api.model
    def _lock_row(self, ticket):
        self.env.cr.execute("SELECT id FROM pda_tv02_count_ticket WHERE id = %s FOR UPDATE", [ticket.id])
        if not self.env.cr.fetchone():
            raise UserError(_("The count sheet no longer exists."))
        ticket.invalidate_recordset()

    @api.model
    def _get_lock(self, ticket):
        return self.env["pda.tv02.count.lock"].with_context(active_test=False).sudo().search(
            [("ticket_id", "=", ticket.id)], limit=1,
        )

    @api.model
    def _check_session(self, ticket, token):
        lock = self._get_lock(ticket)
        if not lock or not lock.active or lock.user_id != self.env.user or not token or lock.token != token:
            raise AccessError(_("This cycle count session is stale or no longer owns the ticket lock."))
        return lock

    @api.model
    def _release_lock(self, lock):
        if lock:
            lock.sudo().write({"active": False, "user_id": False, "token": False, "acquired_at": False})

    @api.model
    def _snapshot(self, ticket, include_token=False):
        plans = ticket.plan_line_ids.sorted("id")
        facts = ticket.fact_line_ids.sorted("id")
        plan_by_key = {line.scope_key: line for line in plans}
        fact_by_key = {line.scope_key: line for line in facts}
        keys = sorted(set(plan_by_key) | set(fact_by_key))
        plan_rows, fact_rows, differences = [], [], []
        for key in keys:
            plan, fact = plan_by_key.get(key), fact_by_key.get(key)
            row = plan or fact
            shared = {
                "scope_key": key,
                "location": row.location_id.display_name,
                "package": row.package_id.name or "",
                "product": row.product_id.display_name,
                "tracking": row.product_id.tracking,
                "lot": row.lot_id.name or "",
            }
            if plan:
                plan_rows.append({**shared, "quantity": plan.quantity})
            if fact:
                fact_rows.append({**shared, "id": fact.id, "location_id": fact.location_id.id,
                                  "package_id": fact.package_id.id or False, "product_id": fact.product_id.id,
                                  "lot_id": fact.lot_id.id or False, "quantity": fact.quantity})
            planned, actual = plan.quantity if plan else 0, fact.quantity if fact else 0
            if planned != actual:
                differences.append({**shared, "planned": planned, "actual": actual, "delta": actual - planned})
        result = {
            "ticket": {"id": ticket.id, "code": ticket.code, "name": ticket.name, "state": ticket.state},
            "plan": plan_rows,
            "facts": fact_rows,
            "differences": differences,
            "totals": {
                "planned": sum(line.quantity for line in plans),
                "actual": sum(line.quantity for line in facts),
                "difference_count": len(differences),
                "difference_quantity": sum(abs(row["delta"]) for row in differences),
            },
        }
        if include_token:
            lock = self._get_lock(ticket)
            result["lock"] = {
                "active": bool(lock and lock.active),
                "user_id": lock.user_id.id if lock and lock.user_id else False,
                "user": lock.user_id.display_name if lock and lock.user_id else "",
                "generation": lock.generation if lock else 0,
                "session_token": lock.token if lock and lock.active else "",
            }
        return result

    @api.model
    def action_enter(self, ticket_code, previous_token=None):
        self._assert_operator()
        ticket = self.search([("code", "=", ticket_code)], limit=1)
        if not ticket:
            raise UserError(_("Count sheet %s was not found.") % ticket_code)
        self._lock_row(ticket)
        if ticket.state in ("done", "cancelled"):
            raise UserError(_("This count sheet is already closed."))
        lock = self._get_lock(ticket)
        if lock and lock.active:
            if lock.user_id != self.env.user:
                raise UserError(_("Count sheet is locked by %s.") % lock.user_id.display_name)
            if not previous_token or previous_token != lock.token:
                raise UserError(_("This user already has an active count session."))
            token = lock.token
        else:
            token = uuid.uuid4().hex
        values = {"user_id": self.env.user.id, "token": token, "active": True,
                  "generation": (lock.generation + 1) if lock else 1, "acquired_at": fields.Datetime.now()}
        if lock:
            lock.sudo().write(values)
        else:
            lock = self.env["pda.tv02.count.lock"].sudo().create({"ticket_id": ticket.id, **values})
        if ticket.state == "draft":
            ticket.sudo().write({"state": "in_progress"})
        return self._snapshot(ticket, include_token=True)

    @api.model
    def action_snapshot(self, ticket_id, session_token=None):
        ticket = self._ticket(ticket_id)
        if session_token:
            self._check_session(ticket, session_token)
        return self._snapshot(ticket, include_token=bool(session_token))

    @api.model
    def action_resolve(self, ticket_id=None, barcode="", current_product_id=None, session_token=None):
        self._assert_operator()
        if ticket_id:
            ticket = self._ticket(ticket_id)
            self._check_session(ticket, session_token)
        barcode = (barcode or "").strip()
        if not barcode or len(barcode) > 512:
            raise ValidationError(_("Enter a barcode of 1 to 512 characters."))
        candidates = []
        locations = self.env["stock.location"].search([("barcode", "=", barcode), ("usage", "=", "internal")], limit=2)
        candidates += [{"type": "location", "id": row.id, "name": row.display_name} for row in locations]
        packages = self.env["stock.quant.package"].search([("name", "=", barcode)], limit=2)
        candidates += [{"type": "package", "id": row.id, "name": row.name} for row in packages]
        products = self.env["product.product"].search(["|", ("barcode", "=", barcode), ("default_code", "=", barcode)], limit=3)
        candidates += [{"type": "product", "id": row.id, "product_id": row.id, "name": row.display_name,
                        "tracking": row.tracking, "barcode": row.barcode or row.default_code} for row in products]
        lots = self.env["stock.lot"].search([("name", "=", barcode)], limit=3)
        candidates += [{"type": "lot", "id": row.id, "lot_id": row.id, "product_id": row.product_id.id,
                        "name": row.name, "tracking": row.product_id.tracking} for row in lots]
        if not candidates and current_product_id:
            product = self.env["product.product"].browse(int(current_product_id)).exists()
            if product and product.tracking in ("lot", "serial"):
                candidates.append({"type": "tracking_candidate", "id": False, "name": barcode,
                                   "value": barcode, "product_id": product.id, "tracking": product.tracking})
        return {"raw": barcode, "candidates": candidates}

    @api.model
    def action_open_location(self, ticket_id, location_id, session_token):
        ticket = self._ticket(ticket_id)
        self._check_session(ticket, session_token)
        location = self.env["stock.location"].browse(int(location_id)).exists()
        if not location or location.usage != "internal" or location.company_id != ticket.company_id:
            raise UserError(_("Choose a valid internal count location."))
        if not ticket.plan_line_ids.filtered(lambda line: line.location_id == location):
            raise UserError(_("This location is not part of the count plan."))
        return {"location_id": location.id, "location": location.display_name, "package_id": False, "package": ""}

    @api.model
    def action_open_package(self, ticket_id, location_id, package_id, session_token):
        ticket = self._ticket(ticket_id)
        self._check_session(ticket, session_token)
        plan = ticket.plan_line_ids.filtered(lambda line: line.location_id.id == int(location_id) and line.package_id.id == int(package_id))
        package = self.env["stock.quant.package"].browse(int(package_id)).exists()
        if not package or not plan:
            raise UserError(_("This package is not planned at the selected location."))
        return {"location_id": int(location_id), "location": plan[0].location_id.display_name,
                "package_id": package.id, "package": package.name}

    @api.model
    def action_select_product(self, ticket_id, location_id, package_id, product_id, session_token):
        ticket = self._ticket(ticket_id)
        self._check_session(ticket, session_token)
        product = self.env["product.product"].browse(int(product_id)).exists()
        plan = ticket.plan_line_ids.filtered(lambda line: line.location_id.id == int(location_id)
                                             and line.product_id == product
                                             and (not package_id or line.package_id.id == int(package_id)))
        package_required = bool(ticket.plan_line_ids.filtered("package_id"))
        if not product or not product.is_storable or not plan:
            raise UserError(_("This product is not planned in the selected count scope."))
        if package_required and not package_id:
            raise UserError(_("Scan a planned package first."))
        return {"id": product.id, "product_id": product.id, "name": product.display_name,
                "tracking": product.tracking, "barcode": product.barcode, "default_code": product.default_code}

    @api.model
    def _request(self, ticket, request_key, payload):
        if not request_key or len(request_key) > 128:
            raise ValidationError(_("A valid request key is required."))
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        row = self.env["pda.tv02.count.request"].sudo().search([
            ("ticket_id", "=", ticket.id), ("request_key", "=", request_key),
        ], limit=1)
        if row and row.payload_hash != digest:
            raise ValidationError(_("This request key was reused with different count data."))
        return row, digest

    @api.model
    def action_capture(self, ticket_id, location_id, package_id, product_id, lot_id, quantity, session_token, request_key):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        self._check_session(ticket, session_token)
        product = self.env["product.product"].browse(int(product_id)).exists()
        location = self.env["stock.location"].browse(int(location_id)).exists()
        package = self.env["stock.quant.package"].browse(int(package_id)).exists() if package_id else self.env["stock.quant.package"]
        lot = self.env["stock.lot"].browse(int(lot_id)).exists() if lot_id else self.env["stock.lot"]
        if not product or not location or (package_id and not package):
            raise UserError(_("A scanned count object no longer exists."))
        if type(quantity) not in (int, float) or quantity <= 0 or quantity > 100000:
            raise ValidationError(_("Count quantity must be positive and no more than 100000."))
        if product.tracking == "none" and lot_id:
            raise ValidationError(_("A quantity-managed product cannot have a Lot/SN."))
        if product.tracking in ("lot", "serial") and (not lot or lot.product_id != product):
            raise ValidationError(_("The Lot/SN does not belong to the selected product."))
        if product.tracking == "serial" and float(quantity) != 1:
            raise ValidationError(_("Serial count quantity must be one."))
        plan = ticket.plan_line_ids.filtered(lambda line: line.location_id == location and line.product_id == product
                                             and line.lot_id == lot and line.package_id == package)
        if not plan:
            raise UserError(_("This product/Lot/SN is not planned in the current count scope."))
        payload = {"location": location.id, "package": package.id or False, "product": product.id,
                   "lot": lot.id or False, "quantity": quantity}
        request, digest = self._request(ticket, request_key, payload)
        if request:
            return self._snapshot(ticket, include_token=True)
        if product.tracking == "serial" and ticket.fact_line_ids.filtered(lambda line: line.lot_id == lot):
            raise UserError(_("Serial %s has already been counted.") % lot.name)
        scope_key = "%s|%s|%s|%s" % (location.id, package.id or 0, product.id, lot.id or 0)
        fact = ticket.fact_line_ids.filtered(lambda line: line.scope_key == scope_key)[:1]
        if fact:
            fact.sudo().write({"quantity": fact.quantity + quantity})
        else:
            fact = self.env["pda.tv02.count.fact.line"].sudo().create({
                "ticket_id": ticket.id, "location_id": location.id, "package_id": package.id or False,
                "product_id": product.id, "lot_id": lot.id or False, "quantity": quantity,
            })
        self.env["pda.tv02.count.request"].sudo().create({
            "ticket_id": ticket.id, "request_key": request_key, "payload_hash": digest,
        })
        return self._snapshot(ticket, include_token=True)

    @api.model
    def action_update_fact(self, ticket_id, fact_id, quantity, session_token, request_key):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        self._check_session(ticket, session_token)
        if type(quantity) not in (int, float) or quantity <= 0 or quantity > 100000:
            raise ValidationError(_("Corrected quantity must be positive and no more than 100000."))
        fact = self.env["pda.tv02.count.fact.line"].browse(int(fact_id)).exists()
        if not fact or fact.ticket_id != ticket:
            raise UserError(_("The selected count line does not belong to this ticket."))
        fact.sudo().write({"quantity": quantity})
        return self._snapshot(ticket, include_token=True)

    @api.model
    def action_delete_fact(self, ticket_id, fact_id, session_token, request_key):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        self._check_session(ticket, session_token)
        fact = self.env["pda.tv02.count.fact.line"].browse(int(fact_id)).exists()
        if not fact or fact.ticket_id != ticket:
            raise UserError(_("The selected count line does not belong to this ticket."))
        fact.sudo().unlink()
        return self._snapshot(ticket, include_token=True)

    @api.model
    def action_exit(self, ticket_id, session_token):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        lock = self._check_session(ticket, session_token)
        self._release_lock(lock)
        return self._snapshot(ticket, include_token=False)

    @api.model
    def action_validate(self, ticket_id, session_token):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        lock = self._check_session(ticket, session_token)
        # Cycle counts may be confirmed with a Plan/Fact difference; the delta is part of the count result.
        ticket.sudo().write({"state": "done", "validate_date": fields.Datetime.now()})
        self._release_lock(lock)
        return self._snapshot(ticket, include_token=False)

    @api.model
    def action_cancel(self, ticket_id, session_token):
        ticket = self._ticket(ticket_id)
        self._lock_row(ticket)
        lock = self._check_session(ticket, session_token)
        ticket.sudo().write({"state": "cancelled", "cancel_date": fields.Datetime.now()})
        self._release_lock(lock)
        return self._snapshot(ticket, include_token=False)

    @api.model
    def action_force_unlock(self, ticket_id, reason=""):
        if not self.env.user.has_group("pda_wms_builder_tv02.group_tv02_supervisor") and not self.env.user.has_group("base.group_system"):
            raise AccessError(_("Only a cycle count supervisor can release this lock."))
        ticket = self.browse(int(ticket_id)).exists()
        if not ticket:
            raise UserError(_("The count sheet no longer exists."))
        self._lock_row(ticket)
        lock = self._get_lock(ticket)
        if lock:
            self._release_lock(lock)
        return self._snapshot(ticket, include_token=False)

    def action_admin_unlock(self):
        self.ensure_one()
        self.action_force_unlock(self.id, _("Released from the supervisor form."))
        return True


class PdaTv02CountPlanLine(models.Model):
    _name = "pda.tv02.count.plan.line"
    _description = "TV-02 Cycle Count Plan"
    _order = "location_id, package_id, product_id, lot_id"

    ticket_id = fields.Many2one("pda.tv02.count.ticket", required=True, ondelete="cascade", index=True)
    location_id = fields.Many2one("stock.location", required=True, ondelete="restrict")
    package_id = fields.Many2one("stock.quant.package", ondelete="restrict")
    product_id = fields.Many2one("product.product", required=True, ondelete="restrict")
    lot_id = fields.Many2one("stock.lot", ondelete="restrict")
    quantity = fields.Float(required=True, digits="Product Unit of Measure")
    scope_key = fields.Char(compute="_compute_scope_key", store=True, index=True)

    @api.depends("location_id", "package_id", "product_id", "lot_id")
    def _compute_scope_key(self):
        for line in self:
            line.scope_key = "%s|%s|%s|%s" % (line.location_id.id or 0, line.package_id.id or 0,
                                               line.product_id.id or 0, line.lot_id.id or 0)

    _sql_constraints = [("tv02_count_plan_scope_unique", "unique(ticket_id, scope_key)", "Count plan scope must be unique.")]


class PdaTv02CountFactLine(models.Model):
    _name = "pda.tv02.count.fact.line"
    _description = "TV-02 Cycle Count Fact"
    _order = "location_id, package_id, product_id, lot_id"

    ticket_id = fields.Many2one("pda.tv02.count.ticket", required=True, ondelete="cascade", index=True)
    location_id = fields.Many2one("stock.location", required=True, ondelete="restrict")
    package_id = fields.Many2one("stock.quant.package", ondelete="restrict")
    product_id = fields.Many2one("product.product", required=True, ondelete="restrict")
    lot_id = fields.Many2one("stock.lot", ondelete="restrict")
    quantity = fields.Float(required=True, digits="Product Unit of Measure")
    scope_key = fields.Char(compute="_compute_scope_key", store=True, index=True)

    @api.depends("location_id", "package_id", "product_id", "lot_id")
    def _compute_scope_key(self):
        for line in self:
            line.scope_key = "%s|%s|%s|%s" % (line.location_id.id or 0, line.package_id.id or 0,
                                               line.product_id.id or 0, line.lot_id.id or 0)

    _sql_constraints = [("tv02_count_fact_scope_unique", "unique(ticket_id, scope_key)", "Count fact scope must be unique.")]


class PdaTv02CountLock(models.Model):
    _name = "pda.tv02.count.lock"
    _description = "TV-02 Cycle Count Lock"

    ticket_id = fields.Many2one("pda.tv02.count.ticket", required=True, ondelete="cascade", index=True)
    user_id = fields.Many2one("res.users", ondelete="set null")
    token = fields.Char(default="")
    generation = fields.Integer(default=0)
    active = fields.Boolean(default=False, index=True)
    acquired_at = fields.Datetime()

    _sql_constraints = [("tv02_count_lock_ticket_unique", "unique(ticket_id)", "Only one lock row may exist per count sheet.")]


class PdaTv02CountRequest(models.Model):
    _name = "pda.tv02.count.request"
    _description = "TV-02 Cycle Count Idempotency Request"

    ticket_id = fields.Many2one("pda.tv02.count.ticket", required=True, ondelete="cascade", index=True)
    request_key = fields.Char(required=True)
    payload_hash = fields.Char(required=True)

    _sql_constraints = [("tv02_count_request_unique", "unique(ticket_id, request_key)", "Count request keys must be unique.")]
