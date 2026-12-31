import json
from copy import deepcopy

from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase


class TestPdaBuilderActionExecutor(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.admin = cls.env.ref('base.user_admin')
        cls.admin.sudo().write({'groups_id': [
            (4, cls.env.ref('pda_wms_builder.group_pda_builder_admin').id),
        ]})
        cls.admin_env = cls.env(user=cls.admin.id)
        cls.env['ir.config_parameter'].sudo().set_param(
            'pda_wms_builder.environment_profile', 'test',
        )

    def _trusted(self, model_name, method_name, invocation_style='model',
                 access_mode='read', test_safe=False):
        return self.admin_env['pda.wms.builder.trusted.method'].create({
            'name': '%s.%s' % (model_name, method_name),
            'model_id': self.admin_env['ir.model']._get(model_name).id,
            'method_name': method_name,
            'invocation_style': invocation_style,
            'access_mode': access_mode,
            'rationale': 'CC-04 test fixture: approved ORM-only method in an isolated transaction.',
            'transactional_only': True,
            'test_safe': test_safe,
        })

    def _action(self, trust, name, result_schema, args_schema=None,
                kwargs_schema=None):
        return self.admin_env['pda.wms.builder.action.definition'].create({
            'name': name,
            'model_id': trust.model_id.id,
            'method_name': trust.method_name,
            'invocation_style': trust.invocation_style,
            'trusted_method_id': trust.id,
            'args_schema': args_schema if args_schema is not None else {'type': 'array'},
            'kwargs_schema': kwargs_schema if kwargs_schema is not None else {
                'type': 'object', 'properties': {}, 'additionalProperties': False,
            },
            'result_description': 'CC-04 test result contract',
            'result_schema': result_schema,
        })

    def _app_for_action(self, action, args=None, kwargs=None, record_ids=None, page_key='home'):
        sample_path = __import__('pathlib').Path(__file__).resolve().parents[1] / 'data' / 'examples' / 'basic_application.json'
        definition = json.loads(sample_path.read_text(encoding='utf-8'))
        page = definition['pages'][0]
        if page_key != 'home':
            action_page = deepcopy(page)
            action_page['page']['key'] = page_key
            # The menu's home Page is real but does not reference the Action.
            page = deepcopy(page)
            page['references']['actions'] = []
            page['page']['regions']['actionBar'][0]['children'][0]['events'] = {}
            definition['pages'] = [page, action_page]
            page = action_page
        page['references']['actions'] = [{'key': action.stable_key}]
        button = page['page']['regions']['actionBar'][0]['children'][0]
        button['events'] = {'click': {'calls': [{
            'type': 'orm', 'key': action.stable_key,
            'version': str(action.contract_revision),
            'args': args if args is not None else [],
            'kwargs': kwargs if kwargs is not None else {},
            'record_ids': record_ids if record_ids is not None else [],
            'assign': {'action_result': 'result'},
        }]}}
        app = self.admin_env['pda.wms.builder.application'].create({
            'name': 'CC-04 Action Executor Test',
        })
        app.action_save_draft(definition, expected_revision=0)
        app.action_publish()
        return app

    def _execute(self, app, action, record_ids=None, args=None, kwargs=None,
                 page_key='home', revision=None):
        return self.admin_env['pda.wms.builder.runtime.service'].execute_orm_action(
            app.stable_key,
            page_key,
            app.published_version_id.version_number,
            action.stable_key,
            str(revision if revision is not None else action.contract_revision),
            [] if record_ids is None else record_ids,
            [] if args is None else args,
            {} if kwargs is None else kwargs,
            'cc04-test-request',
        )

    def _user(self, suffix='operator', exclude_ids=None):
        # 复用已有内部测试用户；本用例结束时，toggle_active 写入随事务回滚。
        candidates = self.env['res.users'].search([
            ('share', '=', False), ('active', '=', True),
            ('id', 'not in', [1, self.admin.id] + (exclude_ids or [])),
        ])
        system_group = self.env.ref('base.group_system')
        builder_admin = self.env.ref('pda_wms_builder.group_pda_builder_admin')
        user = candidates.filtered(lambda candidate: (
            system_group not in candidate.groups_id and builder_admin not in candidate.groups_id
        ))[:1]
        self.assertTrue(user, 'The test database needs an existing non-admin internal user.')
        return user

    def test_model_method_query_uses_published_page_reference_and_contract(self):
        trust = self._trusted('res.users', 'get_company_currency_id', test_safe=True)
        action = self._action(
            trust, 'Company currency lookup', {'type': 'integer'},
        )
        app = self._app_for_action(action)

        outcome = self._execute(app, action)
        self.assertTrue(outcome['ok'], outcome)
        self.assertEqual(outcome['result'], self.env.company.currency_id.id)
        self.assertTrue(self.admin_env['pda.wms.builder.reference.index'].search_count([
            ('application_id', '=', app.id), ('source_kind', '=', 'published'),
            ('target_key', '=', action.stable_key), ('target_revision', '=', '1'),
        ]))

        wrong_page = self._execute(app, action, page_key='not_on_this_app')
        self.assertFalse(wrong_page['ok'])
        wrong_version = self._execute(app, action, revision='999')
        self.assertFalse(wrong_version['ok'])

    def test_action_reference_on_other_page_or_draft_does_not_authorize_runtime_call(self):
        trust = self._trusted('res.users', 'get_company_currency_id', test_safe=True)
        action = self._action(trust, 'Page-scoped currency lookup', {'type': 'integer'})
        app = self._app_for_action(action, page_key='details')

        on_other_page = self._execute(app, action, page_key='home')
        self.assertFalse(on_other_page['ok'])
        on_referenced_page = self._execute(app, action, page_key='details')
        self.assertTrue(on_referenced_page['ok'], on_referenced_page)

        # 草稿新增 Home 引用但尚未发布时，运行时仍只读取当前已发布快照。
        draft = deepcopy(app.draft_definition_json)
        home = next(item for item in draft['pages'] if item['page']['key'] == 'home')
        button = home['page']['regions']['actionBar'][0]['children'][0]
        button['events'] = {'click': {'calls': [{
            'type': 'orm', 'key': action.stable_key,
            'version': str(action.contract_revision), 'args': [], 'kwargs': {},
            'record_ids': [], 'assign': {'action_result': 'result'},
        }]}}
        home['references']['actions'] = [{'key': action.stable_key}]
        app.action_save_draft(draft, expected_revision=app.draft_revision)
        draft_only = self._execute(app, action, page_key='home')
        self.assertFalse(draft_only['ok'])

    def test_recordset_write_action_and_result_failure_rollback(self):
        trust = self._trusted(
            'res.users', 'toggle_active', invocation_style='recordset',
            access_mode='write', test_safe=True,
        )
        user = self._user('toggle')
        good = self._action(trust, 'Toggle a test user', {'type': 'null'})
        app = self._app_for_action(good, record_ids=[user.id])
        outcome = self._execute(app, good, record_ids=[user.id])
        self.assertTrue(outcome['ok'], outcome)
        self.assertFalse(user.active)

        user2 = self._user('rollback', exclude_ids=[user.id])
        bad_contract = self._action(
            trust, 'Reject a wrong result shape', {'type': 'boolean'},
        )
        app2 = self._app_for_action(bad_contract, record_ids=[user2.id])
        rejected = self._execute(app2, bad_contract, record_ids=[user2.id])
        self.assertFalse(rejected['ok'])
        self.assertEqual(rejected['error']['code'], 'CONTRACT_REJECTED')
        self.assertTrue(user2.active, 'The business Method write must roll back when result validation fails.')

    def test_action_test_is_independent_and_always_rolls_back_business_writes(self):
        trust = self._trusted(
            'res.users', 'toggle_active', invocation_style='recordset',
            access_mode='write', test_safe=True,
        )
        user = self._user('test-runner')
        action = self._action(trust, 'Rollback-only test action', {'type': 'null'})
        result = self.admin_env['pda.wms.builder.runtime.service'].execute_action_test(
            action.stable_key, str(action.contract_revision), [user.id], [], {},
        )
        self.assertTrue(result['ok'], result)
        self.assertTrue(result['rolled_back'])
        self.assertTrue(user.active)
        audit = self.admin_env['pda.wms.builder.audit.event'].search([
            ('action_definition_id', '=', action.id), ('event_type', '=', 'orm_action_test'),
        ], limit=1)
        self.assertEqual(audit.result, 'success')

        # Builder Admin 通过独立后台入口做回滚测试，无须伪造 Application/Page 调用。
        operator = self._user('test-manager')
        read_trust = self._trusted('res.users', 'get_company_currency_id', test_safe=True)
        read_action = self._action(read_trust, 'Admin-only test action', {'type': 'integer'})
        admin_result = self.admin_env[
            'pda.wms.builder.runtime.service'
        ].execute_action_test(read_action.stable_key, str(read_action.contract_revision), [], [], {})
        self.assertTrue(admin_result['ok'], admin_result)
        self.assertEqual(admin_result['result'], self.env.company.currency_id.id)
        self.assertTrue(admin_result['rolled_back'])
        operator_result = self.env(user=operator.id)[
            'pda.wms.builder.runtime.service'
        ].execute_action_test(read_action.stable_key, str(read_action.contract_revision), [], [], {})
        self.assertFalse(operator_result['ok'])
        self.assertEqual(operator_result['error']['code'], 'ACCESS_DENIED')

        self.env['ir.config_parameter'].sudo().set_param(
            'pda_wms_builder.environment_profile', 'production',
        )
        blocked = self.admin_env['pda.wms.builder.runtime.service'].execute_action_test(
            action.stable_key, str(action.contract_revision), [user.id], [], {},
        )
        self.assertFalse(blocked['ok'])
        self.assertEqual(blocked['error']['code'], 'ACCESS_DENIED')
        self.assertTrue(user.active)

    def test_unregistered_methods_and_unassigned_application_users_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.admin_env['pda.wms.builder.trusted.method'].create({
                'name': 'Unsafe direct write',
                'model_id': self.admin_env['ir.model']._get('res.partner').id,
                'method_name': 'write', 'invocation_style': 'recordset',
                'access_mode': 'write', 'rationale': 'Should be rejected.',
            })
        with self.assertRaises(ValidationError):
            self.admin_env['pda.wms.builder.trusted.method'].create({
                'name': 'Generic partner name search',
                'model_id': self.admin_env['ir.model']._get('res.partner').id,
                'method_name': 'name_search', 'invocation_style': 'model',
                'access_mode': 'read',
                'rationale': 'Public framework methods are not trusted business entry points.',
            })
        with self.assertRaises(ValidationError):
            self.admin_env['pda.wms.builder.action.definition'].create({
                'name': 'No trust',
                'model_id': self.admin_env['ir.model']._get('res.users').id,
                'method_name': 'get_company_currency_id',
                'invocation_style': 'model',
                'result_schema': {'type': 'null'},
            })

        trust = self._trusted(
            'res.users', 'has_group', invocation_style='recordset', test_safe=True,
        )
        action = self._action(
            trust, 'Authorized group lookup', {'type': 'boolean'},
            args_schema=[{'name': 'group_ext_id', 'type': 'string'}],
        )
        operator = self._user('unauthorized')
        app = self._app_for_action(action, args=['base.group_user'], record_ids=[operator.id])
        operator_env = self.env(user=operator.id)
        response = operator_env['pda.wms.builder.runtime.service'].execute_orm_action(
            app.stable_key, 'home', app.published_version_id.version_number,
            action.stable_key, str(action.contract_revision), [operator.id], ['base.group_user'], {}, 'request',
        )
        self.assertFalse(response['ok'])
        self.assertEqual(response['error']['code'], 'ACCESS_DENIED')

    def test_builder_admin_must_still_be_assigned_to_run_an_application(self):
        trust = self._trusted('res.users', 'get_company_currency_id', test_safe=True)
        action = self._action(trust, 'Application-assigned lookup', {'type': 'integer'})
        app = self._app_for_action(action)
        # Builder 权限只管理配置；Runtime 仍要求明确的 Application 使用授权。
        response = self.admin_env['pda.wms.builder.runtime.service'].execute_orm_action(
            app.stable_key, 'home', app.published_version_id.version_number,
            action.stable_key, str(action.contract_revision), [], [], {}, 'request',
        )
        self.assertTrue(response['ok'], response)
        operator = self._user('not-assigned')
        operator_result = self.env(user=operator.id)['pda.wms.builder.runtime.service'].execute_orm_action(
            app.stable_key, 'home', app.published_version_id.version_number,
            action.stable_key, str(action.contract_revision), [], [], {}, 'request',
        )
        self.assertFalse(operator_result['ok'])
        self.assertEqual(operator_result['error']['code'], 'ACCESS_DENIED')

    def test_action_catalog_requires_builder_admin(self):
        trust = self._trusted('res.users', 'get_company_currency_id', test_safe=True)
        self._action(trust, 'Visible lookup', {'type': 'integer'})
        catalog = self.admin_env['pda.wms.builder.runtime.service'].get_action_catalog()
        self.assertIn('Visible lookup', [item['name'] for item in catalog])
        operator = self._user('catalog')
        with self.assertRaises(AccessError):
            self.env(user=operator.id)['pda.wms.builder.runtime.service'].get_action_catalog()

    def test_trusted_method_target_update_refreshes_provenance_atomically(self):
        trust = self._trusted('res.users', 'get_company_currency_id')
        trust.write({'method_name': 'has_group'})
        self.assertEqual(trust.method_name, 'has_group')
        self.assertEqual(
            trust.implementation_module,
            trust._implementation_details('res.users', 'has_group'),
        )
