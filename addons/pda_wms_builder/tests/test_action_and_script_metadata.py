from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import TransactionCase


class TestPdaActionAndScriptMetadata(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 复用已有非生产账号，在本测试事务临时添加角色，避免新建持久用户。
        cls.admin = cls.env.ref('base.user_admin')
        users = cls.env['res.users'].search([
            ('share', '=', False), ('id', 'not in', [1, cls.admin.id]),
        ], order='id', limit=2)
        cls.author, cls.reviewer = users
        cls.admin.sudo().write({'groups_id': [(4, cls.env.ref('pda_wms_builder.group_pda_builder_admin').id)]})
        cls.author.sudo().write({'groups_id': [(4, cls.env.ref('pda_wms_builder.group_pda_builder_script_author').id)]})
        cls.reviewer.sudo().write({'groups_id': [(4, cls.env.ref('pda_wms_builder.group_pda_builder_script_reviewer').id)]})

    def test_action_contract_revision_copy_and_live_disable(self):
        env = self.env(user=self.admin.id)
        action = env['pda.wms.builder.action.definition'].create({
            'name': 'Partner Lookup',
            'model_id': env['ir.model']._get('res.partner').id,
            'method_name': 'name_search',
            'args_schema': [{'name': 'name', 'type': 'string'}],
            'result_description': 'Matching partners',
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

    def test_action_configuration_requires_authorized_group(self):
        operator = self.author
        with self.assertRaises(AccessError):
            self.env(user=operator.id)['pda.wms.builder.action.definition'].create({
                'name': 'Forbidden',
                'model_id': self.env['ir.model']._get('res.partner').id,
                'method_name': 'name_search',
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
