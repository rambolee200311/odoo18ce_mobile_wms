from unittest.mock import patch

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase


class TestPdaApplicationLifecycle(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 临时在测试事务中赋权，测试结束回滚，不永久改动测试账号或基础权限。
        cls.manager = cls.env.ref('base.user_admin')
        cls.operator = cls.env['res.users'].search([
            ('share', '=', False), ('id', 'not in', [1, cls.manager.id]),
        ], order='id', limit=1)
        cls.manager.sudo().write({'groups_id': [
            (4, cls.env.ref('pda_wms_builder.group_pda_builder_admin').id),
        ]})

    def _manager_env(self):
        return self.env(user=self.manager.id)

    def _application(self, **values):
        defaults = {'name': 'CC-01 Application'}
        defaults.update(values)
        return self._manager_env()['pda.wms.builder.application'].create(defaults)

    def _valid_validator(self, application, definition):
        return {
            'valid': True,
            'protocol_version': '1.0',
            'dependencies': {'components': []},
            'references': [
                {'kind': 'action', 'key': getattr(self, 'action_reference_key', 'orm_test_lookup'),
                 'revision': 3, 'path': '$.events.scan'},
                {'kind': 'component', 'key': 'scan_input', 'path': '$.page.regions.content[0]'},
            ],
        }

    def test_draft_revision_is_optimistic_and_json_is_single_source(self):
        app = self._application()
        result = app.action_save_draft({'page': {'key': 'count'}}, expected_revision=0)
        self.assertEqual(result['revision'], 1)
        self.assertEqual(app.draft_revision, 1)
        self.assertEqual(app.draft_definition_json, {'page': {'key': 'count'}})
        with self.assertRaises(UserError):
            app.action_save_draft({'page': {'key': 'stale'}}, expected_revision=0)
        with self.assertRaises(AccessError):
            app.write({'draft_revision': 7})
        with self.assertRaises(AccessError):
            app.write({'draft_definition_json': {'page': {}}})

    def test_json_limits_and_non_json_values_are_rejected(self):
        app = self._application()
        with self.assertRaises(ValidationError):
            app.action_save_draft({'not_finite': float('nan')}, expected_revision=0)
        with self.assertRaises(ValidationError):
            app.action_save_draft({'payload': 'x' * 2_000_001}, expected_revision=0)

    def test_publish_fails_closed_without_shared_validator(self):
        app = self._application()
        app.action_save_draft({'page': {'key': 'no_validator'}}, expected_revision=0)
        with self.assertRaises(UserError):
            app.action_publish()
        self.assertFalse(app.published_version_id)
        self.assertFalse(app.version_ids)

    def test_publish_index_failure_rolls_back_snapshot_pointer_and_audit(self):
        manager_env = self._manager_env()
        app = self._application()
        app.action_save_draft({'page': {'key': 'index_failure'}}, expected_revision=0)
        validator_class = type(manager_env['pda.wms.builder.definition.validator'])
        index_class = type(manager_env['pda.wms.builder.reference.index'])
        with patch.object(validator_class, 'validate_for_publish', self._valid_validator):
            with patch.object(index_class, '_replace_for_source', side_effect=UserError('index failure')):
                with self.assertRaises(UserError):
                    # 模拟 RPC 事务边界：索引阶段异常必须回滚之前写入的快照和版本指针。
                    with self.env.cr.savepoint():
                        app.action_publish()
        self.env.invalidate_all()
        app = manager_env['pda.wms.builder.application'].browse(app.id)
        self.assertFalse(app.published_version_id)
        self.assertFalse(app.version_ids)
        self.assertEqual(manager_env['pda.wms.builder.audit.event'].search_count([
            ('application_id', '=', app.id), ('event_type', '=', 'application_publish'),
        ]), 0)
        self.assertEqual(manager_env['pda.wms.builder.reference.index'].search_count([
            ('application_id', '=', app.id), ('source_kind', '=', 'published'),
        ]), 0)

    def test_publish_rollback_snapshot_references_and_audit(self):
        manager_env = self._manager_env()
        trusted = manager_env['pda.wms.builder.trusted.method'].create({
            'name': 'Company currency lookup',
            'model_id': manager_env['ir.model']._get('res.users').id,
            'method_name': 'get_company_currency_id',
            'invocation_style': 'model',
            'access_mode': 'read',
            'rationale': 'Read-only lookup fixture for Application reference indexing.',
            'test_safe': True,
        })
        action = manager_env['pda.wms.builder.action.definition'].create({
            'name': 'Lookup test action',
            'model_id': manager_env['ir.model']._get('res.users').id,
            'method_name': 'get_company_currency_id',
            'invocation_style': 'model',
            'trusted_method_id': trusted.id,
            'args_schema': {'type': 'array'},
            'kwargs_schema': {'type': 'object', 'properties': {}, 'additionalProperties': False},
            'result_schema': {'type': 'integer'},
        })
        self.action_reference_key = action.stable_key
        app = self._application()
        app.action_save_draft({'page': {'key': 'first'}}, expected_revision=0)
        validator_class = type(manager_env['pda.wms.builder.definition.validator'])
        with patch.object(validator_class, 'validate_for_publish', self._valid_validator):
            first_result = app.action_publish()
            first = app.published_version_id
            self.assertEqual(first.version_number, 1)
            self.assertEqual(first.author_id, self.manager)
            self.assertEqual(first.published_config_json, {'page': {'key': 'first'}})
            self.assertEqual(first_result['version_id'], first.id)
            self.assertTrue(action.reference_index_ids.filtered(
                lambda row: row.application_id == app and row.target_key == action.stable_key
            ))

            app.action_save_draft({'page': {'key': 'second'}}, expected_revision=1)
            app.action_publish()
            second = app.published_version_id
            self.assertEqual(second.version_number, 2)
            self.assertEqual(second.previous_version_id, first)
            app.action_rollback(first.id)

        self.assertEqual(app.published_version_id, first)
        self.assertEqual(first.published_config_json, {'page': {'key': 'first'}})
        with self.assertRaises(AccessError):
            first.write({'protocol_version': 'changed'})
        with self.assertRaises(AccessError):
            first.unlink()
        audit = manager_env['pda.wms.builder.audit.event'].search([
            ('application_id', '=', app.id),
        ])
        self.assertEqual(set(audit.mapped('actor_id').ids), {self.manager.id})
        self.assertIn('application_publish', audit.mapped('event_type'))
        self.assertIn('application_rollback', audit.mapped('event_type'))

    def test_copy_creates_independent_draft_without_published_pointer(self):
        app = self._application()
        app.action_save_draft({'page': {'key': 'copy_source'}}, expected_revision=0)
        copied_action = app.action_copy_application()
        copied = self._manager_env()['pda.wms.builder.application'].browse(copied_action['res_id'])
        self.assertNotEqual(copied.stable_key, app.stable_key)
        self.assertEqual(copied.draft_definition_json, app.draft_definition_json)
        self.assertEqual(copied.draft_revision, 1)
        self.assertFalse(copied.published_version_id)
        self.assertFalse(copied.version_ids)
        self.assertFalse(copied.allowed_user_ids)
        self.assertFalse(copied.scope_model_id)

    def test_inactive_and_scope_permissions_apply_to_runtime_access(self):
        manager_env = self._manager_env()
        app = self._application()
        app.action_save_draft({'page': {'key': 'scope'}}, expected_revision=0)
        validator_class = type(manager_env['pda.wms.builder.definition.validator'])
        with patch.object(validator_class, 'validate_for_publish', self._valid_validator):
            app.action_publish()
        with self.assertRaises(AccessError):
            app.with_user(self.operator)._check_application_scope_access()
        app.write({'active': False})
        with self.assertRaises(AccessError):
            app._check_application_scope_access()
