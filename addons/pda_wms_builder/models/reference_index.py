from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderReferenceIndex(models.Model):
    _name = 'pda.wms.builder.reference.index'
    _description = 'PDA Builder Derived Reference Index'
    _order = 'application_id, source_kind, target_kind, target_key'

    application_id = fields.Many2one(
        'pda.wms.builder.application', required=True, index=True, ondelete='cascade',
    )
    source_kind = fields.Selection([
        ('draft', 'Draft'), ('published', 'Published'),
    ], required=True, index=True)
    source_key = fields.Char(required=True, index=True)
    source_revision = fields.Integer(required=True)
    source_checksum = fields.Char(required=True)
    target_kind = fields.Char(required=True, index=True)
    target_key = fields.Char(required=True, index=True)
    target_revision = fields.Char()
    path = fields.Char(required=True, default='$')
    action_definition_id = fields.Many2one(
        'pda.wms.builder.action.definition', ondelete='cascade', index=True,
    )
    script_asset_id = fields.Many2one(
        'pda.wms.builder.script.asset', ondelete='cascade', index=True,
    )

    _sql_constraints = [
        ('reference_tuple_unique',
         'unique(application_id, source_kind, source_key, target_kind, target_key, path)',
         'A configuration reference can only be indexed once.'),
        ('source_revision_nonnegative', 'check(source_revision >= 0)',
         'Reference source revisions cannot be negative.'),
        ('one_target_relation',
         'check(not (action_definition_id is not null and script_asset_id is not null))',
         'A reference entry can target only one database-managed asset.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(_('Reference indexes are derived and can only be rebuilt by the platform.'))

    @api.model
    def _replace_for_source(self, application, source_kind, source_key,
                            source_revision, source_checksum, references):
        """Replace the cache from validator output; JSON remains authoritative."""
        if source_kind not in ('draft', 'published'):
            raise ValidationError(_('Unknown reference source kind.'))
        if not isinstance(references, list):
            raise ValidationError(_('The shared validator must return a reference list.'))
        domain = [
            ('application_id', '=', application.id), ('source_kind', '=', source_kind),
            ('source_key', '=', source_key),
        ]
        old_rows = super(PdaWmsBuilderReferenceIndex, self).search(domain)
        super(PdaWmsBuilderReferenceIndex, old_rows).unlink()
        values = []
        seen = set()
        for reference in references:
            if not isinstance(reference, dict):
                raise ValidationError(_('The shared validator returned an invalid reference.'))
            kind, key = reference.get('kind'), reference.get('key')
            if not isinstance(kind, str) or not kind or not isinstance(key, str) or not key:
                raise ValidationError(_('The shared validator returned an invalid reference key.'))
            path = reference.get('path') or '$'
            if not isinstance(path, str):
                raise ValidationError(_('The shared validator returned an invalid reference path.'))
            tuple_key = (kind, key, path)
            if tuple_key in seen:
                continue
            seen.add(tuple_key)
            row = {
                'application_id': application.id,
                'source_kind': source_kind,
                'source_key': source_key,
                'source_revision': source_revision,
                'source_checksum': source_checksum,
                'target_kind': kind,
                'target_key': key,
                'target_revision': str(reference.get('revision') or ''),
                'path': path,
            }
            if kind == 'action':
                action = self.env['pda.wms.builder.action.definition'].sudo().search(
                    [('stable_key', '=', key)], limit=1,
                )
                row['action_definition_id'] = action.id or False
            elif kind == 'script':
                script = self.env['pda.wms.builder.script.asset'].sudo().search(
                    [('stable_key', '=', key)], limit=1,
                )
                row['script_asset_id'] = script.id or False
            values.append(row)
        if values:
            return super(PdaWmsBuilderReferenceIndex, self).create(values)
        return self.browse()

    def write(self, vals):
        raise AccessError(_('Reference indexes are derived and read-only.'))

    def unlink(self):
        raise AccessError(_('Reference indexes are rebuilt from the source definition.'))

    @api.model
    def _clear_source(self, application, source_kind, source_key):
        domain = [
            ('application_id', '=', application.id), ('source_kind', '=', source_kind),
            ('source_key', '=', source_key),
        ]
        old_rows = super(PdaWmsBuilderReferenceIndex, self).search(domain)
        return super(PdaWmsBuilderReferenceIndex, old_rows).unlink()
