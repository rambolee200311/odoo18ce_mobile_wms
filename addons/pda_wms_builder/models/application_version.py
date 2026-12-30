import hashlib
import json

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderApplicationVersion(models.Model):
    _name = 'pda.wms.builder.application.version'
    _description = 'PDA Builder Application Version'
    _order = 'application_id, version_number desc'

    application_id = fields.Many2one(
        'pda.wms.builder.application', required=True, index=True,
        ondelete='restrict',
    )
    version_number = fields.Integer(required=True, readonly=True)
    published_config_json = fields.Json(required=True, readonly=True)
    protocol_version = fields.Char(required=True, readonly=True)
    dependencies_json = fields.Json(default=dict, readonly=True)
    checksum = fields.Char(required=True, readonly=True, index=True)
    previous_version_id = fields.Many2one(
        'pda.wms.builder.application.version', readonly=True,
        ondelete='restrict',
    )
    author_id = fields.Many2one('res.users', required=True, readonly=True)
    published_at = fields.Datetime(required=True, readonly=True, default=fields.Datetime.now)

    _sql_constraints = [
        ('application_version_unique', 'unique(application_id, version_number)',
         'Application version numbers must be unique.'),
        ('version_positive', 'check(version_number > 0)',
         'Application version numbers must be positive.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(_('Application versions can only be created by the publish service.'))

    @api.model
    def _create_snapshot(self, vals):
        """Create an immutable copy of the validated whole-application JSON."""
        application = self.env['pda.wms.builder.application'].browse(vals.get('application_id')).exists()
        if not application:
            raise ValidationError(_('A published version must belong to an application.'))
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_configurator'):
            raise AccessError(_('You are not allowed to publish PDA Builder applications.'))
        config = vals.get('published_config_json')
        if not isinstance(config, dict):
            raise ValidationError(_('A published application snapshot must be a JSON object.'))
        canonical = application._canonical_json(config)
        expected = hashlib.sha256(canonical.encode('utf-8')).hexdigest()
        if vals.get('checksum') != expected:
            raise ValidationError(_('The published application snapshot checksum does not match.'))
        values = dict(vals, author_id=vals.get('author_id') or self.env.uid,
                      published_at=fields.Datetime.now())
        return super(PdaWmsBuilderApplicationVersion, self).create(values)

    def action_rollback_version(self):
        self.ensure_one()
        result = self.application_id.action_rollback(self.id)
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {
                'title': _('Application configuration restored'),
                'message': _('Application now points to version %(version)s.',
                             version=result['version_number']),
                'type': 'success', 'sticky': False,
            },
        }

    def write(self, vals):
        raise AccessError(_('Published application versions are immutable.'))

    def unlink(self):
        raise AccessError(_('Published application versions are retained for audit and rollback.'))

    @api.constrains('published_config_json', 'checksum')
    def _check_snapshot_checksum(self):
        for version in self:
            canonical = version.application_id._canonical_json(version.published_config_json)
            if hashlib.sha256(canonical.encode('utf-8')).hexdigest() != version.checksum:
                raise ValidationError(_('The published application snapshot checksum is invalid.'))
