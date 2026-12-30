from odoo import _, api, models
from odoo.exceptions import AccessError


class PdaTv02ExtensionRuntimeService(models.AbstractModel):
    _inherit = "pda.runtime.service"

    @api.model
    def get_page_definition(self, page_key):
        if page_key == "tv02_cycle_count":
            if not (self.env.user.has_group("pda_wms_builder_tv02.group_tv02_operator")
                    or self.env.user.has_group("base.group_system")):
                raise AccessError(_("You are not allowed to open this cycle count page."))
            page = self.env["pda.tv02.page"].sudo().search([
                ("key", "=", page_key), ("published", "=", True),
            ], limit=1)
            if not page:
                raise AccessError(_("The cycle count page is not published."))
            return page.definition
        return super().get_page_definition(page_key)
