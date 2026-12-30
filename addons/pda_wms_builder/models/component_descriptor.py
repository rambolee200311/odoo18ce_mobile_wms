from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PdaBuilderComponentDescriptor(models.Model):
    _name = 'pda.wms.builder.component.descriptor'
    _description = 'Trusted PDA Runtime Component Descriptor'
    _order = 'key, version'

    key = fields.Char(required=True, index=True)
    version = fields.Char(required=True)
    registry_key = fields.Char(required=True)
    descriptor_json = fields.Json(required=True, default=dict)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('key_version_unique', 'unique(key, version)',
         'A component key and version must be unique.'),
    ]

    @api.constrains('key', 'version', 'registry_key', 'descriptor_json')
    def _check_descriptor(self):
        for descriptor in self:
            if not descriptor.key or not descriptor.version or not descriptor.registry_key:
                raise ValidationError(_('A component descriptor requires a key, version and registry key.'))
            if not isinstance(descriptor.descriptor_json, dict):
                raise ValidationError(_('Component descriptor metadata must be a JSON object.'))
            schema = descriptor.descriptor_json.get('props', {})
            if not isinstance(schema, dict):
                raise ValidationError(_('Component props metadata must be a JSON object.'))

    def export_contract(self):
        """Return the one trusted descriptor representation shared with OWL."""
        self.ensure_one()
        return {
            'key': self.key,
            'version': self.version,
            'registry_key': self.registry_key,
            'descriptor': self.descriptor_json or {},
        }
