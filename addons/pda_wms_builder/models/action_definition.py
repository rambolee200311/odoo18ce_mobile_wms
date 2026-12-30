import uuid

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderActionDefinition(models.Model):
    _name = 'pda.wms.builder.action.definition'
    _description = 'PDA Builder ORM Action Definition'
    _order = 'name, id'

    # 表单新建时提供只读键，Create 服务仍保留后端兜底生成逻辑。
    stable_key = fields.Char(
        required=True, readonly=True,
        default=lambda self: 'orm_' + uuid.uuid4().hex,
        copy=False, index=True,
    )
    name = fields.Char(required=True, translate=True)
    description = fields.Text(translate=True)
    active = fields.Boolean(default=True, index=True)
    # 必填 ir.model 外键仅支持 restrict/cascade；模型卸载时一并清除动作定义。
    model_id = fields.Many2one('ir.model', required=True, ondelete='cascade')
    method_name = fields.Char(required=True)
    invocation_style = fields.Selection([
        ('model', 'Model method'),
        ('recordset', 'Recordset method'),
    ], required=True, default='model')
    authorized_group_ids = fields.Many2many(
        'res.groups', 'pda_builder_action_group_rel', 'action_id', 'group_id',
        string='Authorized Groups',
    )
    allowed_company_ids = fields.Many2many(
        'res.company', 'pda_builder_action_company_rel', 'action_id', 'company_id',
        string='Allowed Companies',
    )
    args_schema = fields.Json(default=list)
    kwargs_schema = fields.Json(default=dict)
    record_ids_schema = fields.Json(default=dict)
    result_description = fields.Text()
    result_schema = fields.Json(default=dict)
    contract_revision = fields.Integer(default=1, readonly=True, copy=False)
    reference_index_ids = fields.One2many(
        'pda.wms.builder.reference.index', 'action_definition_id',
        string='Configuration References', readonly=True, copy=False,
    )

    _sql_constraints = [
        ('action_key_unique', 'unique(stable_key)', 'Action keys must be unique.'),
        ('action_revision_positive', 'check(contract_revision > 0)',
         'Action contract revisions must be positive.'),
    ]

    _CONTRACT_FIELDS = {
        'model_id', 'method_name', 'invocation_style', 'authorized_group_ids',
        'allowed_company_ids', 'args_schema', 'kwargs_schema',
        'record_ids_schema', 'result_description', 'result_schema',
    }

    @api.model_create_multi
    def create(self, vals_list):
        self._check_action_manager()
        prepared = []
        for vals in vals_list:
            vals = dict(vals)
            vals.setdefault('stable_key', 'orm_' + uuid.uuid4().hex)
            if vals.get('contract_revision', 1) != 1:
                raise AccessError(_('Action contract revisions are managed by the platform.'))
            prepared.append(vals)
        records = super().create(prepared)
        for record in records:
            record._append_action_audit('orm_action_create')
        return records

    def write(self, vals):
        self._check_action_manager()
        if 'stable_key' in vals or 'contract_revision' in vals:
            raise AccessError(_('Action keys and contract revisions are managed by the platform.'))
        changed_contract = bool(self._CONTRACT_FIELDS.intersection(vals))
        result = super().write(vals)
        for record in self:
            if changed_contract:
                # Call contract revisions forward; published references never freeze live access policy.
                super(PdaWmsBuilderActionDefinition, record).write({
                    'contract_revision': record.contract_revision + 1,
                })
            record._append_action_audit(
                'orm_action_contract_change' if changed_contract else 'orm_action_update'
            )
        return result

    def unlink(self):
        self._check_action_manager()
        raise AccessError(_('ORM Actions are deactivated instead of deleted so references remain auditable.'))

    def copy(self, default=None):
        self.ensure_one()
        self._check_action_manager()
        default = dict(default or {})
        default.update({
            'stable_key': 'orm_' + uuid.uuid4().hex,
            'name': _('%s (Copy)') % self.name,
            'active': False,
            'contract_revision': 1,
        })
        return super().copy(default)

    @api.constrains('model_id', 'method_name', 'args_schema', 'kwargs_schema', 'record_ids_schema', 'result_schema')
    def _check_action_definition(self):
        for action in self:
            if not action.method_name or action.method_name.startswith('_'):
                raise ValidationError(_('Only public ORM method names can be configured.'))
            for field_name in ('args_schema', 'kwargs_schema', 'record_ids_schema', 'result_schema'):
                self.env['pda.wms.builder.application']._canonical_json(action[field_name] or {})

    def _check_action_manager(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_action_manager'):
            raise AccessError(_('You are not allowed to manage ORM Actions.'))

    def _append_action_audit(self, event_type):
        self.ensure_one()
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            action_definition=self,
            event_type=event_type,
            result='success',
            actor_id=self.env.uid,
        )
