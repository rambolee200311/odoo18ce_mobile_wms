import hashlib
import uuid

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderScriptAsset(models.Model):
    _name = 'pda.wms.builder.script.asset'
    _description = 'PDA Builder Trusted Script Asset'
    _order = 'name, id'

    # 只读必填稳定键需要在 New 表单阶段生成默认值。
    stable_key = fields.Char(
        required=True, readonly=True,
        default=lambda self: 'js_' + uuid.uuid4().hex,
        copy=False, index=True,
    )
    name = fields.Char(required=True, translate=True)
    script_type = fields.Selection([
        ('inline', 'Inline script'),
        ('library', 'Reusable library'),
    ], required=True, default='library')
    purpose = fields.Selection([
        ('validation', 'Validation'),
        ('transformation', 'Data transformation'),
        ('event', 'Event handler'),
    ], required=True, default='transformation')
    code = fields.Text(required=True, groups='pda_wms_builder.group_pda_builder_script_author')
    input_schema = fields.Json(default=dict)
    output_schema = fields.Json(default=dict)
    revision = fields.Integer(default=1, readonly=True, copy=False)
    review_state = fields.Selection([
        ('draft', 'Draft'), ('approved', 'Approved'), ('rejected', 'Rejected'),
    ], required=True, default='draft', readonly=True, copy=False)
    timeout_ms = fields.Integer(default=1000)
    checksum = fields.Char(readonly=True, index=True)
    author_id = fields.Many2one('res.users', required=True, default=lambda self: self.env.user, readonly=True)
    reviewer_id = fields.Many2one('res.users', readonly=True, copy=False)
    reference_index_ids = fields.One2many(
        'pda.wms.builder.reference.index', 'script_asset_id',
        string='Configuration References', readonly=True, copy=False,
    )

    _sql_constraints = [
        ('script_key_unique', 'unique(stable_key)', 'Script keys must be unique.'),
        ('script_revision_positive', 'check(revision > 0)', 'Script revisions must be positive.'),
        ('script_timeout_range', 'check(timeout_ms between 10 and 30000)',
         'Script timeout must be between 10 and 30000 milliseconds.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        self._check_script_author()
        prepared = []
        for vals in vals_list:
            vals = dict(vals)
            vals.setdefault('stable_key', 'js_' + uuid.uuid4().hex)
            vals['author_id'] = self.env.uid
            vals['reviewer_id'] = False
            vals['checksum'] = hashlib.sha256((vals.get('code') or '').encode('utf-8')).hexdigest()
            if vals.get('review_state') not in (None, 'draft') or vals.get('revision', 1) != 1:
                raise AccessError(_('Script review state and revision are managed by the platform.'))
            prepared.append(vals)
        records = super().create(prepared)
        for record in records:
            record._append_script_audit('script_create')
        return records

    def write(self, vals):
        self._check_script_author()
        protected = {'stable_key', 'revision', 'review_state', 'reviewer_id', 'checksum'}
        if protected.intersection(vals):
            raise AccessError(_('Script identity, revision and review fields are managed by the platform.'))
        code_changed = 'code' in vals
        values = dict(vals)
        if code_changed:
            values.update({
                'revision': max(self.mapped('revision') or [0]) + 1,
                'review_state': 'draft',
                'reviewer_id': False,
                'checksum': hashlib.sha256((vals.get('code') or '').encode('utf-8')).hexdigest(),
            })
        result = super().write(values)
        for record in self:
            record._append_script_audit('script_revision' if code_changed else 'script_update')
        return result

    def unlink(self):
        self._check_script_author()
        raise AccessError(_('Script assets are deactivated or superseded instead of deleted.'))

    def action_copy_script(self):
        self.ensure_one()
        self._check_script_author()
        copied = self.copy({
            'stable_key': 'js_' + uuid.uuid4().hex,
            'name': _('%s (Copy)') % self.name,
            'revision': 1,
            'review_state': 'draft',
            'reviewer_id': False,
        })
        return {'type': 'ir.actions.act_window', 'res_model': self._name,
                'res_id': copied.id, 'view_mode': 'form', 'target': 'current'}

    def action_mark_reviewed(self):
        self.ensure_one()
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_script_reviewer'):
            raise AccessError(_('You are not allowed to review scripts.'))
        approved = self.env.context.get('approved') is True
        super(PdaWmsBuilderScriptAsset, self).write({
            'review_state': 'approved' if approved else 'rejected',
            'reviewer_id': self.env.uid,
        })
        self._append_script_audit('script_review_approved' if approved else 'script_review_rejected')
        return True

    @api.constrains('code', 'input_schema', 'output_schema', 'timeout_ms')
    def _check_script_contract(self):
        for script in self:
            if len((script.code or '').encode('utf-8')) > 200_000:
                raise ValidationError(_('Script source must not exceed 200 KB.'))
            if not 10 <= script.timeout_ms <= 30_000:
                raise ValidationError(_('Script timeout must be between 10 and 30000 milliseconds.'))
            self.env['pda.wms.builder.application']._canonical_json(script.input_schema or {})
            self.env['pda.wms.builder.application']._canonical_json(script.output_schema or {})

    def _check_script_author(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_script_author'):
            raise AccessError(_('You are not allowed to manage script assets.'))

    def _append_script_audit(self, event_type):
        self.ensure_one()
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            script_asset=self,
            event_type=event_type,
            result='success',
            actor_id=self.env.uid,
        )
