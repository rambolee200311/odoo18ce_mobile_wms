import uuid

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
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
    trusted_method_id = fields.Many2one(
        'pda.wms.builder.trusted.method', ondelete='restrict', index=True,
        help='A separately reviewed server-side business method. Runtime configuration cannot create trust.',
    )
    invocation_style = fields.Selection([
        ('model', 'Model method'),
        ('recordset', 'Recordset method'),
    ], required=True, default='model')
    args_schema = fields.Json(default=list)
    kwargs_schema = fields.Json(default=lambda self: {
        'type': 'object', 'properties': {}, 'additionalProperties': False,
    })
    record_ids_schema = fields.Json(default=lambda self: {
        'type': 'array', 'items': {'type': 'integer', 'minimum': 1},
        'uniqueItems': True, 'maxItems': 1000,
    })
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
        'model_id', 'method_name', 'trusted_method_id', 'invocation_style', 'args_schema', 'kwargs_schema',
        'record_ids_schema', 'result_description', 'result_schema',
    }

    @api.model_create_multi
    def create(self, vals_list):
        self._check_builder_admin()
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
        self._check_builder_admin()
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
        self._check_builder_admin()
        raise AccessError(_('ORM Actions are deactivated instead of deleted so references remain auditable.'))

    def copy(self, default=None):
        self.ensure_one()
        self._check_builder_admin()
        default = dict(default or {})
        default.update({
            'stable_key': 'orm_' + uuid.uuid4().hex,
            'name': _('%s (Copy)') % self.name,
            'active': False,
            'contract_revision': 1,
        })
        return super().copy(default)

    def action_open_test(self):
        self.ensure_one()
        self._check_builder_admin()
        self.check_access('read')
        wizard = self.env['pda.wms.builder.action.test.wizard'].create({
            'action_definition_id': self.id,
        })
        return {
            'type': 'ir.actions.act_window',
            'name': _('Test ORM Action'),
            'res_model': wizard._name,
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

    @api.onchange('trusted_method_id')
    def _onchange_trusted_method_id(self):
        for action in self:
            if action.trusted_method_id:
                action.model_id = action.trusted_method_id.model_id
                action.method_name = action.trusted_method_id.method_name
                action.invocation_style = action.trusted_method_id.invocation_style

    @api.constrains('model_id', 'method_name', 'trusted_method_id', 'invocation_style',
                    'args_schema', 'kwargs_schema',
                    'record_ids_schema', 'result_schema', 'active')
    def _check_action_definition(self):
        for action in self:
            if not action.method_name or action.method_name.startswith('_'):
                raise ValidationError(_('Only public ORM method names can be configured.'))
            trust = action.trusted_method_id
            if action.active and (not trust or not trust.active):
                raise ValidationError(_('An active Action requires an active trusted business method entry.'))
            if trust and (action.model_id != trust.model_id or action.method_name != trust.method_name
                          or action.invocation_style != trust.invocation_style):
                raise ValidationError(_('The Action target must match its trusted business method entry.'))
            if action.active:
                action._validate_contract_schemas()

    def _validate_contract_schemas(self):
        self.ensure_one()
        for field_name in ('args_schema', 'kwargs_schema', 'record_ids_schema', 'result_schema'):
            value = self[field_name]
            self.env['pda.wms.builder.application']._canonical_json(value)
        args_schema = self.args_schema
        if isinstance(args_schema, list):
            optional_seen = False
            for parameter in args_schema:
                if not isinstance(parameter, dict) or not isinstance(parameter.get('name'), str) or not parameter['name']:
                    raise ValidationError(_('Positional argument metadata requires a name and JSON type.'))
                if parameter.get('type') not in {'string', 'number', 'integer', 'boolean', 'array', 'object', 'null'}:
                    raise ValidationError(_('A positional argument has an unsupported JSON type.'))
                if not parameter.get('required', True):
                    optional_seen = True
                elif optional_seen:
                    raise ValidationError(_('Required positional arguments cannot follow optional arguments.'))
        elif isinstance(args_schema, dict):
            self._check_json_schema(args_schema, 'array')
        else:
            raise ValidationError(_('The args contract must be an array of parameter metadata or an array schema.'))
        self._check_json_schema(self.kwargs_schema, 'object')
        self._check_json_schema(self.record_ids_schema, 'array')
        self._check_json_schema(self.result_schema, None, require_type=True)

    @api.model
    def _check_json_schema(self, schema, expected_type, require_type=False):
        if not isinstance(schema, dict):
            raise ValidationError(_('Action call contracts must use JSON Schema objects.'))
        if require_type and 'type' not in schema:
            raise ValidationError(_('The Action result contract must declare a JSON type.'))
        declared = schema.get('type')
        declared_types = declared if isinstance(declared, list) else [declared]
        if expected_type and declared and expected_type not in declared_types:
            raise ValidationError(_('An Action call contract declares the wrong JSON root type.'))
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as error:
            raise ValidationError(_('An Action JSON Schema is invalid.')) from error

    @api.model
    def _validate_payload(self, schema, value, contract_name):
        """Apply the stored argument contract without accepting Python-only values."""
        if contract_name == 'args' and isinstance(schema, list):
            if not isinstance(value, list):
                raise ValidationError(_('Action positional arguments must be a JSON array.'))
            required_count = sum(1 for item in schema if item.get('required', True))
            if len(value) < required_count or len(value) > len(schema):
                raise ValidationError(_('Action positional arguments do not match the configured contract.'))
            for parameter, item in zip(schema, value):
                self._validate_parameter_value(parameter, item)
            return
        try:
            Draft202012Validator(schema).validate(value)
        except Exception as error:
            raise ValidationError(_('Action %(name)s do not match the configured contract.', name=contract_name)) from error

    @api.model
    def _validate_parameter_value(self, parameter, value):
        expected = parameter.get('type')
        matches = {
            'string': lambda item: isinstance(item, str),
            'number': lambda item: isinstance(item, (int, float)) and not isinstance(item, bool),
            'integer': lambda item: isinstance(item, int) and not isinstance(item, bool),
            'boolean': lambda item: isinstance(item, bool),
            'array': lambda item: isinstance(item, list),
            'object': lambda item: isinstance(item, dict),
            'null': lambda item: item is None,
        }
        if expected in matches and not matches[expected](value):
            raise ValidationError(_('An Action positional argument has the wrong JSON type.'))
        if 'enum' in parameter and value not in parameter['enum']:
            raise ValidationError(_('An Action positional argument is outside its configured choices.'))

    def _check_builder_admin(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
            raise AccessError(_('Only a PDA Builder Administrator may manage ORM Actions.'))

    def _append_action_audit(self, event_type):
        self.ensure_one()
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            action_definition=self,
            event_type=event_type,
            result='success',
            actor_id=self.env.uid,
        )
