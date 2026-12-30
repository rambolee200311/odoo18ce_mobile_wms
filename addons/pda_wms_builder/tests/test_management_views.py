from odoo.tests.common import TransactionCase


class TestPdaBuilderManagementViews(TransactionCase):
    def test_readonly_stable_keys_have_form_defaults(self):
        expected_prefixes = {
            'pda.wms.builder.application': 'app_',
            'pda.wms.builder.action.definition': 'orm_',
            'pda.wms.builder.script.asset': 'js_',
        }
        for model_name, prefix in expected_prefixes.items():
            defaults = self.env[model_name].default_get(['stable_key'])
            self.assertTrue(defaults.get('stable_key', '').startswith(prefix))

    def test_application_management_menu_and_action(self):
        menu = self.env.ref('pda_wms_builder.menu_pda_builder_applications')
        action = self.env.ref('pda_wms_builder.action_pda_builder_applications')
        self.assertEqual(action.res_model, 'pda.wms.builder.application')
        self.assertIn(self.env.ref('pda_wms_builder.group_pda_builder_configurator'), menu.groups_id)

    def test_application_list_and_form_views_load(self):
        views = self.env['pda.wms.builder.application'].get_views(
            [[False, 'list'], [False, 'form']],
        )['views']
        self.assertIn('list', views)
        self.assertIn('form', views)

    def test_action_and_script_definition_views_load(self):
        for model_name in (
            'pda.wms.builder.action.definition', 'pda.wms.builder.script.asset',
        ):
            views = self.env[model_name].get_views(
                [[False, 'list'], [False, 'form']],
            )['views']
            self.assertIn('list', views)
            self.assertIn('form', views)

    def test_menu_and_page_remain_inside_application_json_contract(self):
        self.assertNotIn('pda.wms.builder.menu', self.env.registry.models)
        self.assertNotIn('pda.wms.builder.page', self.env.registry.models)
        field = self.env['pda.wms.builder.application']._fields['draft_definition_json']
        self.assertEqual(field.type, 'json')
