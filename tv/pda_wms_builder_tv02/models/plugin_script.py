import re

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, ValidationError


class PdaTv02JsPlugin(models.Model):
    _name = "pda.tv02.js.plugin"
    _description = "TV-02 Sandboxed JavaScript Plugin"
    _order = "category, key"

    name = fields.Char(required=True)
    key = fields.Char(required=True, index=True)
    category = fields.Selection([("validator", "Validator"), ("transform", "Data transform")], required=True)
    code = fields.Text(required=True)
    metadata = fields.Json(default=dict)
    timeout_ms = fields.Integer(default=100, required=True)
    max_source_size = 10000
    active = fields.Boolean(default=True)

    _sql_constraints = [("tv02_script_key_unique", "unique(key)", "TV-02 JavaScript plugin keys must be unique.")]

    @api.constrains("key", "code", "timeout_ms", "category")
    def _check_plugin(self):
        for plugin in self:
            if not re.fullmatch(r"[a-z][a-z0-9_.-]{1,79}", plugin.key or ""):
                raise ValidationError(_("Plugin keys must be lowercase identifiers."))
            if not plugin.code or len(plugin.code) > self.max_source_size:
                raise ValidationError(_("JavaScript plugin source must contain 1 to 10000 characters."))
            if not 1 <= plugin.timeout_ms <= 1000:
                raise ValidationError(_("Sandbox timeout must be between 1 and 1000 milliseconds."))
            if plugin.category not in ("validator", "transform"):
                raise ValidationError(_("Only validation and pure data transforms are supported."))

    @api.model
    def action_get_bundle(self, plugin_keys):
        if not (self.env.user.has_group("pda_wms_builder_tv02.group_tv02_operator")
                or self.env.user.has_group("base.group_system")):
            raise AccessError(_("You are not allowed to read TV-02 plugins."))
        if not isinstance(plugin_keys, list) or not plugin_keys or len(plugin_keys) > 30:
            raise ValidationError(_("Plugin bundle request must contain 1 to 30 keys."))
        plugins = self.search([("key", "in", plugin_keys), ("active", "=", True)])
        if set(plugins.mapped("key")) != set(plugin_keys):
            raise ValidationError(_("One or more requested JavaScript plugins are not registered."))
        return {
            plugin.key: {
                "key": plugin.key, "category": plugin.category, "code": plugin.code,
                "metadata": plugin.metadata, "timeout_ms": plugin.timeout_ms,
            }
            for plugin in plugins
        }
