import json
from pathlib import Path

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class PdaRuntimeService(models.AbstractModel):
    _name = "pda.runtime.service"
    _description = "PDA Runtime Page Definition Service"

    @api.model
    def get_page_definition(self, page_key):
        if page_key not in {"package_lookup", "product_lookup"}:
            raise AccessError("This PDA page is not published.")
        page_path = Path(__file__).resolve().parents[1] / "data" / "pages" / (page_key + ".json")
        try:
            with page_path.open(encoding="utf-8") as page_file:
                return json.load(page_file)
        except (OSError, json.JSONDecodeError) as error:
            raise UserError("The PDA page definition is unavailable or invalid.") from error


class PdaRuntimeDemoScan(models.Model):
    _name = "pda.runtime.demo.scan"
    _description = "PDA Runtime Controlled Write Probe"
    _order = "create_date desc, id desc"

    product_id = fields.Many2one("product.product", required=True, ondelete="restrict")
    barcode = fields.Char(required=True, index=True)
    quantity = fields.Float(required=True)
    reviewed = fields.Boolean(default=False)

    @api.model
    def action_record_scan(self, product_id, barcode, quantity):
        product = self.env["product.product"].browse(int(product_id)).exists()
        if not product:
            raise UserError("The scanned product no longer exists.")
        if not barcode or len(barcode) > 128 or quantity <= 0 or quantity > 100000:
            raise UserError("Enter a valid barcode and quantity between 0 and 100000.")
        return self.create({"product_id": product.id, "barcode": barcode, "quantity": quantity}).read(
            ["id", "product_id", "barcode", "quantity", "reviewed"]
        )[0]

    def action_mark_reviewed(self):
        self.write({"reviewed": True})
        return {"ids": self.ids, "reviewed": True}
