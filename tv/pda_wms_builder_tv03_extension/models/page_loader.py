import json
from pathlib import Path

from odoo import api, models, _
from odoo.exceptions import UserError, ValidationError


class Tv03PageLoader(models.AbstractModel):
    _name = "pda.tv03.page.loader"
    _description = "Load TV-03 JSON page definitions into the shared page store"

    @api.model
    def load_pages(self):
        root = Path(__file__).resolve().parents[1] / "data" / "pages"
        pages = self.env["pda.tv02.page"].sudo()
        result = []
        for key, filename in (
            ("tv03_inbound_separate", "inbound_separate.json"),
            ("tv03_inbound_composite", "inbound_composite.json"),
        ):
            try:
                definition = json.loads((root / filename).read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as error:
                raise UserError(_("TV-03 JSON page %s is missing or invalid.") % key) from error
            if definition.get("key") != key or not isinstance(definition.get("components"), list):
                raise ValidationError(_("TV-03 page %s has an invalid key or component list.") % key)
            page = pages.search([("key", "=", key)], limit=1)
            values = {"name": definition.get("title") or key, "definition": definition, "published": True}
            if page:
                if page.name != values["name"] or page.definition != definition or not page.published:
                    page.write({**values, "revision": page.revision + 1})
            else:
                page = pages.create({"key": key, **values})
            result.append({"key": key, "id": page.id, "revision": page.revision})
        return result

