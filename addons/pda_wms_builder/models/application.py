import hashlib
import json
import uuid

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, UserError, ValidationError


class PdaWmsBuilderApplication(models.Model):
    _name = 'pda.wms.builder.application'
    _description = 'PDA Builder Application'
    _order = 'name, id'

    name = fields.Char(required=True, translate=True)
    # 表单新建时就生成只读稳定键，避免客户端必填校验拦截保存。
    stable_key = fields.Char(
        required=True, default=lambda self: 'app_' + uuid.uuid4().hex,
        copy=False, index=True,
    )
    active = fields.Boolean(default=True)
    owner_user_id = fields.Many2one(
        'res.users', required=True, default=lambda self: self.env.user,
        string='Configuration Owner', ondelete='restrict',
    )
    owner_partner_id = fields.Many2one(
        'res.partner', string='Application Owner', ondelete='restrict',
        help='Optional business owner label; this field does not grant business access.',
    )
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company,
        ondelete='restrict',
    )
    scope_model_id = fields.Many2one(
        # ir.model 是元模型，Odoo 不允许其关系使用 SQL RESTRICT 删除策略。
        'ir.model', string='Scope Model', ondelete='set null',
        help='Generic scope reference; it does not replace record access checks.',
    )
    scope_res_id = fields.Integer(string='Scope Record ID')
    allowed_user_ids = fields.Many2many(
        'res.users', 'pda_builder_application_user_rel', 'application_id', 'user_id',
        string='Allowed Users',
    )
    draft_definition_json = fields.Json(
        default=dict, copy=False, readonly=True,
        help='Opaque single source for the editable application definition.',
    )
    draft_revision = fields.Integer(default=0, readonly=True, copy=False)
    version_ids = fields.One2many(
        'pda.wms.builder.application.version', 'application_id',
        string='Published Versions', readonly=True, copy=False,
    )
    reference_index_ids = fields.One2many(
        'pda.wms.builder.reference.index', 'application_id',
        string='Configuration References', readonly=True, copy=False,
    )
    published_version_id = fields.Many2one(
        'pda.wms.builder.application.version', string='Current Published Version',
        readonly=True, copy=False, ondelete='restrict',
    )

    _sql_constraints = [
        ('stable_key_unique', 'unique(stable_key)', 'Application keys must be unique.'),
        ('scope_pair_check',
         "CHECK ((scope_model_id IS NULL AND scope_res_id = 0) OR "
         "(scope_model_id IS NOT NULL AND scope_res_id > 0))",
         'A scope model and positive record ID must be set together.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        self._check_configuration_manager()
        for vals in vals_list:
            vals.setdefault('stable_key', 'app_' + uuid.uuid4().hex)
            vals.setdefault('owner_user_id', self.env.uid)
            vals.setdefault('company_id', self.env.company.id)
            if 'draft_definition_json' in vals and vals['draft_definition_json'] not in ({}, None):
                raise AccessError(_('Create an empty application, then save its draft through the application service.'))
            if vals.get('published_version_id') or vals.get('draft_revision'):
                raise AccessError(_('Publication state is managed by the application service.'))
        return super().create(vals_list)

    def write(self, vals):
        self._check_configuration_manager()
        protected = {'stable_key', 'draft_definition_json', 'draft_revision', 'published_version_id'}
        if protected.intersection(vals):
            raise AccessError(_('Draft content and publication pointers can only be changed through lifecycle actions.'))
        result = super().write(vals)
        if 'active' in vals:
            for application in self:
                application._append_audit(
                    'application_activate' if application.active else 'application_deactivate',
                    result='success',
                )
        return result

    def unlink(self):
        raise UserError(_('Applications are deactivated instead of deleted so published history remains auditable.'))

    @api.constrains('scope_model_id', 'scope_res_id')
    def _check_scope_record(self):
        for application in self:
            if bool(application.scope_model_id) != bool(application.scope_res_id):
                raise ValidationError(_('Set both a scope model and a scope record, or leave both empty.'))
            if application.scope_model_id:
                model_name = application.scope_model_id.model
                if model_name not in self.env:
                    raise ValidationError(_('The configured scope model is not available.'))
                scope_record = self.env[model_name].browse(application.scope_res_id).exists()
                if not scope_record:
                    raise ValidationError(_('The configured scope record does not exist.'))

    def _check_configuration_manager(self):
        if not self.env.user.has_group('pda_wms_builder.group_pda_builder_configurator'):
            raise AccessError(_('You are not allowed to manage PDA Builder applications.'))

    def _check_application_scope_access(self):
        self.ensure_one()
        if not self.active or not self.published_version_id:
            raise AccessError(_('This application is not available.'))
        if self.env.user.has_group('pda_wms_builder.group_pda_builder_admin'):
            return True
        if self.company_id not in self.env.user.company_ids:
            raise AccessError(_('You do not have access to this application company.'))
        if self.allowed_user_ids and self.env.user not in self.allowed_user_ids:
            raise AccessError(_('You are not assigned to this application.'))
        if not self.allowed_user_ids and self.owner_user_id != self.env.user:
            raise AccessError(_('You are not assigned to this application.'))
        if self.scope_model_id and self.scope_res_id:
            scoped_model = self.env[self.scope_model_id.model]
            scoped_record = scoped_model.browse(self.scope_res_id).exists()
            if not scoped_record:
                raise AccessError(_('The application scope record is no longer available.'))
            scoped_record.check_access('read')
        return True

    def action_open_runtime(self, page_key=None):
        """Create a client action that can load only this authorized published Application."""
        self.ensure_one()
        self._check_application_scope_access()
        definition = self.published_version_id.published_config_json
        if not isinstance(definition, dict):
            raise AccessError(_('This application is not available.'))
        start_page_key = next((item.get('targetPageKey') for item in definition.get('menus', [])
                               if isinstance(item, dict) and item.get('targetPageKey')), None)
        start_page_key = start_page_key or next((
            item.get('page', {}).get('key') for item in definition.get('pages', [])
            if isinstance(item, dict) and isinstance(item.get('page'), dict)
        ), None)
        selected_page = page_key or start_page_key
        page_keys = {
            item.get('page', {}).get('key') for item in definition.get('pages', [])
            if isinstance(item, dict) and isinstance(item.get('page'), dict)
        }
        if not selected_page or selected_page not in page_keys:
            raise AccessError(_('This application has no available starting page.'))
        return {
            'type': 'ir.actions.client',
            'tag': 'pda_wms_builder.runtime',
            'name': self.name,
            'params': {'application_key': self.stable_key, 'page_key': selected_page},
        }

    @api.model
    def _canonical_json(self, value):
        try:
            encoded = json.dumps(
                value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValidationError(_('The application definition must be valid JSON.')) from exc
        if len(encoded.encode('utf-8')) > 2_000_000:
            raise ValidationError(_('The application definition is larger than the 2 MB limit.'))
        return encoded

    def action_save_draft(self, definition_json, expected_revision):
        self.ensure_one()
        self._check_configuration_manager()
        self.check_access('write')
        if not isinstance(definition_json, dict):
            raise ValidationError(_('The application definition must be a JSON object.'))
        canonical = self._canonical_json(definition_json)
        current_revision = self.draft_revision
        if expected_revision != current_revision:
            raise UserError(_('The draft changed in another session. Reload it before saving.'))
        next_revision = current_revision + 1
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            application=self,
            event_type='draft_save',
            result='success',
            from_revision=current_revision,
            to_revision=next_revision,
            unique_key='app:%s:draft:%s' % (self.id, next_revision),
        )
        # 唯一审计键与草稿修订在同一事务内，避免两个并发写入覆盖彼此。
        super(PdaWmsBuilderApplication, self).write({
            'draft_definition_json': json.loads(canonical),
            'draft_revision': next_revision,
        })
        return {'revision': next_revision, 'checksum': hashlib.sha256(canonical.encode('utf-8')).hexdigest()}

    def _validate_definition(self, definition_json, method_name):
        self.ensure_one()
        validator = self.env['pda.wms.builder.definition.validator']
        validation = getattr(validator, method_name)(self, definition_json)
        if not isinstance(validation, dict) or validation.get('valid') is not True:
            raise UserError(_('The shared Page Definition validator did not approve this configuration.'))
        references = validation.get('references')
        protocol_version = validation.get('protocol_version')
        if not isinstance(references, list) or not isinstance(protocol_version, str) or not protocol_version:
            raise UserError(_('The shared validator returned an invalid contract response.'))
        for reference in references:
            if not isinstance(reference, dict) or not all(
                isinstance(reference.get(key), str) and reference.get(key)
                for key in ('kind', 'key')
            ):
                raise UserError(_('The shared validator returned an invalid reference.'))
        return validation

    def action_publish(self):
        self.ensure_one()
        self._check_configuration_manager()
        self.check_access('write')
        if not self.active:
            raise UserError(_('An inactive application cannot be published.'))
        validation = self._validate_definition(self.draft_definition_json or {}, 'validate_for_publish')
        canonical = self._canonical_json(self.draft_definition_json or {})
        version_number = max(self.version_ids.mapped('version_number') or [0]) + 1
        version = self.env['pda.wms.builder.application.version'].sudo()._create_snapshot({
            'application_id': self.id,
            'version_number': version_number,
            'published_config_json': json.loads(canonical),
            'protocol_version': validation['protocol_version'],
            'dependencies_json': validation.get('dependencies', {}),
            'checksum': hashlib.sha256(canonical.encode('utf-8')).hexdigest(),
            'previous_version_id': self.published_version_id.id or False,
            'author_id': self.env.uid,
        })
        previous_version = self.published_version_id
        super(PdaWmsBuilderApplication, self).write({'published_version_id': version.id})
        self.env['pda.wms.builder.reference.index'].sudo()._replace_for_source(
            self, 'published', str(version.id), version_number, version.checksum,
            validation['references'],
        )
        self._append_audit(
            'application_publish', result='success',
            from_version=previous_version, to_version=version,
            from_revision=self.draft_revision, to_revision=self.draft_revision,
        )
        return {'version_id': version.id, 'version_number': version.version_number}

    def button_publish(self):
        """按钮包装层只负责展示反馈，发布事务仍由 action_publish 执行。"""
        result = self.action_publish()
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {
                'title': _('Application published'),
                'message': _('Published version %(version)s.', version=result['version_number']),
                'type': 'success', 'sticky': False,
            },
        }

    def action_rollback(self, version_id):
        self.ensure_one()
        self._check_configuration_manager()
        self.check_access('write')
        version = self.env['pda.wms.builder.application.version'].browse(version_id).exists()
        if not version or version.application_id != self:
            raise AccessError(_('The selected version does not belong to this application.'))
        if not self.active:
            raise UserError(_('An inactive application cannot be rolled back.'))
        validation = self._validate_definition(version.published_config_json, 'validate_for_publish')
        previous_version = self.published_version_id
        super(PdaWmsBuilderApplication, self).write({'published_version_id': version.id})
        self.env['pda.wms.builder.reference.index'].sudo()._replace_for_source(
            self, 'published', str(version.id), version.version_number, version.checksum,
            validation['references'],
        )
        self._append_audit(
            'application_rollback', result='success',
            from_version=previous_version, to_version=version,
        )
        return {'version_id': version.id, 'version_number': version.version_number}

    def action_copy_application(self):
        self.ensure_one()
        self._check_configuration_manager()
        self.check_access('read')
        copied = self.copy({
            'name': _('%s (Copy)') % self.name,
            'stable_key': 'app_' + uuid.uuid4().hex,
            'owner_user_id': self.env.uid,
            'draft_definition_json': {},
            'draft_revision': 0,
            'published_version_id': False,
            'active': True,
            'allowed_user_ids': [(5, 0, 0)],
            'scope_model_id': False,
            'scope_res_id': 0,
        })
        # 复制的是可编辑草稿，不继承发布快照或其数字引用索引。
        definition = self.published_version_id.published_config_json if self.published_version_id else self.draft_definition_json
        if definition:
            copied.action_save_draft(definition, 0)
        copied._append_audit('application_copy', result='success')
        return {
            'type': 'ir.actions.act_window', 'res_model': self._name,
            'res_id': copied.id, 'view_mode': 'form', 'target': 'current',
        }

    def action_export_definition(self):
        self.ensure_one()
        self._check_configuration_manager()
        self.check_access('read')
        return {
            'format': 'beesmart.pda.application',
            'format_version': 1,
            'stable_key': self.stable_key,
            'name': self.name,
            'definition': self.draft_definition_json or {},
        }

    def _append_audit(self, event_type, **values):
        self.ensure_one()
        self.env['pda.wms.builder.audit.event'].sudo()._append_event(
            application=self, event_type=event_type, **values,
            actor_id=self.env.uid,
        )
