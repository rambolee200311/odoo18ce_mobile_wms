from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class PdaBuilderPluginDescriptor(models.Model):
    _name = 'pda.wms.builder.plugin.descriptor'
    _description = 'Trusted PDA Runtime Plugin Descriptor'
    _order = 'kind, key, version'

    kind = fields.Selection([
        ('validator', 'Validator'), ('condition', 'Condition'),
        ('local_action', 'Local Action'), ('parser', 'Barcode Parser'),
        ('merge_strategy', 'Merge Strategy'), ('compare_strategy', 'Compare Strategy'),
        ('orm_action', 'ORM Action Contract'),
    ], required=True, index=True)
    key = fields.Char(required=True, index=True)
    version = fields.Char(required=True)
    registry_key = fields.Char(required=True)
    descriptor_json = fields.Json(required=True, default=dict)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('kind_key_version_unique', 'unique(kind, key, version)',
         'A plugin kind, key and version must be unique.'),
    ]

    @api.constrains('kind', 'key', 'version', 'registry_key', 'descriptor_json')
    def _check_descriptor(self):
        allowed_registry = {
            'validator': 'pda_runtime_validators',
            'condition': 'pda_runtime_conditions',
            'local_action': 'pda_runtime_local_actions',
            'parser': 'pda_runtime_parsers',
            'merge_strategy': 'pda_runtime_merge_strategies',
            'compare_strategy': 'pda_runtime_compare_strategies',
            'orm_action': 'pda_runtime_orm_action_descriptors',
        }
        for descriptor in self:
            metadata = descriptor.descriptor_json
            if not descriptor.key or not descriptor.version or not descriptor.registry_key:
                raise ValidationError(_('A plugin descriptor requires a key, version and registry key.'))
            if not isinstance(metadata, dict):
                raise ValidationError(_('Plugin metadata must be a JSON object.'))
            if metadata.get('registry') != allowed_registry.get(descriptor.kind):
                raise ValidationError(_('Plugin metadata registry does not match its plugin kind.'))
            if not isinstance(metadata.get('parameters', {}), dict):
                raise ValidationError(_('Plugin parameter metadata must be a JSON object.'))
            if not isinstance(metadata.get('apiVersion', ''), str) or not metadata.get('apiVersion'):
                raise ValidationError(_('Plugin API version is required.'))

    def export_contract(self):
        self.ensure_one()
        return {
            'kind': self.kind,
            'key': self.key,
            'version': self.version,
            'registry_key': self.registry_key,
            'descriptor': self.descriptor_json or {},
        }
