from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase


class TestPdaActionAndScriptMetadata(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 复用已有非生产账号，脚本作者与审核人均由统一 Builder Admin 管理。
        cls.admin = cls.env.ref('base.user_admin')
        cls.admin.sudo().write({'groups_id': [(4, cls.env.ref('pda_wms_builder.group_pda_builder_admin').id)]})
        cls.author = cls.admin
        cls.reviewer = cls.admin
        cls.operator = cls.env['res.users'].search([
            ('share', '=', False), ('id', 'not in', [1, cls.admin.id]),
        ], order='id', limit=1)

    def test_action_contract_revision_copy_and_live_disable(self):
        env = self.env(user=self.admin.id)
        query_model = env['ir.model']._get('res.users')
        trusted = env['pda.wms.builder.trusted.method'].create({
            'name': 'Company currency lookup', 'model_id': query_model.id,
            'method_name': 'get_company_currency_id', 'invocation_style': 'model',
            'access_mode': 'read', 'rationale': 'Read-only name lookup for configured PDA pages.',
            'test_safe': True,
        })
        action = env['pda.wms.builder.action.definition'].create({
            'name': 'Company Currency Lookup',
            'model_id': query_model.id,
            'method_name': 'get_company_currency_id',
            'invocation_style': 'model',
            'trusted_method_id': trusted.id,
            'args_schema': {'type': 'array'},
            'kwargs_schema': {'type': 'object', 'properties': {}, 'additionalProperties': False},
            'result_schema': {'type': 'integer'},
            'result_description': 'Current company currency ID',
        })
        self.assertEqual(action.contract_revision, 1)
        copied = action.copy()
        self.assertNotEqual(copied.stable_key, action.stable_key)
        self.assertFalse(copied.active)
        self.assertEqual(copied.contract_revision, 1)
        action.write({'result_description': 'Updated response contract'})
        self.assertEqual(action.contract_revision, 2)
        action.write({'active': False})
        self.assertFalse(action.active)
        self.assertEqual(action.contract_revision, 2)
        with self.assertRaises(AccessError):
            action.write({'stable_key': 'rewritten'})
        with self.assertRaises(ValidationError):
            action.write({'method_name': '_private'})
        with self.assertRaises(AccessError):
            action.unlink()

    def test_builder_configuration_requires_builder_admin(self):
        operator = self.operator
        with self.assertRaises(AccessError):
            self.env(user=operator.id)['pda.wms.builder.action.definition'].create({
                'name': 'Forbidden',
                'model_id': self.env['ir.model']._get('res.users').id,
                'method_name': 'get_company_currency_id',
            })

    def test_script_review_revision_reset_and_immutable_audit(self):
        author_env = self.env(user=self.author.id)
        script = author_env['pda.wms.builder.script.asset'].create({
            'name': 'Normalize input', 'script_type': 'library',
            'purpose': 'transformation', 'code': 'return { value: input.value };',
        })
        self.assertEqual(script.revision, 1)
        self.assertEqual(script.review_state, 'draft')
        script.with_user(self.reviewer).with_context(approved=True).action_mark_reviewed()
        self.assertEqual(script.review_state, 'approved')
        script.write({'code': 'return { value: String(input.value).trim() };'})
        self.assertEqual(script.revision, 2)
        self.assertEqual(script.review_state, 'draft')
        self.assertNotEqual(script.checksum, False)
        with self.assertRaises(AccessError):
            script.unlink()
        audit = self.env(user=self.admin.id)['pda.wms.builder.audit.event'].search([
            ('script_asset_id', '=', script.id),
        ])
        self.assertIn('script_review_approved', audit.mapped('event_type'))
        self.assertIn('script_revision', audit.mapped('event_type'))
        with self.assertRaises(AccessError):
            audit.write({'safe_message': 'altered'})
        with self.assertRaises(AccessError):
            self.env(user=self.operator.id)['pda.wms.builder.script.asset'].create({
                'name': 'Operator script', 'script_type': 'library',
                'purpose': 'transformation', 'code': 'return input;',
            })

    def test_action_reference_indexes_are_replaced_from_validator_result(self):
        env = self.env(user=self.admin.id)
        app = env['pda.wms.builder.application'].create({'name': 'Reference Index App'})
        Index = env['pda.wms.builder.reference.index'].sudo()
        rows = Index._replace_for_source(
            app, 'draft', 'draft', 1, 'checksum-1',
            [
                {'kind': 'action', 'key': 'lookup', 'revision': 2, 'path': '$.events.load'},
                {'kind': 'action', 'key': 'lookup', 'revision': 2, 'path': '$.events.load'},
            ],
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows.source_revision, 1)
        self.assertEqual(rows.target_revision, '2')
        updated = Index._replace_for_source(
            app, 'draft', 'draft', 2, 'checksum-2',
            [{'kind': 'script', 'key': 'format', 'path': '$.events.scan'}],
        )
        self.assertEqual(len(updated), 1)
        self.assertEqual(updated.source_revision, 2)
        self.assertEqual(Index.search_count([('application_id', '=', app.id)]), 1)
        with self.assertRaises(AccessError):
            rows.write({'target_key': 'tamper'})
