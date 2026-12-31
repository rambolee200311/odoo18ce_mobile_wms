import inspect

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError


class PdaWmsBuilderTrustedMethod(models.Model):
    _name = 'pda.wms.builder.trusted.method'
    _description = 'PDA Builder Trusted Business Method'
    _order = 'model_id, method_name'

    name = fields.Char(required=True, translate=True)
    active = fields.Boolean(default=True, index=True)
    # Odoo 的 ir.model 元模型只支持 set null/cascade 删除策略。
    model_id = fields.Many2one('ir.model', required=True, ondelete='cascade')
    method_name = fields.Char(required=True)
    invocation_style = fields.Selection([
        ('model', 'Model method'),
        ('recordset', 'Recordset method'),
    ], required=True, default='model')
    access_mode = fields.Selection([
        ('read', 'Read business records'),
        ('write', 'Write business records'),
    ], required=True, default='read')
    implementation_module = fields.Char(required=True, readonly=True, copy=False)
    rationale = fields.Text(required=True)
    transactional_only = fields.Boolean(
        required=True, default=True,
        help='Only ORM transactional effects are permitted; do not register external side-effect methods.',
    )
    test_safe = fields.Boolean(
        default=False,
        help='The method may be exercised from the administrator Action Test entry inside a rollback savepoint.',
    )
    action_ids = fields.One2many(
        'pda.wms.builder.action.definition', 'trusted_method_id', readonly=True,
    )

    _sql_constraints = [
        ('trusted_method_unique', 'unique(model_id, method_name, invocation_style)',
         'A model method invocation style can only be trusted once.'),
    ]

    @api.model
    def _implementation_details(self, model_name, method_name):
        """Resolve the trusted Python source, not just an arbitrary public attribute."""
        if not isinstance(model_name, str):
            raise ValidationError(_('Select an installed Odoo model.'))
        if not isinstance(method_name, str) or not method_name or method_name.startswith('_'):
            raise ValidationError(_('Select an available public business method.'))
        if method_name in {'create', 'write', 'unlink', 'copy', 'sudo', 'with_user',
                           'with_env', 'with_context', 'browse', 'search', 'search_read',
                           'read', 'check_access', 'flush_model', 'invalidate_model'}:
            raise ValidationError(_('Generic ORM and environment-management methods cannot be trusted as business Actions.'))
        try:
            model = self.env[model_name]
        except KeyError as error:
            raise ValidationError(_('Select an installed Odoo model.')) from error
        method = getattr(model, method_name, None)
        if not callable(method):
            raise ValidationError(_('The selected business method is not callable.'))
        function = getattr(method, '__func__', method)
        function = inspect.unwrap(function)
        module_name = getattr(function, '__module__', '')
        prefix = 'odoo.addons.'
        if not module_name.startswith(prefix):
            raise ValidationError(_('Trusted methods must come from installed Odoo addon code.'))
        addon_name = module_name[len(prefix):].split('.', 1)[0]
        addon = self.env['ir.module.module'].sudo().search([
            ('name', '=', addon_name), ('state', '=', 'installed'),
        ], limit=1)
        if not addon:
            raise ValidationError(_('The method implementation must belong to an installed server addon.'))
        return addon_name

    @api.model_create_multi
    def create(self, vals_list):
        self._check_trusted_method_admin()
        prepared = []
        for source_vals in vals_list:
            vals = dict(source_vals)
            model = self.env['ir.model'].browse(vals.get('model_id')).exists()
            if not model:
                raise ValidationError(_('A trusted method must point to an installed Odoo model.'))
            vals['implementation_module'] = self._implementation_details(
                model.model, vals.get('method_name'),
            )
            if vals.get('transactional_only', True) is not True:
                raise ValidationError(_('PDA Builder Actions only trust ORM-transactional business methods.'))
            if not vals.get('rationale'):
                raise ValidationError(_('Document why this business method is trusted.'))
            prepared.append(vals)
        records = super().create(prepared)
        for record in records:
            record._append_trust_audit('trusted_method_registered')
        return records

    def write(self, vals):
        self._check_trusted_method_admin()
        protected = {'implementation_module'}
        if protected.intersection(vals):
            raise AccessError(_('Method implementation provenance is managed by the platform.'))
        result = True
        for record in self:
            record_vals = dict(vals)
            if {'model_id', 'method_name'} & vals.keys():
                model_id = record_vals.get('model_id', record.model_id.id)
                model = self.env['ir.model'].browse(model_id).exists()
                if not model:
                    raise ValidationError(_('A trusted method must point to an installed Odoo model.'))
                method_name = record_vals.get('method_name', record.method_name)
                # 同一 ORM write 内同步来源元数据，避免约束检查看到旧来源与新目标不匹配。
                record_vals['implementation_module'] = self._implementation_details(
                    model.model, method_name,
                )
            result = super(PdaWmsBuilderTrustedMethod, record).write(record_vals) and result
            record._append_trust_audit(
                'trusted_method_deactivated' if vals.get('active') is False
                else 'trusted_method_updated',
            )
        return result

    def unlink(self):
        self._check_trusted_method_admin()
        raise AccessError(_('Trusted method entries are archived so Action references remain auditable.'))

    @api.constrains('model_id', 'method_name', 'invocation_style', 'access_mode', 'implementation_module',
                    'transactional_only', 'rationale')
    def _check_current_implementation(self):
        for record in self:
            if not record.transactional_only or not record.rationale:
                raise ValidationError(_('Trusted business methods require a rationale and ORM-only transaction boundary.'))
            actual_module = self._implementation_details(record.model_id.model, record.method_name)
            if actual_module != record.implementation_module:
                raise ValidationError(_('The installed method implementation changed; review and re-register this trust entry.'))

    def _check_trusted_method_admin(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
            raise AccessError(_('Only a PDA Builder Administrator may register trusted business methods.'))

    def _append_trust_audit(self, event_type):
        self.ensure_one()
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            event_type=event_type,
            result='success',
            safe_message='%s.%s' % (self.model_id.model, self.method_name),
            actor_id=self.env.uid,
        )
