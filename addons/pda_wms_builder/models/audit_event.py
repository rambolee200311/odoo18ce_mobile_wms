import uuid

from odoo import api, fields, models, _
from odoo.exceptions import AccessError


class PdaWmsBuilderAuditEvent(models.Model):
    _name = 'pda.wms.builder.audit.event'
    _description = 'PDA Builder Audit Event'
    _order = 'create_date desc, id desc'

    unique_key = fields.Char(required=True, readonly=True, index=True)
    event_type = fields.Char(required=True, readonly=True, index=True)
    result = fields.Selection([
        ('success', 'Success'), ('failure', 'Failure'),
    ], required=True, readonly=True, default='success')
    actor_id = fields.Many2one('res.users', required=True, readonly=True, ondelete='restrict')
    application_id = fields.Many2one(
        'pda.wms.builder.application', readonly=True, ondelete='set null', index=True,
    )
    action_definition_id = fields.Many2one(
        'pda.wms.builder.action.definition', readonly=True, ondelete='set null', index=True,
    )
    script_asset_id = fields.Many2one(
        'pda.wms.builder.script.asset', readonly=True, ondelete='set null', index=True,
    )
    from_version_id = fields.Many2one(
        'pda.wms.builder.application.version', readonly=True, ondelete='set null',
    )
    to_version_id = fields.Many2one(
        'pda.wms.builder.application.version', readonly=True, ondelete='set null',
    )
    from_revision = fields.Integer(readonly=True)
    to_revision = fields.Integer(readonly=True)
    environment = fields.Selection([
        ('unknown', 'Unknown'), ('test', 'Test'), ('production', 'Production'),
    ], required=True, readonly=True, default='unknown')
    safe_message = fields.Char(readonly=True)
    occurred_at = fields.Datetime(required=True, readonly=True, default=fields.Datetime.now, index=True)

    _sql_constraints = [
        ('audit_unique_key', 'unique(unique_key)', 'Audit event keys must be unique.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(_('Audit events can only be written by platform services.'))

    @api.model
    def _append_event(self, **values):
        # 审计只保存脱敏摘要和稳定引用，不存脚本正文、凭证、令牌或业务 payload。
        actor_id = values.pop('actor_id', self.env.uid)
        values.setdefault('unique_key', 'event_' + uuid.uuid4().hex)
        for source_name, field_name in (
            ('application', 'application_id'),
            ('action_definition', 'action_definition_id'),
            ('script_asset', 'script_asset_id'),
        ):
            record = values.pop(source_name, False)
            values[field_name] = record.id if record else False
        from_version = values.pop('from_version', False)
        to_version = values.pop('to_version', False)
        safe_message = values.pop('safe_message', False)
        vals = dict(values)
        vals.update({
            'actor_id': actor_id,
            'from_version_id': from_version.id if from_version else False,
            'to_version_id': to_version.id if to_version else False,
            'safe_message': safe_message[:256] if safe_message else False,
            'occurred_at': fields.Datetime.now(),
        })
        return super(PdaWmsBuilderAuditEvent, self.sudo()).create(vals)

    def write(self, vals):
        raise AccessError(_('Audit events are immutable.'))

    def unlink(self):
        raise AccessError(_('Audit events are retained for audit.'))
