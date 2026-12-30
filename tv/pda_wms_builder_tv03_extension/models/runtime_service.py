from odoo import _, api, models
from odoo.exceptions import AccessError


class Tv03RuntimeService(models.AbstractModel):
    _inherit = "pda.runtime.service"

    @api.model
    def get_page_definition(self, page_key):
        if page_key in {"tv03_inbound_separate", "tv03_inbound_composite"}:
            if not (
                self.env.user.has_group("pda_wms_builder_tv02.group_tv02_operator")
                or self.env.user.has_group("base.group_system")
            ):
                raise AccessError(_("You are not allowed to open this TV-03 page."))
            page = self.env["pda.tv02.page"].sudo().search(
                [("key", "=", page_key), ("published", "=", True)], limit=1
            )
            if not page:
                raise AccessError(_("This TV-03 page is not published."))
            return page.definition
        return super().get_page_definition(page_key)

