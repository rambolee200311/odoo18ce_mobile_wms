import json
from pathlib import Path

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class PdaTv02Page(models.Model):
    _name = "pda.tv02.page"
    _description = "TV-02 Database Page Configuration"
    _order = "key"

    name = fields.Char(required=True)
    key = fields.Char(required=True, index=True)
    definition = fields.Json(required=True)
    published = fields.Boolean(default=False, index=True)
    revision = fields.Integer(default=1, required=True)

    _sql_constraints = [("tv02_page_key_unique", "unique(key)", "TV-02 page keys must be unique.")]

    @api.model
    def _load_default_json_pages(self):
        directory = Path(__file__).resolve().parents[1] / "data" / "pages"
        expected = {
            "tv02_pallet_operation": "pallet_operation.json",
            "tv02_nonpallet_operation": "nonpallet_operation.json",
        }
        output = {}
        for key, filename in expected.items():
            try:
                definition = json.loads((directory / filename).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise UserError(_("TV-02 page %s is missing or invalid.") % key) from error
            if definition.get("key") != key or not isinstance(definition.get("components"), list):
                raise ValidationError(_("The TV-02 page %s has an invalid key or component list.") % key)
            row = self.sudo().search([("key", "=", key)], limit=1)
            values = {"name": definition.get("title") or key, "definition": definition, "published": True}
            created = False
            if row:
                if row.definition != definition or not row.published or row.name != values["name"]:
                    row.write({**values, "revision": row.revision + 1})
            else:
                row = self.sudo().create({"key": key, **values})
                created = True
            output[key] = {"id": row.id, "revision": row.revision, "created": created}
        return output


class PdaTv02RuntimeService(models.AbstractModel):
    _inherit = "pda.runtime.service"

    @api.model
    def get_page_definition(self, page_key):
        if page_key in {"tv02_pallet_operation", "tv02_nonpallet_operation"}:
            if not (self.env.user.has_group("pda_wms_builder_tv02.group_tv02_operator")
                    or self.env.user.has_group("base.group_system")):
                raise AccessError(_("You are not allowed to open this TV-02 page."))
            page = self.env["pda.tv02.page"].sudo().search([("key", "=", page_key), ("published", "=", True)], limit=1)
            if not page:
                raise AccessError(_("This TV-02 page is not published."))
            return page.definition
        return super().get_page_definition(page_key)
